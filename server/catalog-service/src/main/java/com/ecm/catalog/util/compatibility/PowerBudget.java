package com.ecm.catalog.util.compatibility;

/**
 * Power a build draws and the supply it should have.
 *
 * @param loadWatts        CPU + graphics card + the rest of the PC; a supply below this is not enough
 * @param recommendedWatts the larger of the card maker's advice and the load with headroom for spikes
 */
public record PowerBudget(int loadWatts, int recommendedWatts) {

    private static final int REST_OF_PC_WATTS = 100;
    private static final double SPIKE_HEADROOM = 1.25;

    /** Null when the CPU is not chosen or the power of a chosen part is not known. */
    public static PowerBudget of(PcBuild build) {
        BuildPart cpu = build.one(PartSlot.CPU);
        BuildPart gpu = build.one(PartSlot.GPU);
        Double cpuWatts = cpu == null ? null : cpu.number(SpecKeys.TDP);
        Double gpuWatts = gpu == null ? Double.valueOf(0) : gpu.number(SpecKeys.TDP);
        if (cpuWatts == null || gpuWatts == null) {
            return null;
        }
        int load = (int) Math.ceil(cpuWatts + gpuWatts) + REST_OF_PC_WATTS;
        Double advised = gpu == null ? null : gpu.number(SpecKeys.RECOMMENDED_PSU);
        int withHeadroom = (int) Math.ceil(load * SPIKE_HEADROOM);
        return new PowerBudget(load, advised == null ? withHeadroom : Math.max(withHeadroom, advised.intValue()));
    }
}
