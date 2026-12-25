package com.ecm.catalog.helper;

import com.ecm.catalog.dto.request.BuildSuggestionRequest;
import com.ecm.catalog.entity.SuggestionNotes;
import com.ecm.catalog.repository.CpuPerformanceRepository;
import com.ecm.catalog.repository.GpuPerformanceRepository;
import com.ecm.catalog.util.builder.BuildOptimizer;
import com.ecm.catalog.util.builder.BuildProposal;
import com.ecm.catalog.util.builder.BuildProposals;
import com.ecm.catalog.util.builder.BuildRequirement;
import com.ecm.catalog.util.builder.PartOffer;
import com.ecm.catalog.util.performance.PcNeed;
import com.ecm.catalog.util.performance.PerformanceScores;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;

import java.util.List;

/** Finds the builds for a customer's wishes among the parts on sale now. */
@Component
@RequiredArgsConstructor
public class BuildPlanner {

    private final PartOfferLoader partOfferLoader;
    private final GpuPerformanceRepository gpuPerformanceRepository;
    private final CpuPerformanceRepository cpuPerformanceRepository;

    /** @param requirement what every need asks for, even when the proposals only serve the main ones */
    public record Plan(BuildRequirement requirement, List<BuildProposal> proposals, SuggestionNotes notes) {
    }

    public Plan plan(BuildSuggestionRequest request) {
        // 1. Load the parts and their scores
        List<PartOffer> offers = partOfferLoader.load(request);
        PerformanceScores scores = new PerformanceScores(gpuPerformanceRepository.findAll(), cpuPerformanceRepository.findAll());

        // 2. Look for builds that serve every need
        BuildRequirement requirement = requirement(request, request.secondaryNeeds());
        BuildOptimizer optimizer = new BuildOptimizer(offers, requirement, scores);
        List<BuildProposal> proposals = BuildProposals.of(optimizer, request.budget());
        if (!proposals.isEmpty()) {
            return new Plan(requirement, proposals, new SuggestionNotes(List.of(), optimizer.belowMinimum(), null));
        }

        // 3. Too little money: say how much it takes, and what the budget does for the main needs alone
        Long minimumBudget = optimizer.minimumBudget().orElse(null);
        if (!requirement.secondaryNeeds().isEmpty()) {
            BuildRequirement mainOnly = requirement(request, List.of());
            proposals = BuildProposals.of(new BuildOptimizer(offers, mainOnly, scores), request.budget());
        }
        List<PcNeed> unmetNeeds = proposals.isEmpty() ? List.of() : requirement.secondaryNeeds();
        return new Plan(requirement, proposals, new SuggestionNotes(unmetNeeds, optimizer.belowMinimum(), minimumBudget));
    }

    private static BuildRequirement requirement(BuildSuggestionRequest request, List<PcNeed> secondaryNeeds) {
        return BuildRequirement.of(request.mainNeeds(), secondaryNeeds, request.resolution(), request.heavyAi())
                .withAtLeast(request.minRamGb(), request.minSsdGb());
    }
}
