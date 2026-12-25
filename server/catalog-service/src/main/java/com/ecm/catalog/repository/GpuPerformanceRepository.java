package com.ecm.catalog.repository;

import com.ecm.catalog.entity.GpuPerformance;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.UUID;

public interface GpuPerformanceRepository extends JpaRepository<GpuPerformance, UUID> {
}
