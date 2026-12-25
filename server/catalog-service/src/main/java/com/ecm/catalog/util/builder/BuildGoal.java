package com.ecm.catalog.util.builder;

import com.ecm.catalog.util.performance.PcNeed;

import java.util.List;
import java.util.function.Predicate;

/**
 * What one search looks for.
 *
 * @param needs    main needs to score by; one listed more than once counts more
 * @param cheapest true to look for the lowest price instead of the highest score
 * @param accepted a condition the build has to meet besides the budget
 */
record BuildGoal(long budget, List<PcNeed> needs, boolean cheapest, Predicate<BuildCandidate> accepted) {

    static BuildGoal bestFor(List<PcNeed> needs, long budget) {
        return new BuildGoal(budget, needs, false, candidate -> true);
    }

    static BuildGoal cheapest(List<PcNeed> needs) {
        return new BuildGoal(Long.MAX_VALUE, needs, true, candidate -> true);
    }

    BuildGoal where(Predicate<BuildCandidate> condition) {
        return new BuildGoal(budget, needs, cheapest, accepted.and(condition));
    }
}
