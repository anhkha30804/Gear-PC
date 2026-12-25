package com.ecm.catalog.dto.request;

import com.ecm.catalog.util.compatibility.PartSlot;
import jakarta.validation.Valid;
import jakarta.validation.constraints.AssertTrue;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

import java.util.Map;
import java.util.Set;
import java.util.UUID;

/**
 * Changes some parts of a version and keeps the others.
 *
 * @param idempotencyKey made by the caller, one per request: sending it again returns what the first call saved
 * @param changes        the part to put in a slot, whether the slot is taken or empty; the same variant with another quantity is fine too
 * @param removedSlots   slots to empty
 */
public record EditBuildRequest(
        @NotNull UUID idempotencyKey,
        @Size(max = 9) Map<PartSlot, @NotNull @Valid PartChange> changes,
        @Size(max = 9) Set<@NotNull PartSlot> removedSlots
) {

    /** {@code quantity} counts units of the product, so a kit of two memory modules is one; 1 when left out. */
    public record PartChange(@NotNull UUID variantId, @Min(1) @Max(10) Integer quantity) {

        public PartChange {
            quantity = quantity == null ? 1 : quantity;
        }
    }

    public EditBuildRequest {
        changes = changes == null ? Map.of() : changes;
        removedSlots = removedSlots == null ? Set.of() : removedSlots;
    }

    @AssertTrue(message = "Change or remove at least one part, and do not do both to the same slot")
    public boolean isMeaningful() {
        return !(changes.isEmpty() && removedSlots.isEmpty()) && removedSlots.stream().noneMatch(changes::containsKey);
    }
}
