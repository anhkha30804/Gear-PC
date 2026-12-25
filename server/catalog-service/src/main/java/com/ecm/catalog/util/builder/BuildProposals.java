package com.ecm.catalog.util.builder;

import com.ecm.catalog.util.builder.BuildProposal.Kind;
import com.ecm.catalog.util.performance.PcNeed;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;
import java.util.Optional;
import java.util.Set;

/** Picks the recommended build and up to two others that trade something else. No real alternative means only one build. */
public final class BuildProposals {

    private static final double CHEAPER_PRICE = 0.9;
    private static final double CHEAPER_MIN_SCORE = 0.9;
    private static final double LEANING_MIN_GAIN = 1.05;
    // The least served need is listed this many more times, so the build leans towards it without forgetting the others
    private static final int LEANING_WEIGHT = 2;
    private static final double NEWER_PLATFORM_MIN_SCORE = 0.85;
    // Sockets that take DDR5 and still get new CPUs
    private static final Set<String> NEWER_SOCKETS = Set.of("AM5", "LGA1851");

    private BuildProposals() {
    }

    /** Recommended first; empty when the budget buys no PC that meets the minimums. */
    public static List<BuildProposal> of(BuildOptimizer optimizer, long budget) {
        List<PcNeed> needs = optimizer.requirement().mainNeeds();
        Optional<BuildCandidate> best = optimizer.find(BuildGoal.bestFor(needs, budget));
        if (best.isEmpty()) {
            return List.of();
        }
        BuildCandidate recommended = best.get();
        List<BuildProposal> proposals = new ArrayList<>(List.of(new BuildProposal(Kind.RECOMMENDED, recommended)));
        cheaper(optimizer, recommended).ifPresent(build -> addNew(proposals, Kind.CHEAPER, build));
        if (needs.size() > 1) {
            otherNeed(optimizer, recommended, budget).ifPresent(build -> addNew(proposals, Kind.OTHER_NEED, build));
        } else {
            newerPlatform(optimizer, recommended, budget).ifPresent(build -> addNew(proposals, Kind.NEWER_PLATFORM, build));
        }
        return List.copyOf(proposals);
    }

    private static Optional<BuildCandidate> cheaper(BuildOptimizer optimizer, BuildCandidate recommended) {
        List<PcNeed> needs = optimizer.requirement().mainNeeds();
        long budget = (long) (recommended.price() * CHEAPER_PRICE);
        return optimizer.find(BuildGoal.bestFor(needs, budget).where(recommended::differsFrom))
                .filter(build -> build.score(needs) >= recommended.score(needs) * CHEAPER_MIN_SCORE);
    }

    private static Optional<BuildCandidate> otherNeed(BuildOptimizer optimizer, BuildCandidate recommended, long budget) {
        List<PcNeed> needs = optimizer.requirement().mainNeeds();
        PcNeed leastServed = needs.stream().min(Comparator.comparingDouble(need -> served(optimizer, recommended, need, budget))).orElseThrow();
        List<PcNeed> leaning = new ArrayList<>(needs);
        leaning.addAll(Collections.nCopies(LEANING_WEIGHT, leastServed));
        List<PcNeed> alone = List.of(leastServed);
        return optimizer.find(BuildGoal.bestFor(leaning, budget).where(recommended::differsFrom))
                .filter(build -> build.score(alone) >= recommended.score(alone) * LEANING_MIN_GAIN);
    }

    /** Share of what the budget could do for this need alone. */
    private static double served(BuildOptimizer optimizer, BuildCandidate build, PcNeed need, long budget) {
        List<PcNeed> alone = List.of(need);
        return optimizer.find(BuildGoal.bestFor(alone, budget)).map(best -> build.score(alone) / best.score(alone)).orElse(1.0);
    }

    private static Optional<BuildCandidate> newerPlatform(BuildOptimizer optimizer, BuildCandidate recommended, long budget) {
        if (onNewerPlatform(recommended)) {
            return Optional.empty();
        }
        List<PcNeed> needs = optimizer.requirement().mainNeeds();
        return optimizer.find(BuildGoal.bestFor(needs, budget).where(BuildProposals::onNewerPlatform))
                .filter(build -> build.score(needs) >= recommended.score(needs) * NEWER_PLATFORM_MIN_SCORE);
    }

    private static boolean onNewerPlatform(BuildCandidate build) {
        String socket = build.socket();
        return socket != null && NEWER_SOCKETS.contains(socket);
    }

    private static void addNew(List<BuildProposal> proposals, Kind kind, BuildCandidate build) {
        if (proposals.stream().allMatch(proposal -> build.differsFrom(proposal.build()))) {
            proposals.add(new BuildProposal(kind, build));
        }
    }
}
