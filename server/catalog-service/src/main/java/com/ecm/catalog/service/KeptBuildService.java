package com.ecm.catalog.service;

import com.ecm.catalog.dto.request.SaveBuildRequest;
import com.ecm.catalog.dto.response.KeptBuildResponse;
import com.ecm.catalog.entity.PcBuildEntity;
import com.ecm.catalog.entity.PcBuildVersion;
import com.ecm.catalog.exception.CatalogErrorCode;
import com.ecm.catalog.repository.PcBuildRepository;
import com.ecm.catalog.repository.PcBuildVersionRepository;
import com.ecm.common.exception.BusinessException;
import com.ecm.common.exception.CommonErrorCode;
import com.ecm.common.exception.ResourceNotFoundException;
import com.ecm.common.response.PageResponse;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Instant;
import java.util.Map;
import java.util.UUID;
import java.util.function.Function;
import java.util.stream.Collectors;

/** The builds customers decide to keep. All others are deleted some time after their last change, see {@link UnsavedBuildExpiry}. */
@Service
@RequiredArgsConstructor
public class KeptBuildService {

    static final int MAX_KEPT_BUILDS = 20;
    private static final int MAX_PAGE_SIZE = 50;
    private static final String RESOURCE_BUILD = "PC build";

    private final PcBuildRepository buildRepository;
    private final PcBuildVersionRepository versionRepository;

    /** Keeping a build again replaces the version and the name, so sending the request twice does no harm. */
    @Transactional
    public KeptBuildResponse keep(UUID buildId, SaveBuildRequest request, UUID customerId) {
        // 1. The version must be one of this build of this customer
        PcBuildVersion version = versionRepository.findOwned(request.versionId(), customerId).filter(found -> found.getBuildId().equals(buildId))
                .orElseThrow(() -> new ResourceNotFoundException(RESOURCE_BUILD, buildId));
        PcBuildEntity build = requireOwned(buildId, customerId);

        // 2. A build already kept takes no extra place
        if (build.getSavedAt() == null && buildRepository.countByCustomerIdAndSavedAtIsNotNull(customerId) >= MAX_KEPT_BUILDS) {
            throw new BusinessException(CatalogErrorCode.TOO_MANY_SAVED_BUILDS);
        }

        // 3. Keep it
        String name = request.name() == null || request.name().isBlank() ? null : request.name().strip();
        build.keep(version.getId(), name, Instant.now());
        return KeptBuildResponse.of(build, version);
    }

    /** The build itself stays, and is deleted like any other build nobody kept. */
    @Transactional
    public void release(UUID buildId, UUID customerId) {
        requireOwned(buildId, customerId).release();
    }

    /** Last kept first. */
    @Transactional(readOnly = true)
    public PageResponse<KeptBuildResponse> list(int page, int size, UUID customerId) {
        if (page < 0 || size < 1 || size > MAX_PAGE_SIZE) {
            throw new BusinessException(CommonErrorCode.BAD_REQUEST);
        }
        Page<PcBuildEntity> builds = buildRepository.findByCustomerIdAndSavedAtIsNotNullOrderBySavedAtDesc(customerId, PageRequest.of(page, size));
        Map<UUID, PcBuildVersion> versions = versionRepository.findAllById(builds.map(PcBuildEntity::getSavedVersionId).getContent()).stream()
                .collect(Collectors.toMap(PcBuildVersion::getId, Function.identity()));
        return PageResponse.of(builds.map(build -> KeptBuildResponse.of(build, versions.get(build.getSavedVersionId()))));
    }

    private PcBuildEntity requireOwned(UUID buildId, UUID customerId) {
        return buildRepository.findByIdForUpdate(buildId).filter(build -> build.getCustomerId().equals(customerId))
                .orElseThrow(() -> new ResourceNotFoundException(RESOURCE_BUILD, buildId));
    }
}
