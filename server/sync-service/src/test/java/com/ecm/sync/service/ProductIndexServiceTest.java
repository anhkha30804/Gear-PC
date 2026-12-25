package com.ecm.sync.service;

import com.ecm.common.exception.ExternalServiceException;
import com.ecm.common.exception.ResourceNotFoundException;
import com.ecm.common.response.ApiResponse;
import com.ecm.sync.client.CatalogServiceClient;
import com.ecm.sync.client.ProductIndexClient;
import com.ecm.sync.dto.response.CatalogCategoryResponse;
import com.ecm.sync.dto.response.CatalogProductResponse;
import com.ecm.sync.entity.ProductDocument;
import com.ecm.sync.mapper.ProductDocumentMapperImpl;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;

import java.util.List;
import java.util.Map;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

class ProductIndexServiceTest {

    private static final UUID PRODUCT_ID = UUID.fromString("00000000-0000-0000-0000-0000000000c1");
    private static final UUID BRAND_ID = UUID.fromString("00000000-0000-0000-0000-0000000000c2");
    private static final UUID CATEGORY_ID = UUID.fromString("00000000-0000-0000-0000-0000000000c3");
    private static final UUID PARENT_ID = UUID.fromString("00000000-0000-0000-0000-0000000000c4");
    private static final UUID ROOT_ID = UUID.fromString("00000000-0000-0000-0000-0000000000c5");

    private final CatalogServiceClient catalogClient = mock(CatalogServiceClient.class);
    private final ProductIndexClient index = mock(ProductIndexClient.class);
    private ProductIndexService service;

    @BeforeEach
    void setUp() {
        service = new ProductIndexService(catalogClient, index, new ProductDocumentMapperImpl());
        when(catalogClient.getCategories()).thenReturn(ApiResponse.success(List.of(
                new CatalogCategoryResponse(ROOT_ID, null),
                new CatalogCategoryResponse(PARENT_ID, ROOT_ID),
                new CatalogCategoryResponse(CATEGORY_ID, PARENT_ID))));
    }

    private CatalogProductResponse product(List<CatalogProductResponse.Image> images, List<CatalogProductResponse.Variant> variants) {
        return new CatalogProductResponse(PRODUCT_ID, "RTX 4070", "rtx-4070", BRAND_ID, "Asus", CATEGORY_ID, "Card đồ họa",
                "Fast card", images, variants);
    }

    private ProductDocument savedDocument() {
        ArgumentCaptor<ProductDocument> captor = ArgumentCaptor.forClass(ProductDocument.class);
        verify(index).save(captor.capture());
        return captor.getValue();
    }

    @Test
    void indexesTheProductWithItsPriceRangeStockAndMainImage() {
        when(catalogClient.getProduct(PRODUCT_ID)).thenReturn(ApiResponse.success(product(
                List.of(new CatalogProductResponse.Image("http://img/other.png", false), new CatalogProductResponse.Image("http://img/main.png", true)),
                List.of(new CatalogProductResponse.Variant(9_000_000L, 0), new CatalogProductResponse.Variant(7_000_000L, 3)))));

        service.reindexProduct(PRODUCT_ID);

        ProductDocument document = savedDocument();
        assertThat(document.getId()).isEqualTo(PRODUCT_ID.toString());
        assertThat(document.getName()).isEqualTo("RTX 4070");
        assertThat(document.getBrandId()).isEqualTo(BRAND_ID.toString());
        assertThat(document.getBrandName()).isEqualTo("Asus");
        assertThat(document.getCategoryId()).isEqualTo(CATEGORY_ID.toString());
        assertThat(document.getCategoryName()).isEqualTo("Card đồ họa");
        assertThat(document.getMinPrice()).isEqualTo(7_000_000L);
        assertThat(document.getMaxPrice()).isEqualTo(9_000_000L);
        assertThat(document.getPrices()).containsExactlyInAnyOrder(9_000_000L, 7_000_000L);
        assertThat(document.getInStockPrices()).containsExactly(7_000_000L);
        assertThat(document.isInStock()).isTrue();
        assertThat(document.getMainImageUrl()).isEqualTo("http://img/main.png");
        assertThat(document.getIndexedAt()).isNotNull();
    }

    @Test
    void aProductWithoutVariantsOrImagesIsStillIndexedWithoutPrices() {
        when(catalogClient.getProduct(PRODUCT_ID)).thenReturn(ApiResponse.success(product(null, null)));

        service.reindexProduct(PRODUCT_ID);

        ProductDocument document = savedDocument();
        assertThat(document.getMinPrice()).isNull();
        assertThat(document.getMaxPrice()).isNull();
        assertThat(document.isInStock()).isFalse();
        assertThat(document.getMainImageUrl()).isNull();
    }

    @Test
    void withoutAMainImageTheFirstOneIsUsed() {
        when(catalogClient.getProduct(PRODUCT_ID)).thenReturn(ApiResponse.success(product(
                List.of(new CatalogProductResponse.Image("http://img/first.png", false)), List.of())));

        service.reindexProduct(PRODUCT_ID);

        assertThat(savedDocument().getMainImageUrl()).isEqualTo("http://img/first.png");
    }

