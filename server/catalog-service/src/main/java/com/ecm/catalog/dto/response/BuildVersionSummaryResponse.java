package com.ecm.catalog.dto.response;

import com.ecm.catalog.entity.BuildOrigin;
import com.ecm.catalog.entity.PcBuildVersion;
import com.ecm.catalog.util.builder.BuildProposal;
import com.ecm.catalog.util.compatibility.BuildVerdict;
import com.ecm.catalog.util.performance.PcNeed;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.List;
import java.util.UUID;

/** A version in a list. {@code kind} and {@code score} are only there for a proposal. */
public record BuildVersionSummaryResponse(UUID id, UUID buildId, int versionNo, UUID parentVersionId, BuildOrigin origin,
                                          BuildProposal.Kind kind, long budget, List<PcNeed> mainNeeds, long totalPrice, BigDecimal score,
                                          BuildVerdict verdict, Instant createdAt) {

    public static BuildVersionSummaryResponse of(PcBuildVersion version) {
        return new BuildVersionSummaryResponse(version.getId(), version.getBuildId(), version.getVersionNo(), version.getParentVersionId(),
                version.getOrigin(), version.getKind(), version.getWishes().budget(), version.getWishes().mainNeeds(), version.getTotalPrice(),
                version.getScore(), version.getVerdict(), version.getCreatedAt());
    }
}
