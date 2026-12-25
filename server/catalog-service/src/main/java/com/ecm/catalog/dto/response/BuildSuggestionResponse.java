package com.ecm.catalog.dto.response;

import com.ecm.catalog.util.builder.BuildCandidate;
import com.ecm.catalog.util.builder.BuildProposal;
import com.ecm.catalog.util.builder.BuildRequirement;
import com.ecm.catalog.util.builder.PartOffer;
import com.ecm.catalog.util.builder.Resolution;
import com.ecm.catalog.util.compatibility.BuildCheck;
import com.ecm.catalog.util.compatibility.PartSlot;
import com.ecm.catalog.util.compatibility.PcBuild;
import com.ecm.catalog.util.performance.PcNeed;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.List;
import java.util.UUID;

/**
 * Builds for one request, the recommended one first.
 *
 * @param requirement   what the needs ask for once put together
 * @param unmetNeeds    secondary needs the builds do not serve because the budget is too small; empty otherwise
 * @param belowMinimum  parts the customer decided on that fall short of the needs, or whose specs do not tell
 * @param minimumBudget the least that serves every need, only when the budget does not; null when no amount would,
 *                      for example because the chosen parts do not fit together
 */
public record BuildSuggestionResponse(
        Requirement requirement,
        List<Build> builds,
        List<PcNeed> unmetNeeds,
        List<PartSlot> belowMinimum,
        Long minimumBudget
) {

    /** {@code vramGb} 0 means that integrated graphics will do. */
    public record Requirement(List<PcNeed> mainNeeds, List<PcNeed> secondaryNeeds, Resolution resolution, int vramGb,
                              boolean nvidiaOnly, boolean videoEncoder, int cores, int ramGb, int ssdGb) {
    }

    /**
     * @param totalPrice VND, without the parts the customer owns
     * @param score      0-100, to compare builds of this answer only
     */
    public record Build(BuildProposal.Kind kind, long totalPrice, BigDecimal score, List<Part> parts, CompatibilityCheckResponse check) {
    }

    /** {@code variantId} and {@code productId} are null for a part the customer owns that the shop does not sell. */
    public record Part(PartSlot slot, UUID variantId, UUID productId, String name, int quantity, long unitPrice, PartOffer.Use use) {
    }

    public static BuildSuggestionResponse of(BuildRequirement requirement, List<BuildProposal> proposals, List<PcNeed> unmetNeeds,
                                             List<PartSlot> belowMinimum, Long minimumBudget) {
        return new BuildSuggestionResponse(
                new Requirement(requirement.mainNeeds(), requirement.secondaryNeeds(), requirement.resolution(), requirement.vramGb(),
                        requirement.nvidiaOnly(), requirement.videoEncoder(), requirement.cores(), requirement.ramGb(), requirement.ssdGb()),
                proposals.stream().map(proposal -> build(proposal, requirement)).toList(), unmetNeeds, belowMinimum, minimumBudget);
    }

    private static Build build(BuildProposal proposal, BuildRequirement requirement) {
        BuildCandidate candidate = proposal.build();
        PcBuild build = candidate.build();
        return new Build(proposal.kind(), candidate.price(),
                BigDecimal.valueOf(candidate.score(requirement.mainNeeds())).setScale(1, RoundingMode.HALF_UP),
                candidate.lines().stream().map(BuildSuggestionResponse::part).toList(), CompatibilityCheckResponse.of(build, BuildCheck.of(build)));
    }

    private static Part part(BuildCandidate.Line line) {
        PartOffer offer = line.offer();
        return new Part(offer.part().slot(), offer.variantId(), offer.productId(), offer.part().name(), line.quantity(), offer.price(), offer.use());
    }
}
