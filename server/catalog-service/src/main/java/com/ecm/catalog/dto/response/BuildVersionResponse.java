package com.ecm.catalog.dto.response;

import com.ecm.catalog.dto.request.BuildSuggestionRequest;
import com.ecm.catalog.entity.SuggestionNotes;
import com.ecm.catalog.util.builder.PartOffer;
import com.ecm.catalog.util.compatibility.PartSlot;

import java.util.List;
import java.util.UUID;

/**
 * One version of a build: as it was saved, and what it would cost today.
 *
 * @param notes             only for a proposal
 * @param totalPrice        VND when the version was made, without the parts the customer owns
 * @param compatibility     result of the rules when the version was made
 * @param currentTotalPrice null when a part is no longer on sale
 * @param available         true when every part can be bought now in the quantity needed
 */
public record BuildVersionResponse(
        BuildVersionSummaryResponse version,
        BuildSuggestionRequest wishes,
        SuggestionNotes notes,
        long totalPrice,
        Long currentTotalPrice,
        boolean available,
        List<Part> parts,
        CompatibilityCheckResponse compatibility
) {

    /** {@code variantId} and {@code productId} are null for a part the customer owns that the shop does not sell; an owned part costs 0. */
    public record Part(PartSlot slot, UUID variantId, UUID productId, String name, int quantity, long unitPrice, Long currentUnitPrice,
                       boolean available, PartOffer.Use use) {
    }
}
