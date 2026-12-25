package com.ecm.catalog.dto.request;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotNull;

import java.util.UUID;

/**
 * Asks for builds and keeps the ones proposed.
 *
 * @param idempotencyKey made by the caller, one per request: sending it again returns what the first call saved
 */
public record CreateBuildRequest(@NotNull UUID idempotencyKey, @NotNull @Valid BuildSuggestionRequest wishes) {
}
