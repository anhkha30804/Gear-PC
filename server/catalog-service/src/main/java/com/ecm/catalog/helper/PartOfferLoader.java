package com.ecm.catalog.helper;

import com.ecm.catalog.dto.request.BuildSuggestionRequest;
import com.ecm.catalog.dto.request.BuildSuggestionRequest.OwnedPart;
import com.ecm.catalog.entity.CatalogStatus;
import com.ecm.catalog.entity.Category;
import com.ecm.catalog.entity.Product;
import com.ecm.catalog.entity.ProductVariant;
import com.ecm.catalog.exception.CatalogErrorCode;
import com.ecm.catalog.repository.CategoryRepository;
import com.ecm.catalog.repository.ProductRepository;
import com.ecm.catalog.repository.ProductVariantRepository;
import com.ecm.catalog.util.builder.PartOffer;
import com.ecm.catalog.util.compatibility.BuildPart;
import com.ecm.catalog.util.compatibility.PartSlot;
import com.ecm.catalog.util.compatibility.SpecKeys;
import com.ecm.common.exception.BusinessException;
import com.ecm.common.exception.ResourceNotFoundException;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.function.Function;
import java.util.stream.Collectors;

/** Collects the parts a build may use: what is in stock now, and what the customer decided on. */
@Component
@RequiredArgsConstructor
public class PartOfferLoader {

    private final CategoryRepository categoryRepository;
    private final ProductRepository productRepository;
    private final ProductVariantRepository variantRepository;

    public List<PartOffer> load(BuildSuggestionRequest request) {
        // 1. Every product on sale that belongs in a PC, with its variants
        Map<UUID, PartSlot> slots = slots(categoryRepository.findByStatus(CatalogStatus.ACTIVE));
        Map<UUID, Product> products = productRepository.findByStatusAndCategoryIdIn(CatalogStatus.ACTIVE, slots.keySet()).stream()
                .collect(Collectors.toMap(Product::getId, Function.identity()));
        Map<UUID, ProductVariant> variants = variantRepository.findByProductIdInAndStatusIn(products.keySet(), List.of(CatalogStatus.ACTIVE))
                .stream().collect(Collectors.toMap(ProductVariant::getId, Function.identity()));

        // 2. The variants in stock, of the brand and the chip the customer wants
        List<PartOffer> offers = new ArrayList<>();
        variants.values().stream().filter(variant -> variant.getQuantity() > 0 && variant.getPrice() > 0).forEach(variant -> {
            Product product = products.get(variant.getProductId());
            PartSlot slot = slots.get(product.getCategoryId());
            UUID brand = request.brands().get(slot);
            PartOffer offer = offer(slot, product, variant, variant.getPrice(), PartOffer.Use.OPTIONAL);
            boolean wantedChip = slot != PartSlot.GPU || request.gpuMaker() == null || request.gpuMaker().makes(offer.part().text(SpecKeys.GPU_CHIP));
            if (wantedChip && (brand == null || brand.equals(product.getBrandId()))) {
                offers.add(offer);
            }
        });

        // 3. The parts the customer decided on
        request.chosenParts().forEach((slot, variantId) -> {
            ProductVariant variant = variant(variants, variantId);
            if (variant.getQuantity() == 0) {
                throw new BusinessException(CatalogErrorCode.BUILD_PART_OUT_OF_STOCK, "Variant %s is out of stock".formatted(variantId));
            }
            offers.add(decided(slot, variant, products, slots, variant.getPrice(), PartOffer.Use.CHOSEN));
        });
        request.ownedParts().forEach((slot, part) -> offers.add(part.variantId() == null ? foreign(slot, part, products.values())
                : decided(slot, variant(variants, part.variantId()), products, slots, 0, PartOffer.Use.OWNED)));
        return offers;
    }

