package com.ecm.catalog.dto.request;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

import java.util.UUID;

/** @param name what the customer calls the build; optional */
public record SaveBuildRequest(@NotNull UUID versionId, @Size(max = 100) String name) {
}
