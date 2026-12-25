package com.ecm.catalog.entity;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;
import org.hibernate.annotations.CreationTimestamp;
import org.hibernate.annotations.Generated;
import org.hibernate.generator.EventType;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;

/** Scores of one CPU model, 0-100. Their sources are in migration V16. */
@Entity
@Table(name = "cpu_performance")
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class CpuPerformance {

    @Id
    @Generated(event = EventType.INSERT)
    @Column(name = "id", insertable = false, updatable = false, nullable = false)
    private UUID id;

    @Column(name = "model", nullable = false, unique = true, length = 50)
    private String model;

    @Column(name = "game_score", nullable = false, precision = 4, scale = 1)
    private BigDecimal gameScore;

    @Enumerated(EnumType.STRING)
    @Column(name = "game_confidence", nullable = false, length = 10)
    private ScoreConfidence gameConfidence;

    @Column(name = "fast_core_score", nullable = false, precision = 4, scale = 1)
    private BigDecimal fastCoreScore;

    /** Null when no measurement exists. */
    @Column(name = "multi_core_score", precision = 4, scale = 1)
    private BigDecimal multiCoreScore;

    @Column(name = "blender_runs")
    private Integer blenderRuns;

    @Column(name = "multi_core_estimated", nullable = false)
    private boolean multiCoreEstimated;


    @CreationTimestamp
    @Column(name = "created_at", nullable = false, updatable = false)
    private Instant createdAt;
}
