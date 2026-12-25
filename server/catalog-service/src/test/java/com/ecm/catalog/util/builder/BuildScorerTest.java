package com.ecm.catalog.util.builder;

import com.ecm.catalog.entity.CpuPerformance;
import com.ecm.catalog.entity.GpuPerformance;
import com.ecm.catalog.util.builder.PartOffer.Use;
import com.ecm.catalog.util.compatibility.PartSlot;
import com.ecm.catalog.util.performance.PcNeed;
import com.ecm.catalog.util.performance.PerformanceScores;
import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

class BuildScorerTest {

    private static final PerformanceScores SCORES = new PerformanceScores(
            List.of(card("GTX 1660 SUPER", 6, 14), card("RTX 3070", 8, 32)), List.of(cpu("i5-14600KF", 75, "45.7"), cpu("i9-14900KF", 81, "74.9")));

    /** 30 million VND for Valorant and programming once bought the first pair, which costs the same. */
    @Test
    void manyCoresForProgrammingDoNotOutweighTheCardForGames() {
        List<PcNeed> needs = List.of(PcNeed.GAMING_ESPORTS, PcNeed.CODING);

        assertTrue(score(needs, "i5-14600KF", "RTX 3070", 8) > score(needs, "i9-14900KF", "GTX 1660 SUPER", 6));
    }

    @Test
    void moreCoresStillCountForProgrammingButSlowly() {
        List<PcNeed> coding = List.of(PcNeed.CODING);
        double enough = scorer(coding).cpu(cpuOffer("i5-14600KF")).orElseThrow().value(coding);
        double plenty = scorer(coding).cpu(cpuOffer("i9-14900KF")).orElseThrow().value(coding);

        assertEquals(0.9 * PcNeed.CODING.weights().cpu(), enough, 0.01);
        assertTrue(plenty > enough && plenty < 1.1 * enough);
    }

    private static double score(List<PcNeed> needs, String cpu, String chip, int vramGb) {
        PartOffer card = TestParts.offer(PartSlot.GPU, chip, 1, Map.of("gpu_chip", chip, "vram_gb", vramGb), 1, Use.OPTIONAL);
        BuildScorer scorer = scorer(needs);
        return scorer.cpu(cpuOffer(cpu)).orElseThrow().value(needs) + scorer.gpu(card).orElseThrow().value(needs);
    }

    private static BuildScorer scorer(List<PcNeed> needs) {
        return new BuildScorer(BuildRequirement.of(needs, List.of(), Resolution.FHD, false), SCORES);
    }

    private static PartOffer cpuOffer(String model) {
        return TestParts.offer(PartSlot.CPU, "CPU Intel Core " + model, 1, Map.of(), 1, Use.OPTIONAL);
    }

    private static CpuPerformance cpu(String model, int game, String multiCore) {
        return CpuPerformance.builder().model(model).gameScore(BigDecimal.valueOf(game)).fastCoreScore(BigDecimal.valueOf(game))
                .multiCoreScore(new BigDecimal(multiCore)).build();
    }

    private static GpuPerformance card(String chip, int vramGb, int game) {
        return GpuPerformance.builder().chip(chip).vramGb(vramGb).gameScore(BigDecimal.valueOf(game)).build();
    }
}
