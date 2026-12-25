package com.ecm.catalog.service;

import com.ecm.catalog.dto.request.CreateBuildRequest;
import com.ecm.catalog.dto.request.EditBuildRequest;
import com.ecm.catalog.dto.request.RestoreBuildRequest;
import com.ecm.catalog.dto.response.BuildVersionResponse;
import com.ecm.catalog.dto.response.BuildVersionSummaryResponse;
import com.ecm.catalog.dto.response.SavedBuildsResponse;
import com.ecm.catalog.entity.BuildOrigin;
import com.ecm.catalog.entity.PcBuildEntity;
import com.ecm.catalog.entity.PcBuildVersion;
import com.ecm.catalog.exception.CatalogErrorCode;
import com.ecm.catalog.helper.BuildPartsEditor;
import com.ecm.catalog.helper.BuildPlanner;
import com.ecm.catalog.helper.BuildVersionAssembler;
import com.ecm.catalog.helper.BuildVersionWriter;
import com.ecm.catalog.repository.PcBuildRepository;
import com.ecm.catalog.repository.PcBuildVersionRepository;
import com.ecm.catalog.util.builder.BuildCandidate;
import com.ecm.catalog.util.compatibility.BuildCheck;
import com.ecm.catalog.util.compatibility.BuildVerdict;
import com.ecm.catalog.util.compatibility.CheckStatus;
import com.ecm.catalog.util.compatibility.PartSlot;
import com.ecm.catalog.util.compatibility.PcBuild;
import com.ecm.common.exception.BusinessException;
import com.ecm.common.exception.CommonErrorCode;
import com.ecm.common.exception.ResourceNotFoundException;
import com.ecm.common.response.PageResponse;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.PageRequest;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import java.util.stream.Collectors;

/** Keeps every build a customer is shown, as versions that never change. Only the owner sees them; to anyone else they do not exist. */
@Service
@RequiredArgsConstructor
public class PcBuildService {

    private static final String RESOURCE_VERSION = "Build version";
    private static final int MAX_PAGE_SIZE = 50;

    private final PcBuildRepository buildRepository;
    private final PcBuildVersionRepository versionRepository;
    private final BuildPlanner buildPlanner;
    private final BuildPartsEditor partsEditor;
    private final BuildVersionWriter versionWriter;
    private final BuildVersionAssembler versionAssembler;

    /** Starts a new build from the customer's wishes. */
    @Transactional
    public SavedBuildsResponse create(CreateBuildRequest request, UUID customerId) {
        // 1. A retry gets what the first call saved
        Optional<PcBuildEntity> earlier = buildRepository.findByCustomerIdAndCreationKey(customerId, request.idempotencyKey());
        if (earlier.isPresent()) {
            return savedBefore(earlier.get().getId(), request.idempotencyKey());
        }

        // 2. Look for builds; with none there is nothing to keep
        BuildPlanner.Plan plan = buildPlanner.plan(request.wishes());
        if (plan.proposals().isEmpty()) {
            return new SavedBuildsResponse(null, List.of(), plan.notes());
        }

        // 3. Create the build, unless the same request got there first in the meantime
        boolean created = buildRepository.insertIfAbsent(customerId, request.idempotencyKey()) > 0;
        PcBuildEntity build = buildRepository.findByCustomerIdAndCreationKey(customerId, request.idempotencyKey()).orElseThrow();
        if (!created) {
            return savedBefore(build.getId(), request.idempotencyKey());
        }

        // 4. Keep every proposal
        return saved(build.getId(), versionWriter.saveProposals(build, request.idempotencyKey(), null, request.wishes(), plan));
    }

    /** Looks for builds again with other wishes and adds them to the same build. */
    @Transactional
    public SavedBuildsResponse suggestAgain(UUID versionId, CreateBuildRequest request, UUID customerId) {
        // 1. A retry gets what the first call saved
        PcBuildVersion source = requireOwned(versionId, customerId);
        PcBuildEntity build = lock(source);
        List<PcBuildVersion> earlier = savedWith(build.getId(), request.idempotencyKey());
        if (!earlier.isEmpty()) {
            return saved(build.getId(), earlier);
        }

        // 2. Look for builds and keep every proposal
        BuildPlanner.Plan plan = buildPlanner.plan(request.wishes());
        if (plan.proposals().isEmpty()) {
            return new SavedBuildsResponse(build.getId(), List.of(), plan.notes());
        }
        return saved(build.getId(), versionWriter.saveProposals(build, request.idempotencyKey(), source.getId(), request.wishes(), plan));
    }

