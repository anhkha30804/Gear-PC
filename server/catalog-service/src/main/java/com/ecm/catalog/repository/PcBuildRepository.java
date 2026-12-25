package com.ecm.catalog.repository;

import com.ecm.catalog.entity.PcBuildEntity;
import jakarta.persistence.LockModeType;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

import java.time.Instant;
import java.util.Optional;
import java.util.UUID;

@Repository
public interface PcBuildRepository extends JpaRepository<PcBuildEntity, UUID> {

    Optional<PcBuildEntity> findByCustomerIdAndCreationKey(UUID customerId, UUID creationKey);

    /** Returns 0 when the key was used before; a concurrent request with the same key waits here for the first one to finish. */
    @Modifying
    @Query(value = """
            INSERT INTO pc_builds (customer_id, creation_key) VALUES (:customerId, :creationKey)
            ON CONFLICT (customer_id, creation_key) DO NOTHING
            """, nativeQuery = true)
    int insertIfAbsent(@Param("customerId") UUID customerId, @Param("creationKey") UUID creationKey);

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("SELECT b FROM PcBuildEntity b WHERE b.id = :id")
    Optional<PcBuildEntity> findByIdForUpdate(@Param("id") UUID id);

    long countByCustomerIdAndSavedAtIsNotNull(UUID customerId);

    Page<PcBuildEntity> findByCustomerIdAndSavedAtIsNotNullOrderBySavedAtDesc(UUID customerId, Pageable pageable);

    /** The versions and items go with their build, by the foreign keys. */
    @Modifying
    @Query("DELETE FROM PcBuildEntity b WHERE b.savedAt IS NULL AND b.updatedAt < :cutoff")
    int deleteUnsavedUpdatedBefore(@Param("cutoff") Instant cutoff);
}
