package com.ecm.catalog.repository;

import com.ecm.catalog.entity.PcBuildEntity;
import com.ecm.catalog.entity.PcBuildVersion;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

@Repository
public interface PcBuildVersionRepository extends JpaRepository<PcBuildVersion, UUID> {

    @Query("SELECT v FROM PcBuildVersion v JOIN PcBuildEntity b ON b.id = v.buildId WHERE v.id = :id AND b.customerId = :customerId")
    Optional<PcBuildVersion> findOwned(@Param("id") UUID id, @Param("customerId") UUID customerId);

    @Query("""
            SELECT v FROM PcBuildVersion v JOIN PcBuildEntity b ON b.id = v.buildId
            WHERE b.customerId = :customerId AND (:buildId IS NULL OR b.id = :buildId)
            ORDER BY v.createdAt DESC, v.versionNo DESC
            """)
    Page<PcBuildVersion> findAllOwned(@Param("customerId") UUID customerId, @Param("buildId") UUID buildId, Pageable pageable);

    List<PcBuildVersion> findByBuildIdAndIdempotencyKeyOrderByVersionNo(UUID buildId, UUID idempotencyKey);
}
