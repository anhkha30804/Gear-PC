package com.ecm.order.dto.request;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.PositiveOrZero;
import jakarta.validation.constraints.Size;

import java.util.List;
import java.util.UUID;

/**
 * Several products the customer confirmed together, such as the parts of a PC.
 *
 * @param idempotencyKey one per confirmation: sending it again adds nothing
 * @param expectedTotal  VND the customer was shown for exactly these items
 */
public record AddAllToCartRequest(
        @NotNull UUID idempotencyKey,
        @NotEmpty @Size(max = 20) List<@NotNull @Valid AddToCartRequest> items,
        @NotNull @PositiveOrZero Long expectedTotal
) {
}