    @Test
    void aProductTheCatalogNoLongerShowsIsRemovedFromTheIndex() {
        when(catalogClient.getProduct(PRODUCT_ID)).thenThrow(new ResourceNotFoundException("gone"));
        when(index.delete(PRODUCT_ID)).thenReturn(5L);

        service.reindexProduct(PRODUCT_ID);

        verify(index).await(5L);
        verify(index, never()).save(any());
    }

    @Test
    void aCatalogOutageIsReportedSoTheChangeIsRetried() {
        when(catalogClient.getProduct(PRODUCT_ID)).thenThrow(new ExternalServiceException("catalog-service", "down"));

        assertThatThrownBy(() -> service.reindexProduct(PRODUCT_ID)).isInstanceOf(ExternalServiceException.class);
        verify(index, never()).delete(any());
    }

    @Test
    void aWriteTheIndexRefusedIsReportedSoTheChangeIsRetried() {
        when(catalogClient.getProduct(PRODUCT_ID)).thenReturn(ApiResponse.success(product(null, null)));
        when(index.save(any())).thenReturn(7L);
        doThrow(new ExternalServiceException("meilisearch", "task 7 failed")).when(index).await(7L);

        assertThatThrownBy(() -> service.reindexProduct(PRODUCT_ID)).isInstanceOf(ExternalServiceException.class);
    }

    @Test
    void renamingABrandUpdatesEveryProductOfTheBrandInsideTheIndex() {
        when(index.findIdsByBrand(BRAND_ID)).thenReturn(List.of(PRODUCT_ID));
        when(index.updateBrandName(List.of(PRODUCT_ID), "ASUS ROG")).thenReturn(9L);

        service.renameBrand(BRAND_ID, "ASUS ROG");

        verify(index).await(9L);
        verifyNoInteractions(catalogClient);
    }

    @Test
    void renamingABrandWithoutProductsWritesNothing() {
        service.renameBrand(BRAND_ID, "ASUS ROG");

        verify(index, never()).updateBrandName(any(), any());
    }

    @Test
    void theDocumentKnowsTheCategoryAndEveryParentAboveIt() {
        when(catalogClient.getProduct(PRODUCT_ID)).thenReturn(ApiResponse.success(product(null, null)));

        service.reindexProduct(PRODUCT_ID);

        assertThat(savedDocument().getCategoryIds()).containsExactly(CATEGORY_ID.toString(), PARENT_ID.toString(), ROOT_ID.toString());
    }

    @Test
    void aLoopInTheCategoryDataEndsTheWalkInsteadOfLoopingForever() {
        when(catalogClient.getCategories()).thenReturn(ApiResponse.success(List.of(
                new CatalogCategoryResponse(CATEGORY_ID, PARENT_ID),
                new CatalogCategoryResponse(PARENT_ID, CATEGORY_ID))));
        when(catalogClient.getProduct(PRODUCT_ID)).thenReturn(ApiResponse.success(product(null, null)));

        service.reindexProduct(PRODUCT_ID);

        assertThat(savedDocument().getCategoryIds()).containsExactly(CATEGORY_ID.toString(), PARENT_ID.toString());
    }

    @Test
    void aCategoryAbsentFromTheListStillKeepsItsOwnId() {
        when(catalogClient.getCategories()).thenReturn(ApiResponse.success(List.of()));
        when(catalogClient.getProduct(PRODUCT_ID)).thenReturn(ApiResponse.success(product(null, null)));

        service.reindexProduct(PRODUCT_ID);

        assertThat(savedDocument().getCategoryIds()).containsExactly(CATEGORY_ID.toString());
    }

    @Test
    void aChangedCategoryRebuildsEveryProductBelowIt() {
        UUID other = UUID.fromString("00000000-0000-0000-0000-0000000000c6");
        when(index.findIdsByCategory(PARENT_ID)).thenReturn(List.of(PRODUCT_ID, other));
        when(catalogClient.getProduct(any(UUID.class))).thenReturn(ApiResponse.success(product(null, null)));

        service.reindexCategory(PARENT_ID);

        verify(catalogClient).getProduct(PRODUCT_ID);
        verify(catalogClient).getProduct(other);
        verify(index, times(2)).save(any(ProductDocument.class));
        verify(index, times(2)).await(anyLong());
    }

    @Test
    void theSpecificationsModelSkuAndOptionsCanBeSearched() {
        when(catalogClient.getProduct(PRODUCT_ID)).thenReturn(ApiResponse.success(new CatalogProductResponse(
                PRODUCT_ID, "RTX 4070", "rtx-4070", BRAND_ID, "Asus", CATEGORY_ID, "Card đồ họa",
                "Fast card", Map.of("VRAM", "12GB GDDR6X", "Memory Bus", "192-bit"),
                List.of(),
                List.of(new CatalogProductResponse.Variant(
                        UUID.randomUUID(), "SKU-4070-OC", "TUF-RTX4070-O12G", 15_000_000L, 5,
                        List.of(new CatalogProductResponse.Option("Edition", "OC")))))));

        service.reindexProduct(PRODUCT_ID);

        assertThat(savedDocument().getSpecificationsText())
                .contains("Memory Bus: 192-bit")
                .contains("VRAM: 12GB GDDR6X")
                .contains("model: TUF-RTX4070-O12G")
                .contains("sku: SKU-4070-OC")
                .contains("Edition: OC");
    }
}
