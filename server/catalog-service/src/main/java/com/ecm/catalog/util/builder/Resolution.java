package com.ecm.catalog.util.builder;

/** Screen a demanding game is played on. A higher one asks more of the card and less of the CPU. */
public enum Resolution {
    FHD(20, 8, 0),
    QHD(38, 12, 5),
    UHD(65, 16, 10);

    private final int minGameScore;
    private final int minVramGb;
    private final int cpuRelief;

    Resolution(int minGameScore, int minVramGb, int cpuRelief) {
        this.minGameScore = minGameScore;
        this.minVramGb = minVramGb;
        this.cpuRelief = cpuRelief;
    }

    public int minGameScore() {
        return minGameScore;
    }

    public int minVramGb() {
        return minVramGb;
    }

    /** Points the CPU may lack compared with 1080p. */
    public int cpuRelief() {
        return cpuRelief;
    }
}
