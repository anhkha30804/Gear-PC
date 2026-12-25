package com.ecm.catalog.util.compatibility;

import java.util.Comparator;
import java.util.List;
import java.util.stream.Stream;

/** Runs every rule on a build and draws the conclusion. */
public record BuildCheck(BuildVerdict verdict, List<PartSlot> missingParts, List<Result> results, PowerBudget power) {

    /** Change this whenever a rule or the chipset table changes, so a saved build tells which rules it passed. */
    public static final String RULES_VERSION = "2026-12-25";

    public record Result(CompatibilityRule rule, Finding finding) {
    }

    public static BuildCheck of(PcBuild build) {
        List<Result> results = Stream.of(CompatibilityRule.values())
                .flatMap(rule -> rule.check(build).map(finding -> new Result(rule, finding)).stream())
                .toList();
        List<PartSlot> missing = build.missingParts();
        return new BuildCheck(verdict(results, missing), missing, results, PowerBudget.of(build));
    }

    /**
     * The worst result, for clients that show one status. A minor UNKNOWN counts as a WARNING: it does not hold the
     * build back, but the customer still has to be told.
     */
    public CheckStatus overall() {
        return results.stream().map(Result::finding)
                .map(finding -> finding.minor() && finding.status() == CheckStatus.UNKNOWN ? CheckStatus.WARNING : finding.status())
                .max(Comparator.naturalOrder()).orElse(CheckStatus.OK);
    }

    private static BuildVerdict verdict(List<Result> results, List<PartSlot> missing) {
        if (results.stream().anyMatch(result -> result.finding().status() == CheckStatus.INCOMPATIBLE)) {
            return BuildVerdict.INCOMPATIBLE;
        }
        if (results.stream().anyMatch(result -> result.finding().status() == CheckStatus.UNKNOWN && !result.finding().minor())) {
            return BuildVerdict.NEEDS_CHECK;
        }
        return missing.isEmpty() ? BuildVerdict.VERIFIED : BuildVerdict.INCOMPLETE;
    }
}
