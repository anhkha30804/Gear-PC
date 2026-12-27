package com.ecm.order.promotion.mapper;

import com.ecm.order.promotion.dto.response.AvailableDiscountResponse;
import com.ecm.order.promotion.dto.response.DiscountResponse;
import com.ecm.order.promotion.entity.Discount;
import com.ecm.order.promotion.entity.DiscountState;
import org.mapstruct.Mapper;

import java.util.List;
import java.util.Set;
import java.util.UUID;

@Mapper(componentModel = "spring")
public interface DiscountMapper {

    DiscountResponse toResponse(Discount discount, DiscountState state, Set<UUID> categoryIds);

    List<AvailableDiscountResponse> toAvailableList(List<Discount> discounts);
}
