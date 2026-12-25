package com.ecm.catalog.util.builder;

import com.ecm.catalog.util.compatibility.BuildPart;

import java.util.UUID;

/**
 * A part a build may use, at the price the customer pays for it.
 *
 * @param variantId null for a part the customer owns that the shop does not sell
 * @param stock     units that can be bought
 * @param use       whether the builder is free to drop this part
 */
public record PartOffer(BuildPart part, UUID variantId, UUID productId, long price, int stock, Use use) {

    public enum Use {
        OPTIONAL,
        /** The customer asked for exactly this part. */
        CHOSEN,
        /** The customer has it already, so it costs nothing. */
        OWNED
    }

    /** True when the customer decided on this part: it is kept even below the minimum, and reported instead. */
    public boolean fixed() {
        return use != Use.OPTIONAL;
    }

    /** Each offer is one object per request, and comparing whole specifications would slow every cache of the builder. */
    @Override
    public boolean equals(Object other) {
        return this == other;
    }

    @Override
    public int hashCode() {
        return System.identityHashCode(this);
    }
}
