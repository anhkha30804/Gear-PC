package com.ecm.order.promotion.controller;

import com.ecm.common.exception.BusinessException;
import com.ecm.common.exception.GlobalExceptionHandler;
import com.ecm.common.exception.ResourceNotFoundException;
import com.ecm.common.security.JwtClaimsAuthenticationConverter;
import com.ecm.order.config.SecurityConfig;
import com.ecm.order.promotion.dto.response.ApplyDiscountResponse;
import com.ecm.order.promotion.dto.response.ApplyDiscountResponse.ItemDiscountResponse;
import com.ecm.order.promotion.dto.response.AvailableDiscountResponse;
import com.ecm.order.promotion.entity.DiscountStatus;
import com.ecm.order.promotion.entity.DiscountType;
import com.ecm.order.promotion.exception.PromotionErrorCode;
import com.ecm.order.promotion.service.DiscountApplyService;
import com.ecm.order.promotion.service.DiscountService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.EnumSource;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Import;
import org.springframework.http.HttpMethod;
import org.springframework.http.MediaType;
import org.springframework.security.config.annotation.web.configuration.EnableWebSecurity;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationConverter;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.context.junit.jupiter.web.SpringJUnitWebConfig;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.request.MockHttpServletRequestBuilder;
import org.springframework.test.web.servlet.request.RequestPostProcessor;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.context.WebApplicationContext;
import org.springframework.web.servlet.config.annotation.EnableWebMvc;

import java.time.Instant;
import java.util.List;
import java.util.UUID;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.jwt;
import static org.springframework.security.test.web.servlet.setup.SecurityMockMvcConfigurers.springSecurity;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.request;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/** What the web and the order see of the discounts: who may call which route, the fields and the error keys. */
@SpringJUnitWebConfig(DiscountControllerTest.WebLayer.class)
class DiscountControllerTest {

    private static final UUID ACCOUNT = UUID.randomUUID();
    private static final UUID DISCOUNT = UUID.randomUUID();
    private static final UUID VARIANT = UUID.randomUUID();
    private static final String CART = """
            {"code":"TET","orderAmount":1000,"items":[{"productVariantId":"%s","quantity":2,"unitPrice":500,"categoryId":null}]}
            """.formatted(VARIANT);
    private static final String DEFINITION = """
            {"code":"TET","title":"Tet","discountType":"PERCENT","value":10,"applicationScope":"ORDER",
             "startAt":"2026-01-01T00:00:00Z","endAt":"2026-02-01T00:00:00Z"}
            """;

    @Configuration
    @EnableWebMvc
    @EnableWebSecurity
    @Import({DiscountController.class, SecurityConfig.class, GlobalExceptionHandler.class})
    static class WebLayer {

        @Bean
        JwtAuthenticationConverter jwtAuthenticationConverter() {
            JwtAuthenticationConverter converter = new JwtAuthenticationConverter();
            converter.setJwtGrantedAuthoritiesConverter(new JwtClaimsAuthenticationConverter());
            return converter;
        }
    }

    @Autowired
    private WebApplicationContext context;
    @MockitoBean
    private DiscountService discountService;
    @MockitoBean
    private DiscountApplyService discountApplyService;
    @MockitoBean
    private JwtDecoder jwtDecoder;

    private MockMvc mvc;

    @BeforeEach
    void setUp() {
        mvc = MockMvcBuilders.webAppContextSetup(context).apply(springSecurity()).build();
    }

