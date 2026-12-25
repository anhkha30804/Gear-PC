package com.ecm.catalog.util.compatibility;

import java.util.Optional;

/** The place a product takes in a PC build, named after the hardware type of its category. */
public enum PartSlot {
    CPU(false),
    MAINBOARD(false),
    RAM(true),
    GPU(false),
    SSD(true),
    HDD(true),
    PSU(false),
    CASE(false),
    COOLER(false);

    private final boolean repeatable;

    PartSlot(boolean repeatable) {
        this.repeatable = repeatable;
    }

    /** True when a build may hold more than one of these. */
    public boolean repeatable() {
        return repeatable;
    }

    /** Empty for products that are not part of a PC build, such as a monitor or a prebuilt PC. */
    public static Optional<PartSlot> ofHardwareType(String code) {
        for (PartSlot slot : values()) {
            if (slot.name().equals(code)) {
                return Optional.of(slot);
            }
        }
        return Optional.empty();
    }
}
