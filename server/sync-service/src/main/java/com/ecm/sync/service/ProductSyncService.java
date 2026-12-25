package com.ecm.sync.service;

import com.ecm.sync.client.CatalogServiceClient;
import com.ecm.sync.client.ProductIndexClient;
import com.ecm.sync.dto.response.CatalogProductPage;
import com.ecm.sync.dto.response.ProductSyncResponse;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/**
 * Rebuilds the whole product index from the catalog, for the first fill or to repair an index that drifted.
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class ProductSyncService {

    private static final int CATALOG_PAGE_SIZE = 100;

    private final CatalogServiceClient catalogClient;
    private final ProductIndexService indexService;
    private final ProductIndexClient index;

    public ProductSyncResponse syncAll() {
        // 1. Every product the catalog lists is queued again; one failing product does not stop the others
        Set<UUID> seen = new HashSet<>();
        Map<UUID, Long> tasks = new LinkedHashMap<>();
        UUID cursor = null;
        boolean hasNext = true;
        while (hasNext) {
            CatalogProductPage page = catalogClient.getProducts(CATALOG_PAGE_SIZE, cursor).getData();
            for (CatalogProductPage.Item item : page.items()) {
                seen.add(item.id());
                queue(item.id(), tasks);
            }
            hasNext = page.hasNext();
            cursor = hasNext ? UUID.fromString(page.nextCursor()) : null;
        }
        int indexed = countDone(tasks);

        // 2. A document the list did not mention is asked about once more; the catalog's 404 removes it
        Map<UUID, Long> staleTasks = new LinkedHashMap<>();
        List<UUID> unlisted = index.findAllIds().stream().filter(id -> !seen.contains(id)).toList();
        unlisted.forEach(id -> queue(id, staleTasks));
        int checked = countDone(staleTasks);
        int removed = 0;
        if (!staleTasks.isEmpty()) {
            Set<UUID> left = new HashSet<>(index.findAllIds());
            removed = (int) staleTasks.keySet().stream().filter(id -> !left.contains(id)).count();
        }
        return new ProductSyncResponse(indexed, removed, seen.size() - indexed + unlisted.size() - checked);
    }

    private void queue(UUID productId, Map<UUID, Long> tasks) {
        try {
            tasks.put(productId, indexService.queueProduct(productId));
        } catch (RuntimeException ex) {
            log.warn("Product {} could not be indexed: {}", productId, ex.getMessage());
        }
    }

    private int countDone(Map<UUID, Long> tasks) {
        int done = 0;
        for (Map.Entry<UUID, Long> task : tasks.entrySet()) {
            try {
                index.await(task.getValue());
                done++;
            } catch (RuntimeException ex) {
                log.warn("Product {} could not be indexed: {}", task.getKey(), ex.getMessage());
            }
        }
        return done;
    }
}