    /** These variants at today's price and stock; one that is no longer on sale, or is not a PC part, is left out. */
    public Map<UUID, PartOffer> onSale(Collection<UUID> variantIds) {
        Map<UUID, ProductVariant> variants = variantRepository.findAllById(variantIds).stream()
                .filter(variant -> variant.getStatus() == CatalogStatus.ACTIVE && variant.getPrice() > 0)
                .collect(Collectors.toMap(ProductVariant::getId, Function.identity()));
        Map<UUID, Product> products = productRepository
                .findAllById(variants.values().stream().map(ProductVariant::getProductId).collect(Collectors.toSet())).stream()
                .filter(product -> product.getStatus() == CatalogStatus.ACTIVE).collect(Collectors.toMap(Product::getId, Function.identity()));
        Map<UUID, PartSlot> slots = slots(categoryRepository
                .findAllWithHardwareTypeByIdIn(products.values().stream().map(Product::getCategoryId).collect(Collectors.toSet())));

        Map<UUID, PartOffer> offers = new HashMap<>();
        variants.forEach((id, variant) -> {
            Product product = products.get(variant.getProductId());
            PartSlot slot = product == null ? null : slots.get(product.getCategoryId());
            if (slot != null) {
                offers.put(id, offer(slot, product, variant, variant.getPrice(), PartOffer.Use.OPTIONAL));
            }
        });
        return offers;
    }

    private static Map<UUID, PartSlot> slots(Collection<Category> categories) {
        Map<UUID, PartSlot> slots = new HashMap<>();
        categories.stream().filter(category -> category.getHardwareType() != null)
                .forEach(category -> PartSlot.ofHardwareType(category.getHardwareType().getCode())
                        .ifPresent(slot -> slots.put(category.getId(), slot)));
        return slots;
    }

    private static ProductVariant variant(Map<UUID, ProductVariant> variants, UUID id) {
        ProductVariant variant = variants.get(id);
        if (variant == null) {
            throw new ResourceNotFoundException("ProductVariant", id);
        }
        return variant;
    }

    private static PartOffer decided(PartSlot slot, ProductVariant variant, Map<UUID, Product> products, Map<UUID, PartSlot> slots, long price,
                                     PartOffer.Use use) {
        Product product = products.get(variant.getProductId());
        if (slots.get(product.getCategoryId()) != slot) {
            throw new BusinessException(CatalogErrorCode.BUILD_SLOT_MISMATCH, "%s is not a %s".formatted(product.getName(), slot));
        }
        return offer(slot, product, variant, price, use);
    }

    private static PartOffer offer(PartSlot slot, Product product, ProductVariant variant, long price, PartOffer.Use use) {
        return new PartOffer(new BuildPart(slot, product.getName(), product.getSpecifications(), 1), variant.getId(), product.getId(), price,
                variant.getQuantity(), use);
    }

    private static PartOffer foreign(PartSlot slot, OwnedPart owned, Collection<Product> products) {
        BuildPart part = new BuildPart(slot, owned.name(), owned.specifications(), 1);
        return new PartOffer(slot == PartSlot.GPU ? withPower(part, products) : part, null, null, 0, 1, PartOffer.Use.OWNED);
    }

    /**
     * Customers know the chip of their card but rarely its power, and without it no supply can be chosen. The hungriest
     * card with that chip in the shop is a safe answer; a chip the shop does not sell stays unknown.
     */
    private static BuildPart withPower(BuildPart card, Collection<Product> products) {
        String chip = card.text(SpecKeys.GPU_CHIP);
        if (chip == null || card.number(SpecKeys.TDP) != null) {
            return card;
        }
        return products.stream().map(product -> new BuildPart(PartSlot.GPU, product.getName(), product.getSpecifications(), 1))
                .filter(sold -> chip.equalsIgnoreCase(sold.text(SpecKeys.GPU_CHIP)) && sold.number(SpecKeys.TDP) != null)
                .max(Comparator.comparingDouble(sold -> sold.number(SpecKeys.TDP)))
                .map(sold -> {
                    Map<String, Object> known = new HashMap<>(card.specifications());
                    known.put(SpecKeys.TDP, sold.specifications().get(SpecKeys.TDP));
                    return new BuildPart(card.slot(), card.name(), known, card.quantity());
                }).orElse(card);
    }
}
