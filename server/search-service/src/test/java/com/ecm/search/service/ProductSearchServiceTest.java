package com.ecm.search.service;

import com.ecm.common.exception.BusinessException;
import com.ecm.common.response.PageResponse;
import com.ecm.search.client.ProductIndexClient;
import com.ecm.search.client.ProductIndexClient.Matching;
import com.ecm.search.dto.request.ProductSearchFilterRequest;
import com.ecm.search.dto.response.ProductSearchResponse;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.data.redis.RedisConnectionFailureException;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.data.redis.core.ValueOperations;

import java.time.Duration;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.stream.IntStream;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.doAnswer;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.verifyNoMoreInteractions;
import static org.mockito.Mockito.when;

class ProductSearchServiceTest {

    private static final ProductSearchFilterRequest NO_FILTER = new ProductSearchFilterRequest(null, null, null, null);

    private static final ProductIndexClient.Result NOTHING = new ProductIndexClient.Result(List.of(), 0);

    private final ProductIndexClient index = mock(ProductIndexClient.class);
    /** Without Redis the cache is off, so every search asks the index. */
    private final ProductSearchService service = new ProductSearchService(index, new SearchResultCache(null, null, Duration.ZERO, 500));

    @BeforeEach
    void theIndexFindsNothingByDefault() {
        when(index.search(anyString(), any(), any(), anyInt(), anyInt())).thenReturn(NOTHING);
    }

    private static ProductSearchResponse hit(String name) {
        return new ProductSearchResponse(UUID.randomUUID(), name, null, "Asus", null, 7_000_000L, 7_000_000L, true, null);
    }

    @SuppressWarnings("unchecked")
    private List<String> filtersFor(ProductSearchFilterRequest filter) {
        service.search("ram", filter, 0, 20);
        ArgumentCaptor<List<String>> filters = ArgumentCaptor.forClass(List.class);
        verify(index).search(eq("ram"), filters.capture(), any(), anyInt(), anyInt());
        return filters.getValue();
    }

    @Test
    void returnsTheMatchesInRankOrderWithThePageTotal() {
        ProductSearchResponse first = hit("RTX 4070");
        ProductSearchResponse second = hit("RTX 4070 Ti");
        when(index.search("rtx 40", List.of(), Matching.ALL, 1, 20)).thenReturn(new ProductIndexClient.Result(List.of(first, second), 41));

        PageResponse<ProductSearchResponse> page = service.search("  rtx 40 ", NO_FILTER, 1, 20);

        assertThat(page.getContent()).containsExactly(first, second);
        assertThat(page.getTotalElements()).isEqualTo(41);
        assertThat(page.getPage()).isEqualTo(1);
    }

    @Test
    void twoWordsMustBothMatchSoAnotherModelIsNotOffered() {
        assertThat(service.search("rtx 4070", NO_FILTER, 0, 20).getContent()).isEmpty();

        verify(index).search("rtx 4070", List.of(), Matching.ALL, 0, 20);
        verifyNoMoreInteractions(index);
    }

    @Test
    void aLongerQueryThatFindsNothingIsTriedAgainWithoutItsLastWords() {
        ProductSearchResponse close = hit("PC RTX 4070 i9");
        when(index.search("pc rtx 4070 pink", List.of(), Matching.LAST, 0, 20)).thenReturn(new ProductIndexClient.Result(List.of(close), 1));

        assertThat(service.search("pc rtx 4070 pink", NO_FILTER, 0, 20).getContent()).containsExactly(close);
    }

    @Test
    void aFilterAloneIsEnough() {
        service.search(null, new ProductSearchFilterRequest(null, null, "Headsets", "Sony", null, 200L, true, null), 0, 5);

        verify(index).search("", List.of("categoryName = \"Headsets\"", "brandName = \"Sony\"", "inStock = true", "inStockPrices <= 200"),
                Matching.ALL, 0, 5);
    }

    @Test
    void withoutAFilterTheSearchIsNotNarrowed() {
        assertThat(filtersFor(NO_FILTER)).isEmpty();
    }

    @Test
    void aCategoryMatchesItsSubCategoriesAndABrandItsOwnProducts() {
        UUID category = UUID.randomUUID();
        UUID brand = UUID.randomUUID();

        assertThat(filtersFor(new ProductSearchFilterRequest(category, brand, null, null)))
                .containsExactly("categoryIds = \"" + category + "\"", "brandId = \"" + brand + "\"");
    }

    @Test
    void bothEndsOfAPriceRangeAreAskedOfTheSameVariant() {
        assertThat(filtersFor(new ProductSearchFilterRequest(null, null, 1_000_000L, 5_000_000L))).containsExactly("prices 1000000 TO 5000000");
    }

    @Test
    void anOpenEndedPriceRangeBoundsOneSideOnly() {
        assertThat(filtersFor(new ProductSearchFilterRequest(null, null, 2_000_000L, null))).containsExactly("prices >= 2000000");
    }

    @Test
    void inStockAndAPriceRangeAreAskedOfTheSameVariant() {
        assertThat(filtersFor(new ProductSearchFilterRequest(null, null, null, null, 1L, 9L, true, null)))
                .containsExactly("inStock = true", "inStockPrices 1 TO 9");
    }

