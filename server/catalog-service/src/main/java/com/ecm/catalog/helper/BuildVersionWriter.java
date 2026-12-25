package com.ecm.catalog.helper;

import com.ecm.catalog.dto.request.BuildSuggestionRequest;
import com.ecm.catalog.dto.response.CompatibilityCheckResponse;
import com.ecm.catalog.entity.BuildOrigin;
import com.ecm.catalog.entity.PcBuildEntity;
import com.ecm.catalog.entity.PcBuildItem;
import com.ecm.catalog.entity.PcBuildVersion;
import com.ecm.catalog.repository.PcBuildItemRepository;
import com.ecm.catalog.repository.PcBuildVersionRepository;
import com.ecm.catalog.util.builder.BuildCandidate;
import com.ecm.catalog.util.builder.BuildProposal;
import com.ecm.catalog.util.builder.PartOffer;
import com.ecm.catalog.util.compatibility.BuildCheck;
import com.ecm.catalog.util.compatibility.PcBuild;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/** Adds versions to a build. The caller holds the lock on the build. */
@Component
@RequiredArgsConstructor
public class BuildVersionWriter {

    private final PcBuildVersionRepository versionRepository;
    private final PcBuildItemRepository itemRepository;

    /** Every proposal of a plan becomes a version, so whatever a customer was shown can be opened again. */
    public List<PcBuildVersion> saveProposals(PcBuildEntity build, UUID idempotencyKey, UUID parentVersionId, BuildSuggestionRequest wishes,
                                              BuildPlanner.Plan plan) {
        List<PcBuildVersion> versions = new ArrayList<>();
        for (BuildProposal proposal : plan.proposals()) {
            BigDecimal score = BigDecimal.valueOf(proposal.build().score(plan.requirement().mainNeeds())).setScale(1, RoundingMode.HALF_UP);
            PcBuild parts = proposal.build().build();
            versions.add(save(proposal.build().lines(), parts, BuildCheck.of(parts), PcBuildVersion.builder().buildId(build.getId())
                    .versionNo(build.nextVersionNo()).idempotencyKey(idempotencyKey).parentVersionId(parentVersionId)
                    .origin(BuildOrigin.SUGGESTED).kind(proposal.kind()).wishes(wishes).notes(plan.notes()).score(score)));
        }
        return versions;
    }

    /** A version made from another one by hand: same wishes, no score because nothing else was compared. */
    public PcBuildVersion saveChanged(PcBuildEntity build, UUID idempotencyKey, PcBuildVersion source, BuildOrigin origin,
                                      List<BuildCandidate.Line> lines, PcBuild parts, BuildCheck check) {
        return save(lines, parts, check, PcBuildVersion.builder().buildId(build.getId()).versionNo(build.nextVersionNo())
                .idempotencyKey(idempotencyKey).parentVersionId(source.getId()).origin(origin).wishes(source.getWishes()));
    }

    private PcBuildVersion save(List<BuildCandidate.Line> lines, PcBuild parts, BuildCheck check, PcBuildVersion.PcBuildVersionBuilder draft) {
        long totalPrice = lines.stream().mapToLong(line -> line.offer().price() * line.quantity()).sum();
        PcBuildVersion version = versionRepository.save(draft.totalPrice(totalPrice).verdict(check.verdict())
                .compatibility(CompatibilityCheckResponse.of(parts, check)).build());
        itemRepository.saveAll(lines.stream().map(line -> item(version.getId(), line)).toList());
        return version;
    }

    private static PcBuildItem item(UUID versionId, BuildCandidate.Line line) {
        PartOffer offer = line.offer();
        return PcBuildItem.builder().versionId(versionId).slot(offer.part().slot()).variantId(offer.variantId()).productId(offer.productId())
                .name(offer.part().name()).specifications(offer.part().specifications()).quantity(line.quantity()).unitPrice(offer.price())
                .use(offer.use()).build();
    }
}
