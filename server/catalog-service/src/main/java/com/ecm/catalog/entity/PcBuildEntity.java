package com.ecm.catalog.entity;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.AccessLevel;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;
import org.hibernate.annotations.CreationTimestamp;
import org.hibernate.annotations.Generated;
import org.hibernate.annotations.UpdateTimestamp;
import org.hibernate.generator.EventType;

import java.time.Instant;
import java.util.UUID;

/** A chain of versions of one PC. Named apart from the {@code PcBuild} the compatibility rules work on. */
@Entity
@Table(name = "pc_builds")
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
@AllArgsConstructor
@Builder
public class PcBuildEntity {

    @Id
    @Generated(event = EventType.INSERT)
    @Column(name = "id", insertable = false, updatable = false, nullable = false)
    private UUID id;

    /** ref -> Identity Service (accounts.id), no cross-DB FK. */
    @Column(name = "customer_id", nullable = false, updatable = false)
    private UUID customerId;

    @Column(name = "creation_key", nullable = false, updatable = false)
    private UUID creationKey;

    @Column(name = "last_version_no", nullable = false)
    private int lastVersionNo;

    /** Null until the customer keeps the build; an unsaved build is deleted some time after its last change. */
    @Column(name = "saved_at")
    private Instant savedAt;

    /** The version the customer keeps. Later changes to the build do not move it. */
    @Column(name = "saved_version_id")
    private UUID savedVersionId;

    /** What the customer calls the build they keep. */
    @Column(name = "name", length = 100)
    private String name;

    @CreationTimestamp
    @Column(name = "created_at", nullable = false, updatable = false)
    private Instant createdAt;

    @UpdateTimestamp
    @Column(name = "updated_at", nullable = false)
    private Instant updatedAt;

    /** Call only while holding the lock on this row, or two requests get the same number. */
    public int nextVersionNo() {
        return ++lastVersionNo;
    }

    public void keep(UUID versionId, String name, Instant at) {
        this.savedVersionId = versionId;
        this.name = name;
        this.savedAt = at;
    }

    public void release() {
        this.savedVersionId = null;
        this.name = null;
        this.savedAt = null;
    }
}
