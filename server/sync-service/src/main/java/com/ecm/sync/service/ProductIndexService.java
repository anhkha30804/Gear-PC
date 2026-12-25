package com.ecm.sync.service;

import com.ecm.common.exception.ResourceNotFoundException;
import com.ecm.sync.client.CatalogServiceClient;
import com.ecm.sync.client.ProductIndexClient;
import com.ecm.sync.dto.response.CatalogProductResponse;
import com.ecm.sync.entity.ProductDocument;
import com.ecm.sync.mapper.ProductDocumentMapper;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.time.Instant;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.UUID;
import java.util.stream.Collectors;

/**
 * Keeps the product index in step with the catalog. A product is indexed from the catalog's own public view of it, so
 * whatever the storefront would not show (inactive, deleted, unknown) is removed from the index.
 */
@Service
@RequiredArgsConstructor
public class ProductIndexService {

    private final CatalogServiceClient catalogClient;
    private final ProductIndexClient index;
    private final ProductDocumentMapper mapper;

    /** Rebuilds the document of one product from the catalog, or drops it when the catalog no longer shows the product. */
    public void reindexProduct(UUID productId) {
        index.await(queueProduct(productId));
    }

    /** Like {@link #reindexProduct}, but returns the index task instead of waiting for it, to rebuild many in a row. */
    long queueProduct(UUID productId) {
        // 1. The product as the storefront sees it; a 404 means it is not shown (any more)
        CatalogProductResponse product;
        try {
            product = catalogClient.getProduct(productId).getData();
        } catch (ResourceNotFoundException ex) {
            return index.delete(productId);
        }

        // 2. Flatten it into one document and replace the old one
        List<CatalogProductResponse.Variant> variants = product.variants() == null ? List.of() : product.variants();
        List<Long> prices = variants.stream().map(CatalogProductResponse.Variant::price).filter(Objects::nonNull).toList();
        List<CatalogProductResponse.Variant> inStock = variants.stream()
                .filter(variant -> variant.quantity() != null && variant.quantity() > 0).toList();
        List<Long> inStockPrices = inStock.stream().map(CatalogProductResponse.Variant::price).filter(Objects::nonNull).toList();

        ProductDocument document = mapper.toDocument(product,
                prices.stream().min(Long::compare).orElse(null), prices.stream().max(Long::compare).orElse(null),
                !inStock.isEmpty(), mainImageUrl(product.images()), categoryChain(product.categoryId()), prices, inStockPrices, Instant.now());
        document.setSpecificationsText(buildSpecificationsText(product.specifications(), variants));
        return index.save(document);
    }

    /** A brand rename changes every product of the brand at once, so it is applied inside the index. */
    public void renameBrand(UUID brandId, String name) {
        List<UUID> productIds = index.findIdsByBrand(brandId);
        if (!productIds.isEmpty()) {
            index.await(index.updateBrandName(productIds, name));
        }
    }

    /**
     * A category change can move a whole subtree (a rename, a new parent), so every product whose category chain
     * passes through it is rebuilt. A category without products yet has nothing to rebuild.
     */
    public void reindexCategory(UUID categoryId) {
        List<Long> tasks = index.findIdsByCategory(categoryId).stream().map(this::queueProduct).toList();
        tasks.forEach(index::await);
    }

    /** The category and each parent above it, nearest first; a cycle in the data stops the walk instead of looping. */
    private List<String> categoryChain(UUID categoryId) {
        if (categoryId == null) {
            return List.of();
        }
        Map<UUID, UUID> parents = new HashMap<>();
        catalogClient.getCategories().getData().forEach(category -> parents.put(category.id(), category.parentId()));
        List<String> chain = new ArrayList<>();
        Set<UUID> visited = new HashSet<>();
        for (UUID id = categoryId; id != null && visited.add(id); id = parents.get(id)) {
            chain.add(id.toString());
        }
        return chain;
    }

    private String mainImageUrl(Collection<CatalogProductResponse.Image> images) {
        if (images == null) {
            return null;
        }
        return images.stream().filter(CatalogProductResponse.Image::main).findFirst()
                .or(() -> images.stream().findFirst())
                .map(CatalogProductResponse.Image::url)
                .orElse(null);
    }

    static String formatVariantOptions(List<CatalogProductResponse.Option> options) {
        if (options == null || options.isEmpty()) {
            return "";
        }
        return options.stream()
                .filter(Objects::nonNull)
                .filter(opt -> opt.name() != null && !opt.name().isBlank() && opt.value() != null && !opt.value().isBlank())
                .sorted(Comparator.comparing(opt -> opt.name().trim().toLowerCase()))
                .map(opt -> opt.name().trim() + ": " + opt.value().trim())
                .collect(Collectors.joining("; "));
    }

    static String buildSpecificationsText(
            Map<String, Object> specifications,
            List<CatalogProductResponse.Variant> variants) {
        Set<String> tokens = new LinkedHashSet<>();
        if (specifications != null && !specifications.isEmpty()) {
            specifications.entrySet().stream()
                    .filter(entry -> entry.getKey() != null && !entry.getKey().isBlank() && entry.getValue() != null)
                    .sorted(Map.Entry.comparingByKey(String.CASE_INSENSITIVE_ORDER))
                    .forEach(entry -> {
                        String val = String.valueOf(entry.getValue()).trim();
                        if (!val.isBlank()) {
                            tokens.add(entry.getKey().trim() + ": " + val);
                        }
                    });
        }
        if (variants != null) {
            for (CatalogProductResponse.Variant variant : variants) {
                if (variant == null) {
                    continue;
                }
                if (variant.model() != null && !variant.model().isBlank()) {
                    tokens.add("model: " + variant.model().trim());
                }
                if (variant.sku() != null && !variant.sku().isBlank()) {
                    tokens.add("sku: " + variant.sku().trim());
                }
                String opts = formatVariantOptions(variant.options());
                if (!opts.isBlank()) {
                    tokens.add(opts);
                }
            }
        }
        return String.join(" | ", tokens);
    }
}
