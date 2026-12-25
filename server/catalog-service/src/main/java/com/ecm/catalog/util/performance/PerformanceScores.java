package com.ecm.catalog.util.performance;

import com.ecm.catalog.entity.CpuPerformance;
import com.ecm.catalog.entity.GpuPerformance;
import com.ecm.catalog.util.compatibility.BuildPart;
import com.ecm.catalog.util.compatibility.SpecKeys;

import java.util.Collection;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.function.Function;
import java.util.stream.Collectors;

/** Finds the scores of a product. A product without scores is still sold, but a build must not pick it on its own. */
public final class PerformanceScores {

    private record GpuKey(String chip, int vramGb) {
    }

    private final Map<GpuKey, GpuPerformance> gpus;
    private final Map<String, CpuPerformance> cpus;

    public PerformanceScores(Collection<GpuPerformance> gpus, Collection<CpuPerformance> cpus) {
        this.gpus = gpus.stream().collect(Collectors.toMap(gpu -> new GpuKey(gpu.getChip(), gpu.getVramGb()), Function.identity()));
        this.cpus = cpus.stream().collect(Collectors.toMap(CpuPerformance::getModel, Function.identity()));
    }

    public Optional<GpuPerformance> gpu(BuildPart part) {
        String chip = part.text(SpecKeys.GPU_CHIP);
        Double vram = part.number(SpecKeys.VRAM);
        if (chip == null || vram == null) {
            return Optional.empty();
        }
        return Optional.ofNullable(gpus.get(new GpuKey(chip.toUpperCase(Locale.ROOT), vram.intValue())));
    }

    public Optional<CpuPerformance> cpu(BuildPart part) {
        return CpuModel.ofName(part.name()).map(cpus::get);
    }
}
