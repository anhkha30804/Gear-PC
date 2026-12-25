package com.ecm.catalog.util.performance;

/**
 * What a customer uses the PC for: the least it takes, and where the money goes once that is met. The numbers were approved
 * by the shop owner on 2026-12-25 and have no outside source; adjust them after reading real builds.
 */
public enum PcNeed {
    OFFICE("Văn phòng, học tập", CardMinimum.INTEGRATED, 4, 8, 256,
            new Weights(0, 60, 25, 15), GpuScore.NONE, CpuScore.FAST_CORE),
    CODING("Lập trình", CardMinimum.INTEGRATED, 6, 16, 512,
            new Weights(0, 60, 30, 10), GpuScore.NONE, CpuScore.MULTI_CORE),
    DATA_VM("Docker, máy ảo, xử lý dữ liệu", CardMinimum.INTEGRATED, 8, 32, 1000,
            new Weights(5, 50, 35, 10), GpuScore.COMPUTE, CpuScore.MULTI_CORE),
    GAMING_ESPORTS("Game nhẹ (Valorant, CS2, LoL)", CardMinimum.vram(4), 6, 16, 512,
            new Weights(50, 40, 7, 3), GpuScore.GAME, CpuScore.GAME),
    GAMING_AAA("Game nặng", CardMinimum.vram(8), 6, 16, 1000,
            new Weights(65, 25, 7, 3), GpuScore.GAME, CpuScore.GAME),
    DESIGN_2D("Thiết kế 2D (Photoshop, Illustrator)", CardMinimum.vram(4), 6, 16, 512,
            new Weights(20, 45, 25, 10), GpuScore.GAME, CpuScore.FAST_CORE),
    VIDEO_EDITING("Dựng video (Premiere, DaVinci Resolve)", CardMinimum.vram(8), 8, 32, 1000,
            new Weights(35, 35, 20, 10), GpuScore.COMPUTE, CpuScore.MULTI_CORE),
    RENDER_3D("Dựng hình 3D (Blender, Cinema 4D)", CardMinimum.vram(8), 8, 32, 1000,
            new Weights(55, 25, 15, 5), GpuScore.COMPUTE, CpuScore.MULTI_CORE),
    CAD("CAD (AutoCAD, SolidWorks, Revit)", CardMinimum.vram(4), 6, 16, 512,
            new Weights(25, 50, 20, 5), GpuScore.GAME, CpuScore.FAST_CORE),
    STREAMING("Livestream", CardMinimum.withVideoEncoder(4), 6, 16, 512,
            new Weights(40, 40, 15, 5), GpuScore.GAME, CpuScore.MULTI_CORE),
    AI("AI (train model, chạy LLM, Stable Diffusion)", CardMinimum.nvidia(12), 8, 32, 1000,
            new Weights(65, 15, 15, 5), GpuScore.COMPUTE, CpuScore.MULTI_CORE);

    /** The least a graphics card needs. {@code vramGb} 0 means that integrated graphics will do. */
    public record CardMinimum(int vramGb, boolean nvidiaOnly, boolean videoEncoder) {

        private static final CardMinimum INTEGRATED = new CardMinimum(0, false, false);

        private static CardMinimum vram(int gigabytes) {
            return new CardMinimum(gigabytes, false, false);
        }

        private static CardMinimum withVideoEncoder(int vramGb) {
            return new CardMinimum(vramGb, false, true);
        }

        // Most AI software is written for CUDA first
        private static CardMinimum nvidia(int vramGb) {
            return new CardMinimum(vramGb, true, false);
        }
    }

    /** Share of each part in the score of a build, in percent. */
    public record Weights(int gpu, int cpu, int ram, int ssd) {

        private static final int TOTAL = 100;

        public Weights {
            if (gpu + cpu + ram + ssd != TOTAL) {
                throw new IllegalArgumentException("Weights must add up to " + TOTAL);
            }
        }
    }

    private final String label;
    private final CardMinimum card;
    private final int cores;
    private final int ramGb;
    private final int ssdGb;
    private final Weights weights;
    private final GpuScore gpuScore;
    private final CpuScore cpuScore;

    PcNeed(String label, CardMinimum card, int cores, int ramGb, int ssdGb, Weights weights, GpuScore gpuScore, CpuScore cpuScore) {
        this.label = label;
        this.card = card;
        this.cores = cores;
        this.ramGb = ramGb;
        this.ssdGb = ssdGb;
        this.weights = weights;
        this.gpuScore = gpuScore;
        this.cpuScore = cpuScore;
    }

    public String label() {
        return label;
    }

    public CardMinimum card() {
        return card;
    }

    public int cores() {
        return cores;
    }

    public int ramGb() {
        return ramGb;
    }

    /** As sold: a 500GB drive counts as 512 and a 1000GB drive as 1TB. */
    public int ssdGb() {
        return ssdGb;
    }

    public Weights weights() {
        return weights;
    }

    public GpuScore gpuScore() {
        return gpuScore;
    }

    public CpuScore cpuScore() {
        return cpuScore;
    }
}
