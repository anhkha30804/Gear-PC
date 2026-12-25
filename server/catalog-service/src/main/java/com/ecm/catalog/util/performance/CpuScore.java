package com.ecm.catalog.util.performance;

/** Which score of a CPU matters for a need. */
public enum CpuScore {
    GAME,
    /** Few fast cores: office, photo editing, CAD. */
    FAST_CORE,
    /** Many cores at once: compiling, virtual machines, rendering. */
    MULTI_CORE
}
