package com.ecm.order.service;

import com.ecm.common.exception.BusinessException;
import com.ecm.order.dto.request.AddAllToCartRequest;
import com.ecm.order.dto.request.AddToCartRequest;
import com.ecm.order.dto.request.UpdateCartItemRequest;
import com.ecm.order.dto.response.CartResponse;
import com.ecm.order.dto.response.CartVariantDetailsResponse;
import com.ecm.order.entity.Cart;
import com.ecm.order.entity.CartItem;
import com.ecm.order.exception.OrderErrorCode;
import com.ecm.order.helper.CatalogVariantLookup;
import com.ecm.order.repository.CartItemRepository;
import com.ecm.order.repository.CartRepository;
import com.ecm.order.util.CartResponses;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.UUID;
import java.util.function.Function;
import java.util.function.Predicate;
import java.util.stream.Collectors;

/** The shopping cart of a customer: UC-CART-001..003. A customer has exactly one cart, created on first use. */
@Service
@RequiredArgsConstructor
public class CartService {

    /** The most a customer can hold of one variant. */
    public static final int MAX_LINE_QUANTITY = 9999;

    private final CartRepository cartRepository;
    private final CartItemRepository cartItemRepository;
    private final CatalogVariantLookup variantLookup;

    @Transactional(readOnly = true)
    public CartResponse getCart(UUID customerId) {
        return cartRepository.findByCustomerId(customerId).map(this::toResponse).orElseGet(() -> CartResponses.empty(null));
    }

    @Transactional
    public CartResponse addItem(UUID customerId, AddToCartRequest request) {
        // 1. The variant must be on sale
        CartVariantDetailsResponse variant = requireSellable(request.productVariantId());

        // 2. Find or create the customer cart, locked so concurrent adds to the same cart queue up
        Cart cart = lockOrCreateCart(customerId);

        // 3. Add to the quantity already in the cart, which together must not exceed the stock
        CartItem item = cartItemRepository.findByCartIdAndVariantId(cart.getId(), variant.id())
                .orElseGet(() -> CartItem.builder().cartId(cart.getId()).variantId(variant.id()).quantity(0).build());
        long quantity = (long) item.getQuantity() + request.quantity();
        requireQuantity(variant, quantity);
        item.setQuantity((int) quantity);
        cartItemRepository.save(item);
        return toResponse(cart);
    }

    /** Adds everything or nothing, at the price the customer confirmed, and once per confirmation. */
    @Transactional
    public CartResponse addAll(UUID customerId, AddAllToCartRequest request) {
        // 1. A confirmation sent again only shows the cart; the lock makes a concurrent one wait for the first
        Cart cart = lockOrCreateCart(customerId);
        if (cartRepository.recordAddition(customerId, request.idempotencyKey()) == 0) {
            return toResponse(cart);
        }

        // 2. Every product must be on sale, at the total the customer saw
        Map<UUID, Integer> wanted = new LinkedHashMap<>();
        request.items().forEach(item -> wanted.merge(item.productVariantId(), item.quantity(), Integer::sum));
        Map<UUID, CartVariantDetailsResponse> variants = byId(wanted.keySet().stream().toList());
        requireAll(wanted, variants, OrderErrorCode.VARIANT_NOT_AVAILABLE, id -> isOnSale(variants.get(id)));
        long total = wanted.entrySet().stream().mapToLong(entry -> variants.get(entry.getKey()).price() * entry.getValue()).sum();
        if (total != request.expectedTotal()) {
            throw new BusinessException(OrderErrorCode.CART_PRICE_CHANGED, "These items now cost " + total + " VND");
        }

        // 3. Together with what the cart holds, they must not exceed the stock
        Map<UUID, CartItem> lines = cartItemRepository.findByCartId(cart.getId()).stream()
                .collect(Collectors.toMap(CartItem::getVariantId, Function.identity()));
        wanted.forEach((id, quantity) -> lines.computeIfAbsent(id, variantId -> CartItem.builder().cartId(cart.getId()).variantId(variantId).build()));
        requireAll(wanted, variants, OrderErrorCode.INSUFFICIENT_STOCK, id -> {
            long quantity = (long) lines.get(id).getQuantity() + wanted.get(id);
            return variants.get(id).quantity() != null && quantity <= Math.min(variants.get(id).quantity(), MAX_LINE_QUANTITY);
        });

        // 4. Add them
        wanted.forEach((id, quantity) -> lines.get(id).setQuantity(lines.get(id).getQuantity() + quantity));
        cartItemRepository.saveAll(wanted.keySet().stream().map(lines::get).toList());
        return toResponse(cart);
    }

