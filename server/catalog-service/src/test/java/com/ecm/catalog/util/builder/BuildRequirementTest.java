package com.ecm.catalog.util.builder;

import org.junit.jupiter.api.Test;

import java.util.List;

import static com.ecm.catalog.util.performance.PcNeed.AI;
import static com.ecm.catalog.util.performance.PcNeed.CODING;
import static com.ecm.catalog.util.performance.PcNeed.GAMING_AAA;
import static com.ecm.catalog.util.performance.PcNeed.OFFICE;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class BuildRequirementTest {

    @Test
    void everyNeedRaisesTheMinimumsButOnlyMainNeedsScore() {
        BuildRequirement requirement = BuildRequirement.of(List.of(GAMING_AAA), List.of(AI), Resolution.FHD, false);

        assertEquals(12, requirement.vramGb());
        assertTrue(requirement.nvidiaOnly());
        assertEquals(8, requirement.cores());
        assertEquals(32, requirement.ramGb());
        assertEquals(1000, requirement.ssdGb());
        assertEquals(List.of(GAMING_AAA), requirement.mainNeeds());
    }

    @Test
    void theScreenMattersOnlyForDemandingGames() {
        BuildRequirement games = BuildRequirement.of(List.of(GAMING_AAA), List.of(), Resolution.UHD, false);
        BuildRequirement code = BuildRequirement.of(List.of(CODING), List.of(), Resolution.UHD, false);

        assertEquals(16, games.vramGb());
        assertEquals(65, games.minGameScore());
        assertFalse(code.needsCard());
        assertEquals(0, code.minGameScore());
    }

    @Test
    void largeModelsAskForMoreVideoMemoryThanLightAiWork() {
        assertEquals(12, BuildRequirement.of(List.of(AI), List.of(), Resolution.FHD, false).vramGb());
        assertEquals(16, BuildRequirement.of(List.of(AI), List.of(), Resolution.FHD, true).vramGb());
        assertEquals(0, BuildRequirement.of(List.of(OFFICE), List.of(), Resolution.FHD, true).vramGb());
    }

    @Test
    void aNeedNamedTwiceCountsAsMain() {
        BuildRequirement requirement = BuildRequirement.of(List.of(CODING, CODING), List.of(CODING, OFFICE), Resolution.FHD, false);

        assertEquals(List.of(CODING), requirement.mainNeeds());
        assertEquals(List.of(OFFICE), requirement.secondaryNeeds());
    }

    @Test
    void theCustomerMayAskForMoreMemoryAndStorageThanTheNeeds() {
        BuildRequirement games = BuildRequirement.of(List.of(GAMING_AAA), List.of(), Resolution.FHD, false);

        assertEquals(32, games.withAtLeast(32, null).ramGb());
        assertEquals(2_000, games.withAtLeast(null, 2_000).ssdGb());
        assertEquals(games, games.withAtLeast(8, 256));
        assertEquals(games, games.withAtLeast(null, null));
    }
}
