package com.ecm.search.client;

import com.ecm.common.exception.ExternalServiceException;
import com.ecm.search.dto.response.ProductSearchResponse;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

import java.time.Duration;
import java.util.List;
import java.util.Locale;

/** Reads the product index in Meilisearch. sync-service writes it and owns its settings (what is searchable, the ranking). */
@Component
public class ProductIndexClient {

    private static final String SERVICE_NAME = "meilisearch";
    private static final String SEARCH_PATH = "/indexes/products/search";
    private static final List<String> RESPONSE_FIELDS = List.of("id", "name", "seoName", "brandName", "categoryName",
            "minPrice", "maxPrice", "inStock", "mainImageUrl");
    private static final Duration CONNECT_TIMEOUT = Duration.ofSeconds(2);
    private static final Duration READ_TIMEOUT = Duration.ofSeconds(5);

    private final RestClient restClient;

    @Autowired
    public ProductIndexClient(@Value("${app.meilisearch.url}") String url, @Value("${app.meilisearch.api-key:}") String apiKey) {
        this(builder(url, apiKey).build());
    }

    ProductIndexClient(RestClient restClient) {
        this.restClient = restClient;
    }

    private static RestClient.Builder builder(String url, String apiKey) {
        var factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(CONNECT_TIMEOUT);
        factory.setReadTimeout(READ_TIMEOUT);
        var builder = RestClient.builder().requestFactory(factory).baseUrl(url);
        if (!apiKey.isBlank()) {
            builder.defaultHeader(HttpHeaders.AUTHORIZATION, "Bearer " + apiKey);
        }
        return builder;
    }

    /** @param page numbered from 0, like everywhere else in this service (Meilisearch counts from 1) */
    public Result search(String query, List<String> filters, Matching matching, int page, int size) {
        try {
            Result result = restClient.post().uri(SEARCH_PATH).contentType(MediaType.APPLICATION_JSON)
                    .body(new Request(query, filters, matching.name().toLowerCase(Locale.ROOT), page + 1, size, RESPONSE_FIELDS))
                    .retrieve().body(Result.class);
            if (result == null) {
                throw new ExternalServiceException(SERVICE_NAME, "empty search response");
            }
            return result;
        } catch (RestClientException ex) {
            throw new ExternalServiceException(SERVICE_NAME, ex.getMessage());
        }
    }

    public enum Matching {
        /** Every word of the query must match. */
        ALL,
        /** Words are dropped from the end of the query until something matches. */
        LAST
    }

    /** Each filter is one condition; all of them must hold. */
    record Request(String q, List<String> filter, String matchingStrategy, int page, int hitsPerPage, List<String> attributesToRetrieve) {
    }

    public record Result(List<ProductSearchResponse> hits, long totalHits) {
    }
}
