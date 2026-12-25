package com.ecm.catalog.entity;

import com.ecm.catalog.util.compatibility.PartSlot;
import com.ecm.catalog.util.performance.PcNeed;

import java.util.List;

/**
 * What a proposal could not serve, kept with it so a retry and a later look tell the same.
 *
 * @param unmetNeeds    secondary needs left out because the budget is too small
 * @param belowMinimum  parts the customer decided on that fall short of the needs
 * @param minimumBudget the least that serves every need, only when the budget does not
 */
public record SuggestionNotes(List<PcNeed> unmetNeeds, List<PartSlot> belowMinimum, Long minimumBudget) {
}
