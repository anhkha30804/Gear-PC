package com.ecm.order.promotion.dto.response;

import com.ecm.order.promotion.entity.ApplicationScope;
import com.ecm.order.promotion.entity.DiscountState;
import com.ecm.order.promotion.entity.DiscountStatus;
import com.ecm.order.promotion.entity.DiscountType;

import java.time.Instant;
import java.util.Set;
import java.util.UUID;

public record DiscountResponse(
        UUID id,
        String code,
        String title,
        DiscountType discountType,
        int value,
        ApplicationScope applicationScope,
        Long minOrderAmount,
        Instant startAt,
        Instant endAt,
        String description,
        DiscountStatus status,
        DiscountState state,
        Set<UUID> categoryIds,
        Instant createdAt,
        Instant updatedAt
) {
}
