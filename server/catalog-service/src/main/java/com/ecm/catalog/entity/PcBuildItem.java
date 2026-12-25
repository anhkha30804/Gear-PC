package com.ecm.catalog.entity;

import com.ecm.catalog.util.builder.PartOffer;
import com.ecm.catalog.util.compatibility.PartSlot;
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
import org.hibernate.annotations.Generated;
import org.hibernate.annotations.Immutable;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.generator.EventType;
import org.hibernate.type.SqlTypes;

import java.util.Map;
import java.util.UUID;

/** One part of a version, with the name, specs and price it had then. */
@Entity
@Immutable
@Table(name = "pc_build_items")
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
@AllArgsConstructor
@Builder
public class PcBuildItem {

    @Id
    @Generated(event = EventType.INSERT)
    @Column(name = "id", insertable = false, updatable = false, nullable = false)
    private UUID id;

    @Column(name = "version_id", nullable = false)
    private UUID versionId;

    @Enumerated(EnumType.STRING)
    @Column(name = "slot", nullable = false, length = 20)
    private PartSlot slot;

    /** Null, like the product, for a part the customer owns that the shop does not sell. */
    @Column(name = "variant_id")
    private UUID variantId;

    @Column(name = "product_id")
    private UUID productId;

    @Column(name = "name", nullable = false, length = 500)
    private String name;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "specifications", nullable = false)
    private Map<String, Object> specifications;

    @Column(name = "quantity", nullable = false)
    private int quantity;

    @Column(name = "unit_price", nullable = false)
    private long unitPrice;

    @Enumerated(EnumType.STRING)
    @Column(name = "part_use", nullable = false, length = 10)
    private PartOffer.Use use;

    /** True when the customer does not buy this part from the shop. */
    public boolean owned() {
        return use == PartOffer.Use.OWNED;
    }
}
