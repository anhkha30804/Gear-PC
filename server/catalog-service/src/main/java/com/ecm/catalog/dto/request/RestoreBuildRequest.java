package com.ecm.catalog.dto.request;

import jakarta.validation.constraints.NotNull;

import java.util.UUID;

/** @param idempotencyKey made by the caller, one per request: sending it again returns what the first call saved */
public record RestoreBuildRequest(@NotNull UUID idempotencyKey) {
}
