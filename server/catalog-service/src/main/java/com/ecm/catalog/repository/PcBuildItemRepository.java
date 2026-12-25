package com.ecm.catalog.repository;

import com.ecm.catalog.entity.PcBuildItem;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.Collection;
import java.util.List;
import java.util.UUID;

@Repository
public interface PcBuildItemRepository extends JpaRepository<PcBuildItem, UUID> {

    List<PcBuildItem> findByVersionIdIn(Collection<UUID> versionIds);
}
