package com.ecm.catalog.util.performance;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.EnumSource;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

class PcNeedTest {

    @ParameterizedTest
    @EnumSource(PcNeed.class)
    void aCardWeighsOnlyWhereItHasAScore(PcNeed need) {
        assertEquals(need.gpuScore() == GpuScore.NONE, need.weights().gpu() == 0);
    }

    @Test
    void weightsMustAddUpToOneHundred() {
        assertThrows(IllegalArgumentException.class, () -> new PcNeed.Weights(65, 25, 7, 4));
    }

    @Test
    void someNeedsAskMoreOfACardThanMemory() {
        assertTrue(PcNeed.AI.card().nvidiaOnly());
        assertTrue(PcNeed.STREAMING.card().videoEncoder());
        assertEquals(0, PcNeed.OFFICE.card().vramGb());
    }
}
