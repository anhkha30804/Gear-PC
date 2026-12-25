package com.ecm.catalog.util.builder;

import com.ecm.catalog.util.compatibility.BuildPart;
import com.ecm.catalog.util.compatibility.CheckStatus;
import com.ecm.catalog.util.compatibility.CompatibilityRule;
import com.ecm.catalog.util.compatibility.Finding;
import com.ecm.catalog.util.compatibility.PcBuild;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Stream;

/**
 * Asks the compatibility rules whether parts may be put together. A build made by the shop accepts no missing data and no
 * warning except a BIOS update, which the shop does itself. Parts the customer decided on may leave a question open.
 */
final class PartFit {

    private record Pair(PartOffer first, PartOffer second) {
    }

    private final Map<Pair, Boolean> known = new HashMap<>();

    /** Always asks the same rules for a pair of slots, so the answer is kept. */
    boolean pair(PartOffer first, PartOffer second, CompatibilityRule... rules) {
        return known.computeIfAbsent(new Pair(first, second), pair -> accepts(List.of(first, second), rules));
    }

    static boolean accepts(List<PartOffer> offers, CompatibilityRule... rules) {
        PcBuild build = new PcBuild(offers.stream().map(PartOffer::part).toList());
        return accepts(build, offers.stream().anyMatch(PartOffer::fixed), rules);
    }

    static boolean accepts(PcBuild build, boolean customersParts, CompatibilityRule... rules) {
        return Stream.of(rules).allMatch(rule -> rule.check(build).map(finding -> accepts(rule, finding, customersParts)).orElse(true));
    }

    static boolean accepts(CompatibilityRule rule, Finding finding, boolean customersParts) {
        return switch (finding.status()) {
            case OK -> true;
            case WARNING -> customersParts || rule == CompatibilityRule.MOBO_BIOS;
            case UNKNOWN -> customersParts || finding.minor();
            case INCOMPATIBLE -> false;
        };
    }

    static BuildPart units(PartOffer offer, int quantity) {
        BuildPart part = offer.part();
        return quantity == part.quantity() ? part : new BuildPart(part.slot(), part.name(), part.specifications(), quantity);
    }
}
