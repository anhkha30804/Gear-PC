package com.ecm.order.service;

import com.ecm.common.exception.BusinessException;
import com.ecm.order.exception.OrderErrorCode;
import com.ecm.order.promotion.dto.request.ApplyDiscountRequest;
import com.ecm.order.promotion.dto.request.ApplyDiscountRequest.DiscountCartItemRequest;
import com.ecm.order.promotion.dto.response.ApplyDiscountResponse;
import com.ecm.order.promotion.dto.response.ApplyDiscountResponse.ItemDiscountResponse;
import com.ecm.order.promotion.exception.PromotionErrorCode;
import com.ecm.order.promotion.service.DiscountApplyService;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.EnumSource;

import java.util.List;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class OrderDiscountServiceTest {

    private static final UUID VARIANT = UUID.randomUUID();
    private static final List<DiscountCartItemRequest> LINES = List.of(new DiscountCartItemRequest(VARIANT, 2, 500, UUID.randomUUID()));

    private final DiscountApplyService discounts = mock(DiscountApplyService.class);
    private final OrderDiscountService service = new OrderDiscountService(discounts);

    @Test
    void theCartIsPricedWithItsCodeAndSubtotal() {
        ApplyDiscountResponse answer = new ApplyDiscountResponse(null, 500, null, 200, List.of(new ItemDiscountResponse(VARIANT, UUID.randomUUID(), 300)));
        when(discounts.apply(new ApplyDiscountRequest("CODE", 1000, LINES))).thenReturn(answer);

        assertSame(answer, service.apply("CODE", LINES, 1000));
    }

    @ParameterizedTest
    @EnumSource(value = PromotionErrorCode.class,
            names = {"DISCOUNT_NOT_APPLICABLE", "DISCOUNT_INACTIVE", "MINIMUM_ORDER_NOT_MET", "INVALID_DISCOUNT_VALUE"})
    void everyRefusalOfACodeIsTheSameOrderError(PromotionErrorCode reason) {
        when(discounts.apply(any())).thenThrow(new BusinessException(reason));

        BusinessException rejected = assertThrows(BusinessException.class, () -> service.apply("BAD", LINES, 1000));

        assertEquals(OrderErrorCode.DISCOUNT_NOT_APPLICABLE, rejected.getErrorCode());
    }
}
