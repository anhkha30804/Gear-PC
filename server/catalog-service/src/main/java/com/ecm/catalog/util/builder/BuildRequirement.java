package com.ecm.catalog.util.builder;

import com.ecm.catalog.util.performance.PcNeed;

import java.util.Collection;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;
import java.util.function.ToIntFunction;

/**
 * The needs of one customer put together. Every need raises the minimums, so the PC runs all of them; only the main needs
 * decide where the rest of the money goes, so something done now and then does not outweigh the main use.
 */
public record BuildRequirement(
        List<PcNeed> mainNeeds,
        List<PcNeed> secondaryNeeds,
        Resolution resolution,
        int vramGb,
        boolean nvidiaOnly,
        boolean videoEncoder,
        int minGameScore,
        int cores,
        int ramGb,
        int ssdGb
) {

    // Large language models and long training runs do not fit in the memory that light AI work gets by with
    private static final int HEAVY_AI_VRAM_GB = 16;

    public static BuildRequirement of(Collection<PcNeed> main, Collection<PcNeed> secondary, Resolution resolution, boolean heavyAi) {
        Set<PcNeed> mainNeeds = new LinkedHashSet<>(main);
        Set<PcNeed> secondaryNeeds = new LinkedHashSet<>(secondary);
        secondaryNeeds.removeAll(mainNeeds);
        Set<PcNeed> all = new LinkedHashSet<>(mainNeeds);
        all.addAll(secondaryNeeds);

        boolean demandingGames = all.contains(PcNeed.GAMING_AAA);
        int vramGb = most(all, need -> need.card().vramGb());
        if (demandingGames) {
            vramGb = Math.max(vramGb, resolution.minVramGb());
        }
        if (heavyAi && all.contains(PcNeed.AI)) {
            vramGb = Math.max(vramGb, HEAVY_AI_VRAM_GB);
        }
        return new BuildRequirement(List.copyOf(mainNeeds), List.copyOf(secondaryNeeds), resolution, vramGb,
                all.stream().anyMatch(need -> need.card().nvidiaOnly()), all.stream().anyMatch(need -> need.card().videoEncoder()),
                demandingGames ? resolution.minGameScore() : 0,
                most(all, PcNeed::cores), most(all, PcNeed::ramGb), most(all, PcNeed::ssdGb));
    }

    /** With the RAM and the drive the customer asked for, where that is more than the needs ask for. */
    public BuildRequirement withAtLeast(Integer minRamGb, Integer minSsdGb) {
        return new BuildRequirement(mainNeeds, secondaryNeeds, resolution, vramGb, nvidiaOnly, videoEncoder, minGameScore, cores,
                minRamGb == null ? ramGb : Math.max(ramGb, minRamGb), minSsdGb == null ? ssdGb : Math.max(ssdGb, minSsdGb));
    }

    /** False when integrated graphics will do. */
    public boolean needsCard() {
        return vramGb > 0;
    }

    /** True when games decide the build, so a card held back by its CPU is money wasted. */
    public boolean mainlyGames() {
        return mainNeeds.contains(PcNeed.GAMING_AAA) || mainNeeds.contains(PcNeed.GAMING_ESPORTS);
    }

    /** Points the CPU may lack because the screen puts the load on the card. */
    public int cpuRelief() {
        return mainNeeds.contains(PcNeed.GAMING_AAA) ? resolution.cpuRelief() : 0;
    }

    private static int most(Collection<PcNeed> needs, ToIntFunction<PcNeed> minimum) {
        return needs.stream().mapToInt(minimum).max().orElse(0);
    }
}
