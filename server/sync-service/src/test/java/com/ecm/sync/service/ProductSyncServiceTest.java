package com.ecm.sync.service;

import com.ecm.common.exception.ExternalServiceException;
import com.ecm.common.response.ApiResponse;
import com.ecm.sync.client.CatalogServiceClient;
import com.ecm.sync.client.ProductIndexClient;
import com.ecm.sync.dto.response.CatalogProductPage;
import com.ecm.sync.dto.response.ProductSyncResponse;
import org.junit.jupiter.api.Test;

import java.util.Arrays;
import java.util.List;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class ProductSyncServiceTest {

    private static final UUID A = UUID.fromString("00000000-0000-0000-0000-0000000000a1");
    private static final UUID B = UUID.fromString("00000000-0000-0000-0000-0000000000a2");
    private static final UUID STALE = UUID.fromString("00000000-0000-0000-0000-0000000000a3");

    private final CatalogServiceClient catalogClient = mock(CatalogServiceClient.class);
    private final ProductIndexService indexService = mock(ProductIndexService.class);
    private final ProductIndexClient index = mock(ProductIndexClient.class);
    private final ProductSyncService service = new ProductSyncService(catalogClient, indexService, index);

    private static CatalogProductPage page(boolean hasNext, UUID nextCursor, UUID... ids) {
        return new CatalogProductPage(Arrays.stream(ids).map(CatalogProductPage.Item::new).toList(), hasNext,
                nextCursor == null ? null : nextCursor.toString());
    }

    @Test
    void everyCatalogPageIsReadAndEveryProductIndexed() {
        when(catalogClient.getProducts(100, null)).thenReturn(ApiResponse.success(page(true, A, A)));
        when(catalogClient.getProducts(100, A)).thenReturn(ApiResponse.success(page(false, null, B)));
        when(index.findAllIds()).thenReturn(List.of(A, B));

        ProductSyncResponse result = service.syncAll();

        assertThat(result).isEqualTo(new ProductSyncResponse(2, 0, 0));
        verify(indexService).queueProduct(A);
        verify(indexService).queueProduct(B);
    }

    @Test
    void aDocumentTheCatalogNoLongerShowsIsCheckedAndCountedAsRemoved() {
        when(catalogClient.getProducts(100, null)).thenReturn(ApiResponse.success(page(false, null, A)));
        when(index.findAllIds()).thenReturn(List.of(A, STALE), List.of(A));

        ProductSyncResponse result = service.syncAll();

        assertThat(result).isEqualTo(new ProductSyncResponse(1, 1, 0));
        verify(indexService).queueProduct(STALE);
    }

    @Test
    void aProductThatFailsIsCountedAndTheOthersStillIndexed() {
        when(catalogClient.getProducts(100, null)).thenReturn(ApiResponse.success(page(false, null, A, B)));
        when(index.findAllIds()).thenReturn(List.of());
        doThrow(new ExternalServiceException("catalog-service", "down")).when(indexService).queueProduct(A);

        ProductSyncResponse result = service.syncAll();

        assertThat(result).isEqualTo(new ProductSyncResponse(1, 0, 1));
        verify(indexService).queueProduct(B);
    }

    @Test
    void aProductTheIndexRefusedIsCountedAsFailed() {
        when(catalogClient.getProducts(100, null)).thenReturn(ApiResponse.success(page(false, null, A, B)));
        when(indexService.queueProduct(A)).thenReturn(1L);
        when(indexService.queueProduct(B)).thenReturn(2L);
        doThrow(new ExternalServiceException("meilisearch", "task 1 failed")).when(index).await(1L);

        assertThat(service.syncAll()).isEqualTo(new ProductSyncResponse(1, 0, 1));
        verify(index).await(2L);
    }
}
