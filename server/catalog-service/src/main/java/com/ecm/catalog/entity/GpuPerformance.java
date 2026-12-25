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

/** Scores of one GPU chip with one memory size, 0-100. Their sources are in migration V16. */
@Entity
@Table(name = "gpu_performance")
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class GpuPerformance {

    @Id
    @Generated(event = EventType.INSERT)
    @Column(name = "id", insertable = false, updatable = false, nullable = false)
    private UUID id;

    @Column(name = "chip", nullable = false, length = 50)
    private String chip;

    @Column(name = "vram_gb", nullable = false)
    private int vramGb;

    @Column(name = "game_score", nullable = false, precision = 4, scale = 1)
    private BigDecimal gameScore;

    @Enumerated(EnumType.STRING)
    @Column(name = "game_confidence", nullable = false, length = 10)
    private ScoreConfidence gameConfidence;

    /** Rendering and AI. Null when no measurement exists. */
    @Column(name = "compute_score", precision = 4, scale = 1)
    private BigDecimal computeScore;

    @Column(name = "blender_runs")
    private Integer blenderRuns;

    @Column(name = "has_video_encoder", nullable = false)
    private boolean videoEncoder;


    @CreationTimestamp
    @Column(name = "created_at", nullable = false, updatable = false)
    private Instant createdAt;
}
