package com.ecm.catalog.util.compatibility;

import java.util.ArrayList;
import java.util.List;

/** The parts chosen so far; a build may still lack some. */
public record PcBuild(List<BuildPart> parts) {

    /** The part in a slot that holds one, or null when none is chosen. */
    public BuildPart one(PartSlot slot) {
        return parts.stream().filter(part -> part.slot() == slot).findFirst().orElse(null);
    }

    public List<BuildPart> all(PartSlot slot) {
        return parts.stream().filter(part -> part.slot() == slot).toList();
    }

    public boolean has(PartSlot slot) {
        return one(slot) != null;
    }

    /** Parts a PC cannot run without and that are not chosen yet. */
    public List<PartSlot> missingParts() {
        List<PartSlot> missing = new ArrayList<>();
        for (PartSlot slot : List.of(PartSlot.CPU, PartSlot.MAINBOARD, PartSlot.RAM, PartSlot.CASE, PartSlot.COOLER)) {
            if (!has(slot)) {
                missing.add(slot);
            }
        }
        if (!has(PartSlot.SSD) && !has(PartSlot.HDD)) {
            missing.add(PartSlot.SSD);
        }
        if (!has(PartSlot.PSU) && !caseIncludesPsu()) {
            missing.add(PartSlot.PSU);
        }
        if (needsGraphicsCard()) {
            missing.add(PartSlot.GPU);
        }
        return missing;
    }

    /** True when the chosen CPU has no graphics of its own and no card is chosen, so nothing would drive a screen. */
    public boolean needsGraphicsCard() {
        BuildPart cpu = one(PartSlot.CPU);
        return cpu != null && Boolean.FALSE.equals(cpu.flag(SpecKeys.INTEGRATED_GRAPHICS)) && !has(PartSlot.GPU);
    }

    public boolean caseIncludesPsu() {
        BuildPart pcCase = one(PartSlot.CASE);
        return pcCase != null && Boolean.TRUE.equals(pcCase.flag(SpecKeys.PSU_INCLUDED));
    }
}
