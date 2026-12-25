package com.ecm.search.service;

import com.ecm.common.exception.BusinessException;
import com.ecm.common.exception.CommonErrorCode;
import com.ecm.common.response.PageResponse;
import com.ecm.search.client.ProductIndexClient;
import com.ecm.search.client.ProductIndexClient.Matching;
import com.ecm.search.dto.request.ProductSearchFilterRequest;
import com.ecm.search.dto.response.ProductSearchResponse;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.PageImpl;
import org.springframework.data.domain.PageRequest;
import org.springframework.stereotype.Service;

import java.util.ArrayList;
import java.util.List;

/**
 * Product search by name (UC-CAT-003), narrowed by category, brand and price range (UC-CAT-004). A search by need
 * ("a laptop for design work") is matched by its words, like any other query.
 */
@Service
@RequiredArgsConstructor
public class ProductSearchService {

    private static final int MAX_QUERY_LENGTH = 200;
    private static final int MAX_SEMANTIC_QUERY_LENGTH = 1000;
    private static final int MAX_PAGE_SIZE = 50;
    /** Up to two words must all match ("rtx 4070" does not return a 4060); a longer query may lose its last words. */
    private static final int MAX_STRICT_WORDS = 2;

    private final ProductIndexClient index;
    private final SearchResultCache searchCache;

    public PageResponse<ProductSearchResponse> search(String text, ProductSearchFilterRequest filter, int page, int size) {
        String lexicalQuery = text == null ? "" : text.trim();
        String semanticQuery = (filter == null || filter.semanticQuery() == null) ? "" : filter.semanticQuery().trim();

        // 1. A query or catalog filter is required; pagination and price bounds must be valid.
        if ((lexicalQuery.isEmpty() && semanticQuery.isEmpty() && !hasFilterCriteria(filter))
                || lexicalQuery.length() > MAX_QUERY_LENGTH
                || semanticQuery.length() > MAX_SEMANTIC_QUERY_LENGTH
                || page < 0 || size < 1 || size > MAX_PAGE_SIZE
                || !validPrices(filter)) {
            throw new BusinessException(CommonErrorCode.BAD_REQUEST);
        }

        PageRequest pageable = PageRequest.of(page, size);
        String words = lexicalQuery.isEmpty() ? semanticQuery : lexicalQuery;

        // 2. Redis Top-500 Window Cache + In-Memory Pagination
        if (searchCache.isEnabled() && (long) (page + 1) * size <= searchCache.getWindowSize()) {
            String cacheKey = SearchResultCache.buildKey(lexicalQuery, filter);
            SearchResultCache.CachedSearchWindow window = searchCache.getWindow(cacheKey);
            if (window == null || window.items() == null) {
                ProductIndexClient.Result result = query(words, filter, 0, searchCache.getWindowSize());
                window = new SearchResultCache.CachedSearchWindow(result.totalHits(), result.hits());
                searchCache.putWindow(cacheKey, window);
            }
            return PageResponse.of(new PageImpl<>(slicePage(window.items(), page, size), pageable, window.totalElements()));
        }

        // 3. Ask the index directly (when cache is disabled or deep page > windowSize)
        ProductIndexClient.Result result = query(words, filter, page, size);
        return PageResponse.of(new PageImpl<>(result.hits(), pageable, result.totalHits()));
    }

    private ProductIndexClient.Result query(String words, ProductSearchFilterRequest filter, int page, int size) {
        List<String> filters = filters(filter);
        ProductIndexClient.Result result = index.search(words, filters, Matching.ALL, page, size);
        if (result.totalHits() == 0 && words.split("\\s+").length > MAX_STRICT_WORDS) {
            return index.search(words, filters, Matching.LAST, page, size);
        }
        return result;
    }

    private static List<ProductSearchResponse> slicePage(List<ProductSearchResponse> items, int page, int size) {
        if (items == null || items.isEmpty()) {
            return List.of();
        }
        int fromIndex = page * size;
        if (fromIndex >= items.size()) {
            return List.of();
        }
        int toIndex = Math.min(fromIndex + size, items.size());
        return items.subList(fromIndex, toIndex);
    }

    private static boolean validPrices(ProductSearchFilterRequest filter) {
        if (filter == null) {
            return true;
        }
        Long min = filter.minPrice();
        Long max = filter.maxPrice();
        return (min == null || min >= 0) && (max == null || max >= 0) && (min == null || max == null || min <= max);
    }

    private static boolean hasFilterCriteria(ProductSearchFilterRequest filter) {
        return filter != null && (filter.categoryId() != null || filter.brandId() != null
                || (filter.category() != null && !filter.category().isBlank())
                || (filter.brand() != null && !filter.brand().isBlank())
                || filter.minPrice() != null || filter.maxPrice() != null
                || Boolean.TRUE.equals(filter.inStockOnly()));
    }

    /**
     * What a hit must meet whatever its rank: the category (with its sub-categories), the brand, and one variant that is
     * inside the price range and, when asked, in stock.
     */
    private static List<String> filters(ProductSearchFilterRequest filter) {
        List<String> filters = new ArrayList<>();
        if (filter == null) {
            return filters;
        }
        if (filter.categoryId() != null) {
            filters.add(equal("categoryIds", filter.categoryId().toString()));
        }
        if (filter.brandId() != null) {
            filters.add(equal("brandId", filter.brandId().toString()));
        }
        if (filter.category() != null && !filter.category().isBlank()) {
            filters.add(equal("categoryName", filter.category().trim()));
        }
        if (filter.brand() != null && !filter.brand().isBlank()) {
            filters.add(equal("brandName", filter.brand().trim()));
        }
        boolean inStockOnly = Boolean.TRUE.equals(filter.inStockOnly());
        if (inStockOnly) {
            filters.add("inStock = true");
        }
        String prices = inStockOnly ? "inStockPrices" : "prices";
        if (filter.minPrice() != null && filter.maxPrice() != null) {
            // TO asks both bounds of the same price; two conditions could be met by two different variants
            filters.add(prices + " " + filter.minPrice() + " TO " + filter.maxPrice());
        } else if (filter.minPrice() != null) {
            filters.add(prices + " >= " + filter.minPrice());
        } else if (filter.maxPrice() != null) {
            filters.add(prices + " <= " + filter.maxPrice());
        }
        return filters;
    }

    private static String equal(String field, String value) {
        return field + " = \"" + value.replace("\\", "\\\\").replace("\"", "\\\"") + "\"";
    }
}
