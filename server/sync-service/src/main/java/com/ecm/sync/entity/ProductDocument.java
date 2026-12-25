package com.ecm.sync.entity;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.time.Instant;
import java.util.List;

/**
 * A product as the search sees it, flattened from the catalog: only products the storefront shows are indexed.
 * Which fields are searched or filtered is set in {@link com.ecm.sync.client.ProductIndexClient}.
 */
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class ProductDocument {

    private String id;
    private String name;
    private String seoName;
    private String brandId;
    private String brandName;
    private String categoryId;

    /** The product's category and all its parents, so a filter by a parent category finds the products below it. */
    private List<String> categoryIds;

    private String categoryName;
    private String description;
    private Long minPrice;
    private Long maxPrice;

    /** The price of every variant: a price range matches when at least one variant falls inside it. */
    private List<Long> prices;

    /** The price of every variant in stock, so "in stock" and a price range are asked of the same variant. */
    private List<Long> inStockPrices;

    private boolean inStock;
    private String mainImageUrl;
    private String specificationsText;
    private Instant indexedAt;
}
