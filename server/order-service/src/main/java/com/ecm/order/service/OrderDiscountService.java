package com.ecm.order.service;

import com.ecm.common.exception.BusinessException;
import com.ecm.order.exception.OrderErrorCode;
import com.ecm.order.promotion.dto.request.ApplyDiscountRequest;
import com.ecm.order.promotion.dto.request.ApplyDiscountRequest.DiscountCartItemRequest;
import com.ecm.order.promotion.dto.response.ApplyDiscountResponse;
import com.ecm.order.promotion.service.DiscountApplyService;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;

import java.util.List;

/** What a cart is discounted by at checkout. This is the only place where an order uses the promotion package. */
@Component
@RequiredArgsConstructor
public class OrderDiscountService {

    private final DiscountApplyService discountApplyService;

    /** Whatever the reason a code is refused for, the order answers with one error; the reason is kept as its cause. */
    public ApplyDiscountResponse apply(String code, List<DiscountCartItemRequest> lines, long grossSubtotal) {
        try {
            return discountApplyService.apply(new ApplyDiscountRequest(code, grossSubtotal, lines));
        } catch (BusinessException ex) {
            throw new BusinessException(OrderErrorCode.DISCOUNT_NOT_APPLICABLE, OrderErrorCode.DISCOUNT_NOT_APPLICABLE.getDefaultMessage(), ex);
        }
    }
}
