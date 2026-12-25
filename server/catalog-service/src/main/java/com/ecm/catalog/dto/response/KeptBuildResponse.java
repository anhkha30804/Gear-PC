package com.ecm.catalog.dto.response;

import com.ecm.catalog.entity.PcBuildEntity;
import com.ecm.catalog.entity.PcBuildVersion;

import java.time.Instant;

/** A build the customer chose to keep, with the version they kept. Its price is the one of that version, not of today. */
public record KeptBuildResponse(String name, Instant savedAt, BuildVersionSummaryResponse version) {

    public static KeptBuildResponse of(PcBuildEntity build, PcBuildVersion version) {
        return new KeptBuildResponse(build.getName(), build.getSavedAt(), BuildVersionSummaryResponse.of(version));
    }
}