    /** Changes the parts the customer named and keeps the rest, even when that goes over the budget: the customer asked for it. */
    @Transactional
    public BuildVersionResponse edit(UUID versionId, EditBuildRequest request, UUID customerId) {
        return change(versionId, customerId, request.idempotencyKey(), BuildOrigin.EDITED, request.changes(), request.removedSlots());
    }

    /** Makes an older version the newest one again, at today's prices. */
    @Transactional
    public BuildVersionResponse restore(UUID versionId, RestoreBuildRequest request, UUID customerId) {
        return change(versionId, customerId, request.idempotencyKey(), BuildOrigin.RESTORED, Map.of(), Set.of());
    }

    @Transactional(readOnly = true)
    public BuildVersionResponse getVersion(UUID versionId, UUID customerId) {
        return versionAssembler.toResponses(List.of(requireOwned(versionId, customerId))).getFirst();
    }

    /** Newest first; {@code buildId} null lists the versions of every build of the customer. */
    @Transactional(readOnly = true)
    public PageResponse<BuildVersionSummaryResponse> getVersions(UUID buildId, int page, int size, UUID customerId) {
        if (page < 0 || size < 1 || size > MAX_PAGE_SIZE) {
            throw new BusinessException(CommonErrorCode.BAD_REQUEST);
        }
        return PageResponse.of(versionRepository.findAllOwned(customerId, buildId, PageRequest.of(page, size)).map(BuildVersionSummaryResponse::of));
    }

    private BuildVersionResponse change(UUID versionId, UUID customerId, UUID idempotencyKey, BuildOrigin origin,
                                        Map<PartSlot, EditBuildRequest.PartChange> changes, Set<PartSlot> removedSlots) {
        // 1. A retry gets what the first call saved
        PcBuildVersion source = requireOwned(versionId, customerId);
        PcBuildEntity build = lock(source);
        List<PcBuildVersion> earlier = savedWith(build.getId(), idempotencyKey);
        if (!earlier.isEmpty()) {
            return versionAssembler.toResponses(earlier).getFirst();
        }

        // 2. The parts, at today's prices and in stock
        List<BuildCandidate.Line> lines = partsEditor.edit(source.getId(), changes, removedSlots);

        // 3. Only a whole PC without a clash becomes a version
        PcBuild parts = new PcBuild(lines.stream().map(BuildCandidate.Line::part).toList());
        BuildCheck check = BuildCheck.of(parts);
        ensureUsable(check);

        // 4. Keep it
        PcBuildVersion version = versionWriter.saveChanged(build, idempotencyKey, source, origin, lines, parts, check);
        return versionAssembler.toResponses(List.of(version)).getFirst();
    }

    private static void ensureUsable(BuildCheck check) {
        if (check.verdict() == BuildVerdict.INCOMPATIBLE) {
            String clashes = check.results().stream().map(BuildCheck.Result::finding).filter(finding -> finding.status() == CheckStatus.INCOMPATIBLE)
                    .map(finding -> finding.message()).collect(Collectors.joining(" "));
            throw new BusinessException(CatalogErrorCode.BUILD_INCOMPATIBLE, clashes);
        }
        if (!check.missingParts().isEmpty()) {
            throw new BusinessException(CatalogErrorCode.BUILD_INCOMPLETE, "The build would lack: " + check.missingParts());
        }
    }

    private PcBuildVersion requireOwned(UUID versionId, UUID customerId) {
        return versionRepository.findOwned(versionId, customerId).orElseThrow(() -> new ResourceNotFoundException(RESOURCE_VERSION, versionId));
    }

    /** One change at a time per build: it keeps the version numbers in order and lets a concurrent retry see the first call's result. */
    private PcBuildEntity lock(PcBuildVersion version) {
        return buildRepository.findByIdForUpdate(version.getBuildId())
                .orElseThrow(() -> new ResourceNotFoundException(RESOURCE_VERSION, version.getId()));
    }

    private List<PcBuildVersion> savedWith(UUID buildId, UUID idempotencyKey) {
        return versionRepository.findByBuildIdAndIdempotencyKeyOrderByVersionNo(buildId, idempotencyKey);
    }

    private SavedBuildsResponse savedBefore(UUID buildId, UUID idempotencyKey) {
        return saved(buildId, savedWith(buildId, idempotencyKey));
    }

    private SavedBuildsResponse saved(UUID buildId, List<PcBuildVersion> versions) {
        return new SavedBuildsResponse(buildId, versionAssembler.toResponses(versions), versions.getFirst().getNotes());
    }
}
