package com.ecm.catalog.bootstrap;

import com.ecm.catalog.entity.CpuPerformance;
import com.ecm.catalog.entity.GpuPerformance;
import com.ecm.catalog.util.compatibility.BuildPart;
import com.ecm.catalog.util.compatibility.PartSlot;
import com.ecm.catalog.util.performance.PerformanceScores;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;

import java.io.IOException;
import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.regex.Pattern;
import java.util.stream.Collectors;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Reads the scores out of the migration, so a renamed product or a mistyped chip shows up without a database. */
class PerformanceScoreSeedTest {

    private static final Pattern GPU_ROW = Pattern.compile(
            "\\('([^']+)', (\\d+), ([\\d.]+), '\\w+', ([\\d.]+|NULL), (?:\\d+|NULL), (TRUE|FALSE)\\)");
    private static final Pattern CPU_ROW = Pattern.compile(
            "\\('([^']+)', ([\\d.]+), '\\w+', ([\\d.]+), ([\\d.]+|NULL), (?:\\d+|NULL), (?:TRUE|FALSE)\\)");

    private static PerformanceScores scores;
    private static Map<String, List<BuildPart>> parts;

    @BeforeAll
    static void loadScoresAndShopProducts() throws IOException {
        String sql;
        try (var file = PerformanceScoreSeedTest.class.getResourceAsStream("/db/migration/V16__performance_scores.sql")) {
            sql = new String(file.readAllBytes(), StandardCharsets.UTF_8);
        }
        List<GpuPerformance> gpus = new ArrayList<>();
        GPU_ROW.matcher(sql).results().forEach(row -> gpus.add(GpuPerformance.builder().chip(row.group(1))
                .vramGb(Integer.parseInt(row.group(2))).gameScore(new BigDecimal(row.group(3))).computeScore(score(row.group(4)))
                .videoEncoder(Boolean.parseBoolean(row.group(5))).build()));
        List<CpuPerformance> cpus = new ArrayList<>();
        CPU_ROW.matcher(sql).results().forEach(row -> cpus.add(CpuPerformance.builder().model(row.group(1))
                .gameScore(new BigDecimal(row.group(2))).fastCoreScore(new BigDecimal(row.group(3)))
                .multiCoreScore(score(row.group(4))).build()));
        assertEquals(40, gpus.size());
        assertEquals(90, cpus.size());
        scores = new PerformanceScores(gpus, cpus);

        SeedData data = SeedData.loadAll("/seed/catalog_seed.json");
        Map<UUID, String> types = data.categories().stream().filter(category -> category.hardwareType() != null)
                .collect(Collectors.toMap(SeedData.Category::id, SeedData.Category::hardwareType));
        parts = data.products().stream().filter(product -> types.containsKey(product.categoryId()))
                .filter(product -> PartSlot.ofHardwareType(types.get(product.categoryId())).isPresent())
                .collect(Collectors.groupingBy(product -> types.get(product.categoryId()), Collectors.mapping(
                        product -> new BuildPart(PartSlot.valueOf(types.get(product.categoryId())), product.name(),
                                product.specifications(), 1), Collectors.toList())));
    }

    @Test
    void everyCardAndCpuOfTheShopHasAGameScore() {
        assertFalse(parts.get("GPU").isEmpty());
        assertFalse(parts.get("CPU").isEmpty());
        assertEquals(List.of(), parts.get("GPU").stream().filter(part -> scores.gpu(part).isEmpty()).map(BuildPart::name).toList());
        assertEquals(List.of(), parts.get("CPU").stream().filter(part -> scores.cpu(part).isEmpty()).map(BuildPart::name).toList());
    }

    @Test
    void theSameChipWithLessMemoryIsAnotherCard() {
        assertTrue(card("RTX 5060 Ti", 16).getGameScore().compareTo(card("RTX 5060 Ti", 8).getGameScore()) > 0);
        assertFalse(card("RX 6500 XT", 4).isVideoEncoder());
        assertTrue(scores.gpu(part(PartSlot.GPU, "Unknown card", Map.of("gpu_chip", "RTX 9999", "vram_gb", 8))).isEmpty());
        assertTrue(scores.gpu(part(PartSlot.GPU, "Card without specs", Map.of())).isEmpty());
    }

    @Test
    void theExtraCacheOfAnX3dChipCountsForGamesOnly() {
        CpuPerformance cpu = scores.cpu(part(PartSlot.CPU, "CPU AMD Ryzen 7 9850X3D", Map.of())).orElseThrow();
        assertEquals(new BigDecimal("100"), cpu.getGameScore());
        assertEquals(new BigDecimal("80"), cpu.getFastCoreScore());
    }

    private static GpuPerformance card(String chip, int vramGb) {
        return scores.gpu(part(PartSlot.GPU, chip, Map.of("gpu_chip", chip, "vram_gb", vramGb))).orElseThrow();
    }

    private static BuildPart part(PartSlot slot, String name, Map<String, Object> specifications) {
        return new BuildPart(slot, name, specifications, 1);
    }

    private static BigDecimal score(String value) {
        return "NULL".equals(value) ? null : new BigDecimal(value);
    }
}
