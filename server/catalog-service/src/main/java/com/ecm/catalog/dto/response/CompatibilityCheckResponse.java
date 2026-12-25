package com.ecm.catalog.dto.response;

import com.ecm.catalog.util.compatibility.BuildCheck;
import com.ecm.catalog.util.compatibility.BuildPart;
import com.ecm.catalog.util.compatibility.BuildVerdict;
import com.ecm.catalog.util.compatibility.CheckStatus;
import com.ecm.catalog.util.compatibility.CompatibilityRule;
import com.ecm.catalog.util.compatibility.Finding;
import com.ecm.catalog.util.compatibility.PartSlot;
import com.ecm.catalog.util.compatibility.PcBuild;
import com.ecm.catalog.util.compatibility.PowerBudget;
import com.ecm.catalog.util.compatibility.SpecKeys;
import com.fasterxml.jackson.annotation.JsonProperty;

import java.util.List;

/**
 * Result of checking a build. Field names are snake_case because the storefront's PC builder already reads this shape.
 *
 * @param overall the worst result, for a page that shows one status
 * @param verdict only VERIFIED means "confirmed compatible"
 */
public record CompatibilityCheckResponse(
        CheckStatus overall,
        BuildVerdict verdict,
        @JsonProperty("rules_version") String rulesVersion,
        @JsonProperty("missing_parts") List<PartSlot> missingParts,
        List<RuleResult> results,
        Power power
) {

    /** {@code minor} marks missing data that is only a note and does not hold back the verdict. */
    public record RuleResult(
            CompatibilityRule rule,
            CheckStatus status,
            @JsonProperty("slot_a") PartSlot slotA,
            @JsonProperty("slot_b") PartSlot slotB,
            String message,
            String suggestion,
            @JsonProperty("missing_attributes") List<String> missingAttributes,
            boolean minor,
            String source
    ) {
    }

    public record Power(
            @JsonProperty("estimated_tdp_watts") int estimatedTdpWatts,
            @JsonProperty("recommended_psu_watts") int recommendedPsuWatts,
            @JsonProperty("selected_psu_watts") Integer selectedPsuWatts,
            @JsonProperty("is_sufficient") Boolean isSufficient
    ) {
    }

    public static CompatibilityCheckResponse of(PcBuild build, BuildCheck check) {
        return new CompatibilityCheckResponse(check.overall(), check.verdict(), BuildCheck.RULES_VERSION, check.missingParts(),
                check.results().stream().map(CompatibilityCheckResponse::ruleResult).toList(), power(build, check.power()));
    }

    private static RuleResult ruleResult(BuildCheck.Result result) {
        List<PartSlot> slots = result.rule().slots();
        Finding finding = result.finding();
        return new RuleResult(result.rule(), finding.status(), slots.get(0), slots.get(1), finding.message(), finding.suggestion(),
                finding.missingSpecs(), finding.minor(), finding.source());
    }

    private static Power power(PcBuild build, PowerBudget budget) {
        if (budget == null) {
            return null;
        }
        BuildPart psu = build.one(PartSlot.PSU);
        Double wattage = psu == null ? null : psu.number(SpecKeys.WATTAGE);
        return new Power(budget.loadWatts(), budget.recommendedWatts(), wattage == null ? null : wattage.intValue(),
                wattage == null ? null : wattage >= budget.loadWatts());
    }
}
