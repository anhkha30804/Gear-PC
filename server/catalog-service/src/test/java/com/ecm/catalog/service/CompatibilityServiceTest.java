package com.ecm.catalog.service;

import com.ecm.catalog.controller.CompatibilityController;
import com.ecm.catalog.dto.request.CompatibilityCheckRequest;
import com.ecm.catalog.dto.response.CompatibilityCheckResponse;
import com.ecm.catalog.entity.CatalogStatus;
import com.ecm.catalog.entity.Category;
import com.ecm.catalog.entity.HardwareTypeEntity;
import com.ecm.catalog.entity.Product;
import com.ecm.catalog.entity.ProductVariant;
import com.ecm.catalog.exception.CatalogErrorCode;
import com.ecm.catalog.repository.CategoryRepository;
import com.ecm.catalog.repository.ProductRepository;
import com.ecm.catalog.repository.ProductVariantRepository;
import com.ecm.common.exception.BusinessException;
import com.ecm.common.exception.ResourceNotFoundException;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.anyCollection;
import static org.mockito.ArgumentMatchers.anyList;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class CompatibilityServiceTest {

    private final List<ProductVariant> variants = new ArrayList<>();
    private final List<Product> products = new ArrayList<>();
    private final List<Category> categories = new ArrayList<>();
    private CompatibilityService service;
    private MockMvc mvc;

    @BeforeEach
    void setUp() {
        ProductVariantRepository variantRepository = mock(ProductVariantRepository.class);
        ProductRepository productRepository = mock(ProductRepository.class);
        CategoryRepository categoryRepository = mock(CategoryRepository.class);
        when(variantRepository.findAllById(anyList())).thenReturn(variants);
        when(productRepository.findAllById(anyList())).thenReturn(products);
        when(categoryRepository.findAllWithHardwareTypeByIdIn(anyCollection())).thenReturn(categories);
        service = new CompatibilityService(variantRepository, productRepository, categoryRepository);
        mvc = MockMvcBuilders.standaloneSetup(new CompatibilityController(service)).build();
    }

    @Test
    void answersInTheShapeTheStorefrontReads() throws Exception {
        UUID cpu = add("CPU", "CPU Intel Core i5-12400F", Map.of("socket", "LGA1700", "tdp_watts", 65), CatalogStatus.ACTIVE);
        UUID board = add("MAINBOARD", "Mainboard B650", Map.of("socket", "AM5"), CatalogStatus.ACTIVE);
        UUID psu = add("PSU", "PSU 650W", Map.of("wattage", 650), CatalogStatus.ACTIVE);

        mvc.perform(post("/compatibility/check").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"slots\":{\"CPU\":\"%s\",\"MAINBOARD\":\"%s\",\"PSU\":\"%s\"}}".formatted(cpu, board, psu)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.overall").value("INCOMPATIBLE"))
                .andExpect(jsonPath("$.data.verdict").value("INCOMPATIBLE"))
                .andExpect(jsonPath("$.data.rules_version").isNotEmpty())
                .andExpect(jsonPath("$.data.missing_parts[0]").value("RAM"))
                .andExpect(jsonPath("$.data.results[0].rule").value("CPU_MOBO_SOCKET"))
                .andExpect(jsonPath("$.data.results[0].slot_a").value("CPU"))
                .andExpect(jsonPath("$.data.results[0].slot_b").value("MAINBOARD"))
                .andExpect(jsonPath("$.data.results[0].missing_attributes").isEmpty())
                .andExpect(jsonPath("$.data.power.estimated_tdp_watts").value(165))
                .andExpect(jsonPath("$.data.power.recommended_psu_watts").value(207))
                .andExpect(jsonPath("$.data.power.selected_psu_watts").value(650))
                .andExpect(jsonPath("$.data.power.is_sufficient").value(true));
    }

    @Test
    void rejectsARequestWithoutPartsOrWithABadQuantity() throws Exception {
        for (String body : List.of("{}", "{\"slots\":{}}",
                "{\"slots\":{\"RAM\":\"%s\"},\"quantities\":{\"RAM\":0}}".formatted(UUID.randomUUID()))) {
            mvc.perform(post("/compatibility/check").contentType(MediaType.APPLICATION_JSON).content(body))
                    .andExpect(status().isBadRequest());
        }
    }

    @Test
    void accessoriesAreIgnored() {
        UUID monitor = add("MONITOR", "Màn hình", Map.of(), CatalogStatus.ACTIVE);
        assertEquals(0, check(Map.of("MONITOR", monitor), null).results().size());
    }

    @Test
    void aPartOffSaleIsNotFound() {
        UUID cpu = add("CPU", "CPU", Map.of(), CatalogStatus.INACTIVE);
        assertThrows(ResourceNotFoundException.class, () -> check(Map.of("CPU", cpu), null));
    }

    @Test
    void aPartInTheWrongSlotIsRejected() {
        UUID cpu = add("CPU", "CPU", Map.of(), CatalogStatus.ACTIVE);
        BusinessException error = assertThrows(BusinessException.class, () -> check(Map.of("GPU", cpu), null));
        assertEquals(CatalogErrorCode.BUILD_SLOT_MISMATCH, error.getErrorCode());
    }

    @Test
    void onlyMemoryAndDrivesMayRepeat() {
        UUID cpu = add("CPU", "CPU", Map.of(), CatalogStatus.ACTIVE);
        assertThrows(BusinessException.class, () -> check(Map.of("CPU", cpu), Map.of("CPU", 2)));
    }

    private CompatibilityCheckResponse check(Map<String, UUID> slots, Map<String, Integer> quantities) {
        return service.check(new CompatibilityCheckRequest(slots, quantities));
    }

    private UUID add(String hardwareType, String name, Map<String, Object> specs, CatalogStatus status) {
        UUID id = UUID.randomUUID();
        categories.add(Category.builder().id(id).hardwareType(HardwareTypeEntity.builder().code(hardwareType).build()).build());
        products.add(Product.builder().id(id).categoryId(id).name(name).specifications(specs).status(CatalogStatus.ACTIVE).build());
        variants.add(ProductVariant.builder().id(id).productId(id).status(status).build());
        return id;
    }
}
