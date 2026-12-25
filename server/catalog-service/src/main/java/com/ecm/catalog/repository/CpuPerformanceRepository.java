package com.ecm.catalog.repository;

import com.ecm.catalog.entity.CpuPerformance;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.UUID;

public interface CpuPerformanceRepository extends JpaRepository<CpuPerformance, UUID> {
}