    @Transactional
    public CartResponse updateItem(UUID customerId, UUID variantId, UpdateCartItemRequest request) {
        // 1. The line must be in the cart of the current customer
        Cart cart = cartRepository.lockByCustomerId(customerId)
                .orElseThrow(() -> new BusinessException(OrderErrorCode.CART_ITEM_NOT_FOUND));
        CartItem item = cartItemRepository.findByCartIdAndVariantId(cart.getId(), variantId)
                .orElseThrow(() -> new BusinessException(OrderErrorCode.CART_ITEM_NOT_FOUND));

        // 2. The new quantity replaces the old one, within the stock
        CartVariantDetailsResponse variant = requireSellable(variantId);
        requireQuantity(variant, request.quantity());
        item.setQuantity(request.quantity());
        cartItemRepository.save(item);
        return toResponse(cart);
    }

    @Transactional
    public CartResponse removeItem(UUID customerId, UUID variantId) {
        Cart cart = cartRepository.lockByCustomerId(customerId)
                .orElseThrow(() -> new BusinessException(OrderErrorCode.CART_ITEM_NOT_FOUND));
        if (cartItemRepository.findByCartIdAndVariantId(cart.getId(), variantId).isEmpty()) {
            throw new BusinessException(OrderErrorCode.CART_ITEM_NOT_FOUND);
        }
        cartItemRepository.deleteItem(cart.getId(), variantId);
        return toResponse(cart);
    }

    /** Removes several lines at once; one that is already gone is skipped. */
    @Transactional
    public CartResponse removeItems(UUID customerId, Set<UUID> variantIds) {
        Cart cart = cartRepository.lockByCustomerId(customerId)
                .orElseThrow(() -> new BusinessException(OrderErrorCode.CART_ITEM_NOT_FOUND));
        cartItemRepository.deleteItems(cart.getId(), variantIds);
        return toResponse(cart);
    }

    @Transactional
    public CartResponse clearCart(UUID customerId) {
        return cartRepository.lockByCustomerId(customerId).map(cart -> {
            cartItemRepository.deleteByCartId(cart.getId());
            return CartResponses.empty(cart.getId());
        }).orElseGet(() -> CartResponses.empty(null));
    }

    private Cart lockOrCreateCart(UUID customerId) {
        cartRepository.insertIfAbsent(customerId);
        return cartRepository.lockByCustomerId(customerId)
                .orElseThrow(() -> new IllegalStateException("Cart of customer " + customerId + " vanished after being created"));
    }

    private CartVariantDetailsResponse requireSellable(UUID variantId) {
        CartVariantDetailsResponse variant = variantLookup.details(List.of(variantId)).stream().findFirst().orElse(null);
        if (variant == null || !variant.sellable()) {
            throw new BusinessException(OrderErrorCode.VARIANT_NOT_AVAILABLE);
        }
        return variant;
    }

    private static boolean isOnSale(CartVariantDetailsResponse variant) {
        // The catalog stores a price that is not published as 0
        return variant != null && variant.sellable() && variant.price() != null && variant.price() > 0;
    }

    /** Names every product that fails, so the customer hears of all of them at once. */
    private static void requireAll(Map<UUID, Integer> wanted, Map<UUID, CartVariantDetailsResponse> variants, OrderErrorCode error,
                                   Predicate<UUID> passes) {
        List<UUID> failing = wanted.keySet().stream().filter(passes.negate()).toList();
        if (!failing.isEmpty()) {
            String names = failing.stream().map(variants::get).filter(Objects::nonNull).map(CartVariantDetailsResponse::productName)
                    .collect(Collectors.joining("; "));
            throw new BusinessException(error, names.isEmpty() ? error.getDefaultMessage() : error.getDefaultMessage() + ": " + names);
        }
    }

    private Map<UUID, CartVariantDetailsResponse> byId(List<UUID> variantIds) {
        return variantLookup.details(variantIds).stream().collect(Collectors.toMap(CartVariantDetailsResponse::id, Function.identity()));
    }

    private static void requireQuantity(CartVariantDetailsResponse variant, long quantity) {
        if (quantity > MAX_LINE_QUANTITY) {
            throw new BusinessException(OrderErrorCode.CART_QUANTITY_TOO_LARGE);
        }
        if (variant.quantity() == null || quantity > variant.quantity()) {
            throw new BusinessException(OrderErrorCode.INSUFFICIENT_STOCK);
        }
    }

    /** Current price, name and image come from the Catalog Service; the cart only stores variant and quantity. */
    private CartResponse toResponse(Cart cart) {
        // 1. Load the lines and their variants, one call to the Catalog Service for all of them
        List<CartItem> cartItems = cartItemRepository.findByCartId(cart.getId());
        if (cartItems.isEmpty()) {
            return CartResponses.empty(cart.getId());
        }
        Map<UUID, CartVariantDetailsResponse> variants = byId(cartItems.stream().map(CartItem::getVariantId).toList());

        // 2. Build the lines; only the lines on sale count towards the totals
        return CartResponses.of(cart.getId(), cartItems, variants);
    }
}
