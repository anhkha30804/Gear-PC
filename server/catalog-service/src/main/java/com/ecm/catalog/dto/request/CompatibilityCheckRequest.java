package com.ecm.catalog.dto.request;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

import java.util.Map;
import java.util.UUID;

/**
 * The parts chosen so far.
 *
 * @param slots      hardware type code to variant id, for example {@code "CPU" -> id}; monitors and other accessories may be sent and are ignored
 * @param quantities units per slot, for example two RAM kits; a slot left out counts as one
 */
public record CompatibilityCheckRequest(
        @NotEmpty @Size(max = 20) Map<String, @NotNull UUID> slots,
        @Size(max = 20) Map<String, @NotNull @Min(1) @Max(10) Integer> quantities
) {

    public int quantity(String slot) {
        return quantities == null ? 1 : quantities.getOrDefault(slot, 1);
    }
}
