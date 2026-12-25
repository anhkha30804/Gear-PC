package com.ecm.sync.client;

import com.ecm.common.exception.ExternalServiceException;
import com.ecm.sync.entity.ProductDocument;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpMethod;
import org.springframework.http.MediaType;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

import java.net.http.HttpClient;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * Writes the product index in Meilisearch and owns its settings. Meilisearch only queues a write and answers with a task
 * number; {@link #await} waits for the outcome, so a change is not reported as done before it can be searched.
 */
@Component
public class ProductIndexClient {

    private static final String SERVICE_NAME = "meilisearch";
    private static final String INDEX_PATH = "/indexes/products";
    private static final String DOCUMENTS_PATH = INDEX_PATH + "/documents";
    /** Named explicitly: Meilisearch cannot guess it, because brandId and categoryId look like keys too. */
    private static final String WRITE_PATH = DOCUMENTS_PATH + "?primaryKey=id";
    private static final int FETCH_SIZE = 1000;
    private static final Duration CONNECT_TIMEOUT = Duration.ofSeconds(2);
    private static final Duration READ_TIMEOUT = Duration.ofSeconds(15);
    private static final Duration TASK_TIMEOUT = Duration.ofSeconds(60);
    private static final Duration TASK_POLL_INTERVAL = Duration.ofMillis(20);

    /**
     * The order of searchableAttributes is their weight. Exact words come right after the number of matched words, so
     * "nguon 750w" lists power supplies before cases that merely mention one. The rest is Meilisearch's default order.
     */
    static final Map<String, Object> SETTINGS = Map.of(
            "searchableAttributes", List.of("name", "brandName", "categoryName", "specificationsText", "description"),
            "filterableAttributes", List.of("brandId", "brandName", "categoryIds", "categoryName", "prices", "inStockPrices", "inStock"),
            "rankingRules", List.of("words", "exactness", "attribute", "typo", "proximity", "sort"),
            "pagination", Map.of("maxTotalHits", 10_000));

    private final RestClient restClient;
    private volatile boolean settingsApplied;

    @Autowired
    public ProductIndexClient(@Value("${app.meilisearch.url}") String url, @Value("${app.meilisearch.api-key:}") String apiKey) {
        this(builder(url, apiKey).build());
    }

    ProductIndexClient(RestClient restClient) {
        this.restClient = restClient;
    }

    private static RestClient.Builder builder(String url, String apiKey) {
        // The JDK client, because the settings are updated with PATCH
        var factory = new JdkClientHttpRequestFactory(HttpClient.newBuilder()
                .version(HttpClient.Version.HTTP_1_1).connectTimeout(CONNECT_TIMEOUT).build());
        factory.setReadTimeout(READ_TIMEOUT);
        var builder = RestClient.builder().requestFactory(factory).baseUrl(url);
        if (!apiKey.isBlank()) {
            builder.defaultHeader(HttpHeaders.AUTHORIZATION, "Bearer " + apiKey);
        }
        return builder;
    }

    /** Creates the index when missing and brings its settings up to date; unchanged settings cost nothing. */
    public synchronized void applySettings() {
        if (settingsApplied) {
            return;
        }
        await(send(HttpMethod.PATCH, INDEX_PATH + "/settings", SETTINGS));
        settingsApplied = true;
    }

    /** Queues the document, replacing the old one, and returns the task to {@link #await}. */
    public long save(ProductDocument document) {
        applySettings();
        return send(HttpMethod.POST, WRITE_PATH, List.of(document));
    }

    /** Queues the removal; a document that is not there is not an error. */
    public long delete(UUID productId) {
        applySettings();
        return send(HttpMethod.POST, DOCUMENTS_PATH + "/delete-batch", List.of(productId));
    }

    /** Queues a new brand name for these products and leaves their other fields alone. */
    public long updateBrandName(List<UUID> productIds, String brandName) {
        applySettings();
        return send(HttpMethod.PUT, WRITE_PATH, productIds.stream().map(id -> new BrandNameUpdate(id, brandName)).toList());
    }

    public List<UUID> findIdsByBrand(UUID brandId) {
        return findIds("brandId = \"" + brandId + "\"");
    }

    /** The products of the category and of every category below it. */
    public List<UUID> findIdsByCategory(UUID categoryId) {
        return findIds("categoryIds = \"" + categoryId + "\"");
    }

    public List<UUID> findAllIds() {
        return findIds(null);
    }

    private List<UUID> findIds(String filter) {
        applySettings();
        List<UUID> ids = new ArrayList<>();
        DocumentPage page;
        do {
            page = call(HttpMethod.POST, DOCUMENTS_PATH + "/fetch", new FetchRequest(ids.size(), FETCH_SIZE, List.of("id"), filter), DocumentPage.class);
            page.results().forEach(document -> ids.add(document.id()));
        } while (!page.results().isEmpty() && ids.size() < page.total());
        return ids;
    }

    /** Returns when the queued write is applied; throws when Meilisearch refused it or did not get to it in time. */
    public void await(long taskUid) {
        long deadline = System.nanoTime() + TASK_TIMEOUT.toNanos();
        while (true) {
            Task task = call(HttpMethod.GET, "/tasks/" + taskUid, null, Task.class);
            switch (task.status()) {
                case "succeeded" -> {
                    return;
                }
                case "failed", "canceled" -> throw new ExternalServiceException(SERVICE_NAME,
                        "task " + taskUid + " " + task.status() + ": " + (task.error() == null ? "" : task.error().message()));
                default -> pause(taskUid, deadline);
            }
        }
    }

    private static void pause(long taskUid, long deadline) {
        if (System.nanoTime() > deadline) {
            throw new ExternalServiceException(SERVICE_NAME, "task " + taskUid + " is still not done");
        }
        try {
            Thread.sleep(TASK_POLL_INTERVAL);
        } catch (InterruptedException ex) {
            Thread.currentThread().interrupt();
            throw new ExternalServiceException(SERVICE_NAME, "interrupted while waiting for task " + taskUid);
        }
    }

    private long send(HttpMethod method, String path, Object body) {
        return call(method, path, body, QueuedTask.class).taskUid();
    }

    private <T> T call(HttpMethod method, String path, Object body, Class<T> responseType) {
        try {
            RestClient.RequestBodySpec request = restClient.method(method).uri(path);
            if (body != null) {
                request.contentType(MediaType.APPLICATION_JSON).body(body);
            }
            T response = request.retrieve().body(responseType);
            if (response == null) {
                throw new ExternalServiceException(SERVICE_NAME, "empty response of " + path);
            }
            return response;
        } catch (RestClientException ex) {
            throw new ExternalServiceException(SERVICE_NAME, ex.getMessage());
        }
    }

    record QueuedTask(long taskUid) {
    }

    record Task(String status, TaskError error) {
    }

    record TaskError(String message) {
    }

    record BrandNameUpdate(UUID id, String brandName) {
    }

    record FetchRequest(int offset, int limit, List<String> fields, String filter) {
    }

    record DocumentPage(List<DocumentId> results, int total) {
    }

    record DocumentId(UUID id) {
    }
}
