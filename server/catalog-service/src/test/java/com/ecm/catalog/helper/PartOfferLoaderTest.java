package com.ecm.catalog.helper;

import com.ecm.catalog.dto.request.BuildSuggestionRequest;
import com.ecm.catalog.dto.request.BuildSuggestionRequest.OwnedPart;
import com.ecm.catalog.entity.CatalogStatus;
import com.ecm.catalog.entity.Category;
import com.ecm.catalog.entity.HardwareTypeEntity;
import com.ecm.catalog.entity.Product;
import com.ecm.catalog.entity.ProductVariant;
import com.ecm.catalog.exception.CatalogErrorCode;
import com.ecm.catalog.repository.CategoryRepository;
import com.ecm.catalog.repository.ProductRepository;
import com.ecm.catalog.repository.ProductVariantRepository;
import com.ecm.catalog.util.builder.GpuMaker;
import com.ecm.catalog.util.builder.PartOffer;
import com.ecm.catalog.util.compatibility.PartSlot;
import com.ecm.catalog.util.performance.PcNeed;
import com.ecm.common.exception.BusinessException;
import com.ecm.common.exception.ResourceNotFoundException;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.stream.Collectors;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyCollection;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class PartOfferLoaderTest {

    private static final UUID ASUS = UUID.randomUUID();
    private static final UUID MSI = UUID.randomUUID();

    private final Map<String, Category> categories = new HashMap<>();
    private final List<Product> products = new ArrayList<>();
    private final List<ProductVariant> variants = new ArrayList<>();
    private PartOfferLoader loader;

    @BeforeEach
    void setUp() {
        CategoryRepository categoryRepository = mock(CategoryRepository.class);
        ProductRepository productRepository = mock(ProductRepository.class);
        ProductVariantRepository variantRepository = mock(ProductVariantRepository.class);
        when(categoryRepository.findByStatus(CatalogStatus.ACTIVE)).thenAnswer(call -> List.copyOf(categories.values()));
        when(productRepository.findByStatusAndCategoryIdIn(any(), anyCollection())).thenReturn(products);
        when(variantRepository.findByProductIdInAndStatusIn(anyCollection(), anyCollection())).thenReturn(variants);
        loader = new PartOfferLoader(categoryRepository, productRepository, variantRepository);
    }

    @Test
    void offersOnlyWhatIsInStockAndOfTheWantedBrand() {
        UUID wanted = add("GPU", ASUS, 5);
        add("GPU", MSI, 5);
        add("GPU", ASUS, 0);
        UUID cpu = add("CPU", MSI, 5);

        List<PartOffer> offers = loader.load(request(Map.of(), Map.of(), Map.of(PartSlot.GPU, ASUS)));

        assertEquals(Set.of(wanted, cpu), offers.stream().map(PartOffer::variantId).collect(Collectors.toSet()));
    }

    @Test
    void theChipOfTheCardCountsAndNotWhoBuiltIt() {
        UUID radeon = add("GPU", ASUS, 5);
        products.getLast().setSpecifications(Map.of("gpu_chip", "RX 7600"));
        add("GPU", ASUS, 5);
        products.getLast().setSpecifications(Map.of("gpu_chip", "RTX 5060"));
        add("GPU", MSI, 5);
        UUID cpu = add("CPU", MSI, 5);

        List<PartOffer> offers = loader.load(new BuildSuggestionRequest(20_000_000L, List.of(PcNeed.CODING), null, null, false, null, null, null,
                null, null, GpuMaker.AMD));

        assertEquals(Set.of(radeon, cpu), offers.stream().map(PartOffer::variantId).collect(Collectors.toSet()));
    }

    @Test
    void anOwnedPartCostsNothingAndMayBeSoldOutOrUnknownToTheShop() {
        UUID soldOut = add("GPU", ASUS, 0);
        var offers = loader.load(request(Map.of(), Map.of(PartSlot.GPU, new OwnedPart(soldOut, null, null),
                PartSlot.CASE, new OwnedPart(null, "My old case", null)), Map.of()));

        assertEquals(2, offers.size());
        assertEquals(0, offers.stream().mapToLong(PartOffer::price).sum());
        assertNull(offers.stream().filter(offer -> offer.part().slot() == PartSlot.CASE).findFirst().orElseThrow().variantId());
    }

    @Test
    void thePowerOfAnOwnedCardIsThatOfTheHungriestOneSoldWithItsChip() {
        add("GPU", ASUS, 0);
        products.getLast().setSpecifications(Map.of("gpu_chip", "RTX 3060", "tdp_watts", 170));
        add("GPU", MSI, 1);
        products.getLast().setSpecifications(Map.of("gpu_chip", "RTX 3060", "tdp_watts", 180));

        assertEquals(180.0, powerOfOwned(Map.of("gpu_chip", "rtx 3060")));
        assertEquals(200.0, powerOfOwned(Map.of("gpu_chip", "RTX 3060", "tdp_watts", 200)));
        assertNull(powerOfOwned(Map.of("gpu_chip", "GTX 1070")));
    }

    private Double powerOfOwned(Map<String, Object> specifications) {
        return loader.load(request(Map.of(), Map.of(PartSlot.GPU, new OwnedPart(null, "My card", specifications)), Map.of())).stream()
                .filter(offer -> offer.use() == PartOffer.Use.OWNED).findFirst().orElseThrow().part().number("tdp_watts");
    }

    @Test
    void refusesAChosenPartThatCannotBeBoughtOrIsInTheWrongSlot() {
        UUID soldOut = add("GPU", ASUS, 0);
        UUID cpu = add("CPU", ASUS, 1);

        assertEquals(CatalogErrorCode.BUILD_PART_OUT_OF_STOCK, codeOf(Map.of(PartSlot.GPU, soldOut)));
        assertEquals(CatalogErrorCode.BUILD_SLOT_MISMATCH, codeOf(Map.of(PartSlot.GPU, cpu)));
        assertThrows(ResourceNotFoundException.class, () -> loader.load(request(Map.of(PartSlot.CPU, UUID.randomUUID()), Map.of(), Map.of())));
    }

    private Object codeOf(Map<PartSlot, UUID> chosen) {
        return assertThrows(BusinessException.class, () -> loader.load(request(chosen, Map.of(), Map.of()))).getErrorCode();
    }

    private static BuildSuggestionRequest request(Map<PartSlot, UUID> chosen, Map<PartSlot, OwnedPart> owned, Map<PartSlot, UUID> brands) {
        return new BuildSuggestionRequest(20_000_000L, List.of(PcNeed.CODING), null, null, false, chosen, owned, brands, null, null, null);
    }

    private UUID add(String type, UUID brand, int stock) {
        Category category = categories.computeIfAbsent(type, code -> Category.builder().id(UUID.randomUUID())
                .hardwareType(HardwareTypeEntity.builder().code(code).build()).build());
        Product product = Product.builder().id(UUID.randomUUID()).name(type).brandId(brand).categoryId(category.getId())
                .specifications(Map.of()).build();
        ProductVariant variant = ProductVariant.builder().id(UUID.randomUUID()).productId(product.getId()).price(1_000L).quantity(stock)
                .status(CatalogStatus.ACTIVE).build();
        products.add(product);
        variants.add(variant);
        return variant.getId();
    }
}
