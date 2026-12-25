package com.ecm.catalog.dto.response;

import com.ecm.catalog.entity.SuggestionNotes;

import java.util.List;
import java.util.UUID;

/**
 * The versions one request for builds saved, the recommended one first.
 *
 * @param buildId  null when nothing was found for a new build, so nothing was saved
 * @param versions empty when no build serves the needs; {@code notes} then tells the least that would
 */
public record SavedBuildsResponse(UUID buildId, List<BuildVersionResponse> versions, SuggestionNotes notes) {
}
