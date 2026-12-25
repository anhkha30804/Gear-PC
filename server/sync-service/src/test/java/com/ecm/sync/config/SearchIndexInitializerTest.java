package com.ecm.sync.config;

import com.ecm.common.exception.ExternalServiceException;
import com.ecm.sync.client.ProductIndexClient;
import com.ecm.sync.dto.response.ProductSyncResponse;
import com.ecm.sync.service.ProductSyncService;
import org.junit.jupiter.api.Test;

import java.time.Duration;
import java.util.List;
import java.util.UUID;

import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class SearchIndexInitializerTest {

    private final ProductIndexClient index = mock(ProductIndexClient.class);
    private final ProductSyncService syncService = mock(ProductSyncService.class);
    private final SearchIndexInitializer initializer = new SearchIndexInitializer(index, syncService, Duration.ZERO);

    @Test
    void anEmptyIndexIsFilledOnceTheCatalogAnswers() {
        when(index.findAllIds()).thenReturn(List.of());
        when(syncService.syncAll())
                .thenThrow(new ExternalServiceException("catalog-service", "starting"))
                .thenReturn(new ProductSyncResponse(1, 0, 0));

        initializer.initialize();

        verify(syncService, times(2)).syncAll();
    }

    @Test
    void anIndexWithProductsIsLeftAlone() {
        when(index.findAllIds()).thenReturn(List.of(UUID.randomUUID()));

        initializer.initialize();

        verify(index).applySettings();
        verify(syncService, never()).syncAll();
    }
}
