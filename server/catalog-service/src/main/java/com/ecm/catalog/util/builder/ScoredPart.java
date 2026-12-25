package com.ecm.catalog.util.builder;

import com.ecm.catalog.util.performance.PcNeed;

import java.util.List;
import java.util.Map;

/**
 * A part, how many of it, and what it adds to the score of a build.
 *
 * @param model     what the customer sees as one choice: the tray and the boxed CPU, or every brand of one card, share it
 * @param shares    points (0-100) times the weight of the part, per main need
 * @param gameScore null for parts other than a CPU or a card, and for those without a score
 */
record ScoredPart(PartOffer offer, int quantity, String model, Map<PcNeed, Double> shares, Double gameScore) {

    long price() {
        return offer.price() * quantity;
    }

    /** Average over the needs; a need listed twice counts twice. */
    double value(List<PcNeed> needs) {
        double sum = 0;
        for (PcNeed need : needs) {
            sum += shares.get(need);
        }
        return sum / needs.size();
    }

    boolean scoresAtLeast(ScoredPart other) {
        return shares.entrySet().stream().allMatch(share -> share.getValue() >= other.shares.get(share.getKey()));
    }
}
