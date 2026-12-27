package com.ecm.order.promotion.dto.request;

import com.ecm.order.promotion.entity.DiscountStatus;
import jakarta.validation.constraints.NotNull;

public record UpdateDiscountStatusRequest(@NotNull DiscountStatus status) {
}