    @Test
    void aVisitorSeesTheAvailableCodesWithTheFieldsOfTheHomePage() throws Exception {
        when(discountService.listAvailable()).thenReturn(List.of(new AvailableDiscountResponse(
                "TET", "Tet", "For everyone", DiscountType.PERCENT, 10, 500L, Instant.parse("2026-02-01T00:00:00Z"))));

        mvc.perform(get("/discounts/available"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.message").value("SUCCESS"))
                .andExpect(jsonPath("$.errors").isEmpty())
                .andExpect(jsonPath("$.data[0].code").value("TET"))
                .andExpect(jsonPath("$.data[0].discountType").value("PERCENT"))
                .andExpect(jsonPath("$.data[0].value").value(10))
                .andExpect(jsonPath("$.data[0].minOrderAmount").value(500))
                .andExpect(jsonPath("$.data[0].endAt").value("2026-02-01T00:00:00Z"))
                .andExpect(jsonPath("$.data[0].id").doesNotExist());
    }

    @Test
    void aVisitorMayNotPriceACart() throws Exception {
        mvc.perform(json(post("/discounts/apply"), CART))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.message").value("UNAUTHORIZED"));

        verifyNoInteractions(discountApplyService);
    }

    @Test
    void aCustomerPricesACart() throws Exception {
        when(discountApplyService.apply(any())).thenReturn(new ApplyDiscountResponse(
                DISCOUNT, 150, DISCOUNT, 100, List.of(new ItemDiscountResponse(VARIANT, DISCOUNT, 50))));

        mvc.perform(json(post("/discounts/apply"), CART).with(role("CUSTOMER")))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.discountId").value(DISCOUNT.toString()))
                .andExpect(jsonPath("$.data.discountAmount").value(150))
                .andExpect(jsonPath("$.data.orderDiscountId").value(DISCOUNT.toString()))
                .andExpect(jsonPath("$.data.orderDiscountAmount").value(100))
                .andExpect(jsonPath("$.data.itemDiscounts[0].productVariantId").value(VARIANT.toString()))
                .andExpect(jsonPath("$.data.itemDiscounts[0].discountAmount").value(50));
    }

    /** The checkout page shows a text of its own for each of these keys. */
    @ParameterizedTest
    @EnumSource(value = PromotionErrorCode.class,
            names = {"DISCOUNT_NOT_APPLICABLE", "DISCOUNT_INACTIVE", "MINIMUM_ORDER_NOT_MET", "INVALID_DISCOUNT_VALUE"})
    void aRejectedCodeKeepsItsOwnErrorKey(PromotionErrorCode reason) throws Exception {
        when(discountApplyService.apply(any())).thenThrow(new BusinessException(reason));

        mvc.perform(json(post("/discounts/apply"), CART).with(role("CUSTOMER")))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.message").value(reason.name()))
                .andExpect(jsonPath("$.data").isEmpty());
    }

    @ParameterizedTest
    @ValueSource(strings = {
            "{\"orderAmount\":0,\"items\":[]}",
            "{\"orderAmount\":-1,\"items\":[{\"productVariantId\":\"7f1c1c52-5a3e-4a43-9d6c-0d3f5a0f2f11\",\"quantity\":1,\"unitPrice\":1}]}",
            "{\"orderAmount\":1,\"items\":[{\"productVariantId\":null,\"quantity\":1,\"unitPrice\":1}]}",
            "{\"orderAmount\":1,\"items\":[{\"productVariantId\":\"7f1c1c52-5a3e-4a43-9d6c-0d3f5a0f2f11\",\"quantity\":0,\"unitPrice\":1}]}"})
    void aCartThatMakesNoSenseIsRejectedBeforeItIsPriced(String cart) throws Exception {
        mvc.perform(json(post("/discounts/apply"), cart).with(role("CUSTOMER")))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.message").value("VALIDATION_ERROR"));

        verifyNoInteractions(discountApplyService);
    }

    @ParameterizedTest
    @ValueSource(strings = {"GET /discounts", "POST /discounts", "GET /discounts/{id}", "PUT /discounts/{id}",
            "PATCH /discounts/{id}/status", "DELETE /discounts/{id}"})
    void onlyAnEmployeeManagesDiscounts(String route) throws Exception {
        String[] parts = route.replace("{id}", DISCOUNT.toString()).split(" ");
        HttpMethod method = HttpMethod.valueOf(parts[0]);

        mvc.perform(json(request(method, parts[1]), DEFINITION)).andExpect(status().isUnauthorized());
        mvc.perform(json(request(method, parts[1]), DEFINITION).with(role("CUSTOMER")))
                .andExpect(status().isForbidden())
                .andExpect(jsonPath("$.message").value("FORBIDDEN"));

        verifyNoInteractions(discountService);
    }

    @Test
    void anEmployeeReachesEveryManagementRouteAsThemself() throws Exception {
        mvc.perform(get("/discounts").param("state", "RUNNING").with(role("EMPLOYEE"))).andExpect(status().isOk());
        mvc.perform(get("/discounts/" + DISCOUNT).with(role("EMPLOYEE"))).andExpect(status().isOk());
        mvc.perform(json(post("/discounts"), DEFINITION).with(role("EMPLOYEE"))).andExpect(status().isCreated());
        mvc.perform(json(put("/discounts/" + DISCOUNT), DEFINITION).with(role("EMPLOYEE"))).andExpect(status().isOk());
        mvc.perform(json(patch("/discounts/" + DISCOUNT + "/status"), "{\"status\":\"INACTIVE\"}").with(role("EMPLOYEE")))
                .andExpect(status().isOk());
        mvc.perform(delete("/discounts/" + DISCOUNT).with(role("EMPLOYEE"))).andExpect(status().isOk());

        verify(discountService).create(any(), eq(ACCOUNT));
        verify(discountService).update(eq(DISCOUNT), any(), eq(ACCOUNT));
        verify(discountService).updateStatus(DISCOUNT, DiscountStatus.INACTIVE, ACCOUNT);
        verify(discountService).delete(DISCOUNT, ACCOUNT);
    }

    @Test
    void managementErrorsKeepTheirStatusAndKey() throws Exception {
        when(discountService.create(any(), any())).thenThrow(new BusinessException(PromotionErrorCode.DISCOUNT_CODE_ALREADY_EXISTS));
        when(discountService.get(DISCOUNT)).thenThrow(new ResourceNotFoundException("Discount", DISCOUNT));

        mvc.perform(json(post("/discounts"), DEFINITION).with(role("EMPLOYEE")))
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.message").value("DISCOUNT_CODE_ALREADY_EXISTS"));
        mvc.perform(get("/discounts/" + DISCOUNT).with(role("EMPLOYEE"))).andExpect(status().isNotFound());
        mvc.perform(get("/discounts").param("state", "NONSENSE").with(role("EMPLOYEE")))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.message").value("BAD_REQUEST"));
    }

    private static MockHttpServletRequestBuilder json(MockHttpServletRequestBuilder request, String body) {
        return request.contentType(MediaType.APPLICATION_JSON).content(body);
    }

    private static RequestPostProcessor role(String role) {
        return jwt().jwt(token -> token.claim("accountId", ACCOUNT.toString()).claim("role", role))
                .authorities(new JwtClaimsAuthenticationConverter());
    }
}
