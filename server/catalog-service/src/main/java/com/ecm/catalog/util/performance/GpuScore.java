package com.ecm.catalog.util.performance;

/** Which score of a GPU matters for a need. */
public enum GpuScore {
    /** The need runs on integrated graphics and gives the card no weight. */
    NONE,
    GAME,
    /** Rendering, video editing and AI. */
    COMPUTE
}
