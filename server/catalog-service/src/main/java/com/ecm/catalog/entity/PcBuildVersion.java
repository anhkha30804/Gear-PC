package com.ecm.catalog.entity;

import com.ecm.catalog.dto.request.BuildSuggestionRequest;
import com.ecm.catalog.dto.response.CompatibilityCheckResponse;
import com.ecm.catalog.util.builder.BuildProposal;
import com.ecm.catalog.util.compatibility.BuildVerdict;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.AccessLevel;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;
import org.hibernate.annotations.CreationTimestamp;
import org.hibernate.annotations.Generated;
import org.hibernate.annotations.Immutable;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.generator.EventType;
import org.hibernate.type.SqlTypes;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;

/** A build as it was at one moment. Never updated: any change makes a new version. */
@Entity
@Immutable
@Table(name = "pc_build_versions")
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
@AllArgsConstructor
@Builder
public class PcBuildVersion {

    @Id
    @Generated(event = EventType.INSERT)
    @Column(name = "id", insertable = false, updatable = false, nullable = false)
    private UUID id;

    @Column(name = "build_id", nullable = false)
    private UUID buildId;

    @Column(name = "version_no", nullable = false)
    private int versionNo;

    @Column(name = "idempotency_key", nullable = false)
    private UUID idempotencyKey;

    /** The version this one was made from; null for the first proposals of a build. */
    @Column(name = "parent_version_id")
    private UUID parentVersionId;

    @Enumerated(EnumType.STRING)
    @Column(name = "origin", nullable = false, length = 10)
    private BuildOrigin origin;

    /** Only for a proposal. */
    @Enumerated(EnumType.STRING)
    @Column(name = "kind", length = 20)
    private BuildProposal.Kind kind;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "wishes", nullable = false)
    private BuildSuggestionRequest wishes;

    /** Only for a proposal. */
    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "notes")
    private SuggestionNotes notes;

    @Column(name = "total_price", nullable = false)
    private long totalPrice;

    /** Only for a proposal: it compares the builds of one answer and means nothing outside it. */
    @Column(name = "score", precision = 4, scale = 1)
    private BigDecimal score;

    @Enumerated(EnumType.STRING)
    @Column(name = "verdict", nullable = false, length = 20)
    private BuildVerdict verdict;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "compatibility", nullable = false)
    private CompatibilityCheckResponse compatibility;

    @CreationTimestamp
    @Column(name = "created_at", nullable = false, updatable = false)
    private Instant createdAt;
}
