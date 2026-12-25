package com.ecm.sync.config;

import com.ecm.sync.client.ProductIndexClient;
import com.ecm.sync.dto.response.ProductSyncResponse;
import com.ecm.sync.service.ProductSyncService;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.stereotype.Component;

import java.time.Duration;

/**
 * Creates the product index at startup and, when it is empty (a new machine, a lost volume), fills it from the catalog.
 * It runs beside the application, because the catalog may start later than this service.
 */
@Slf4j
@Component
public class SearchIndexInitializer implements ApplicationRunner {

    private static final int MAX_ATTEMPTS = 20;
    private static final Duration RETRY_DELAY = Duration.ofSeconds(15);

    private final ProductIndexClient index;
    private final ProductSyncService syncService;
    private final Duration retryDelay;

    @Autowired
    public SearchIndexInitializer(ProductIndexClient index, ProductSyncService syncService) {
        this(index, syncService, RETRY_DELAY);
    }

    SearchIndexInitializer(ProductIndexClient index, ProductSyncService syncService, Duration retryDelay) {
        this.index = index;
        this.syncService = syncService;
        this.retryDelay = retryDelay;
    }

    @Override
    public void run(ApplicationArguments args) {
        Thread.ofVirtual().name("search-index-init").start(this::initialize);
    }

    void initialize() {
        for (int attempt = 1; attempt <= MAX_ATTEMPTS; attempt++) {
            try {
                index.applySettings();
                if (index.findAllIds().isEmpty()) {
                    ProductSyncResponse result = syncService.syncAll();
                    log.info("The product index was empty and is filled from the catalog: {}", result);
                }
                return;
            } catch (RuntimeException ex) {
                log.warn("The product index is not ready (attempt {} of {}): {}", attempt, MAX_ATTEMPTS, ex.getMessage());
            }
            try {
                Thread.sleep(retryDelay);
            } catch (InterruptedException ex) {
                Thread.currentThread().interrupt();
                return;
            }
        }
    }
}