    @Test
    void aNameInAFilterCannotEndItsQuotes() {
        assertThat(filtersFor(new ProductSearchFilterRequest(null, null, null, "a\" OR inStock = true \\", null, null, null, null)))
                .containsExactly("brandName = \"a\\\" OR inStock = true \\\\\"");
    }

    @Test
    void rejectsABlankOrOversizedQueryAndABadPage() {
        assertThatThrownBy(() -> service.search(null, NO_FILTER, 0, 20)).isInstanceOf(BusinessException.class);
        assertThatThrownBy(() -> service.search("   ", NO_FILTER, 0, 20)).isInstanceOf(BusinessException.class);
        assertThatThrownBy(() -> service.search("x".repeat(201), NO_FILTER, 0, 20)).isInstanceOf(BusinessException.class);
        assertThatThrownBy(() -> service.search("rtx", NO_FILTER, -1, 20)).isInstanceOf(BusinessException.class);
        assertThatThrownBy(() -> service.search("rtx", NO_FILTER, 0, 0)).isInstanceOf(BusinessException.class);
        assertThatThrownBy(() -> service.search("rtx", NO_FILTER, 0, 51)).isInstanceOf(BusinessException.class);
        verifyNoInteractions(index);
    }

    @Test
    void aNeedIsSearchedByItsWordsAndMayBeLongerThanAKeyword() {
        String need = "x".repeat(1000);
        service.search(null, new ProductSearchFilterRequest(null, null, null, null, null, null, null, need), 0, 10);
        verify(index).search(need, List.of(), Matching.ALL, 0, 10);

        var oversized = new ProductSearchFilterRequest(null, null, null, null, null, null, null, "x".repeat(1001));
        assertThatThrownBy(() -> service.search(null, oversized, 0, 10)).isInstanceOf(BusinessException.class);
    }

    @Test
    void rejectsANegativePriceOrARangeThatEndsBeforeItStarts() {
        assertThatThrownBy(() -> service.search("ram", new ProductSearchFilterRequest(null, null, -1L, null), 0, 20)).isInstanceOf(BusinessException.class);
        assertThatThrownBy(() -> service.search("ram", new ProductSearchFilterRequest(null, null, null, -5L), 0, 20)).isInstanceOf(BusinessException.class);
        assertThatThrownBy(() -> service.search("ram", new ProductSearchFilterRequest(null, null, 9L, 3L), 0, 20)).isInstanceOf(BusinessException.class);
        verifyNoInteractions(index);
    }

    @Test
    @SuppressWarnings("unchecked")
    void cachesTheTop500InRedisAndSlicesPagesWithoutAskingTheIndexAgain() {
        StringRedisTemplate redisTemplate = mock(StringRedisTemplate.class);
        ValueOperations<String, String> valueOps = mock(ValueOperations.class);
        when(redisTemplate.opsForValue()).thenReturn(valueOps);
        Map<String, String> redisStore = new HashMap<>();
        when(valueOps.get(anyString())).thenAnswer(inv -> redisStore.get(inv.getArgument(0)));
        doAnswer(inv -> redisStore.put(inv.getArgument(0), inv.getArgument(1)))
                .when(valueOps).set(anyString(), anyString(), any(Duration.class));
        var cachedService = new ProductSearchService(index, new SearchResultCache(redisTemplate, new ObjectMapper(), Duration.ofMinutes(5), 500));
        List<ProductSearchResponse> hits = IntStream.range(0, 35).mapToObj(i -> hit("Headset #" + i)).toList();
        when(index.search("headset", List.of(), Matching.ALL, 0, 500)).thenReturn(new ProductIndexClient.Result(hits, 35));

        PageResponse<ProductSearchResponse> page0 = cachedService.search("headset", NO_FILTER, 0, 20);
        PageResponse<ProductSearchResponse> page1 = cachedService.search("headset", NO_FILTER, 1, 20);

        assertThat(page0.getContent()).isEqualTo(hits.subList(0, 20));
        assertThat(page0.getTotalElements()).isEqualTo(35);
        assertThat(page1.getContent()).isEqualTo(hits.subList(20, 35));
        assertThat(page1.getTotalElements()).isEqualTo(35);
        verify(index, times(1)).search(anyString(), any(), any(), anyInt(), anyInt());
    }

    @Test
    @SuppressWarnings("unchecked")
    void asksTheIndexWhenRedisIsDown() {
        StringRedisTemplate redisTemplate = mock(StringRedisTemplate.class);
        ValueOperations<String, String> valueOps = mock(ValueOperations.class);
        when(redisTemplate.opsForValue()).thenReturn(valueOps);
        when(valueOps.get(anyString())).thenThrow(new RedisConnectionFailureException("redis down"));
        var cachedService = new ProductSearchService(index, new SearchResultCache(redisTemplate, new ObjectMapper(), Duration.ofMinutes(5), 500));
        ProductSearchResponse ram = hit("RAM DDR5");
        when(index.search("ddr5", List.of(), Matching.ALL, 0, 500)).thenReturn(new ProductIndexClient.Result(List.of(ram), 1));

        assertThat(cachedService.search("ddr5", NO_FILTER, 0, 20).getContent()).containsExactly(ram);
    }
}
