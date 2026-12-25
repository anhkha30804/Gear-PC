package com.ecm.catalog.util.builder;

import com.ecm.catalog.entity.CpuPerformance;
import com.ecm.catalog.entity.GpuPerformance;
import com.ecm.catalog.util.builder.PartOffer.Use;
import com.ecm.catalog.util.compatibility.BuildPart;
import com.ecm.catalog.util.compatibility.PartSlot;
import com.ecm.catalog.util.performance.PerformanceScores;

import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.function.UnaryOperator;

/** A small shop: two platforms, three cards and one or two of everything else. Prices are in thousands of VND. */
final class TestParts {

    static final String I5 = "CPU Intel Core i5-12400F";
    static final String I5_GRAPHICS = "CPU Intel Core i5-12400";
    static final String RYZEN = "CPU AMD Ryzen 7 7700";
    static final String RTX_3060 = "RTX 3060 12GB";
    static final String RTX_5060 = "RTX 5060 8GB";
    static final String RTX_5090 = "RTX 5090 32GB";

    static final List<GpuPerformance> GPU_SCORES = List.of(gpu("RTX 3060", 12, 22, 11, true), gpu("RTX 5060", 8, 32, 20, true),
            gpu("RTX 5090", 32, 100, 100, true), gpu("RX 6500 XT", 4, 9, null, false));
    static final List<CpuPerformance> CPU_SCORES = List.of(cpu("i5-12400F", 58, 58, 22), cpu("i5-12400", 58, 58, 22),
            cpu("Ryzen 7 7700", 73, 73, 37), cpu("i7-14700K", 80, 80, 60));
    static final PerformanceScores SCORES = new PerformanceScores(GPU_SCORES, CPU_SCORES);

    private TestParts() {
    }

    static List<PartOffer> shop() {
        return new ArrayList<>(List.of(
                part(PartSlot.CPU, I5, 3000, Map.of("socket", "LGA1700", "cores", 6, "tdp_watts", 65, "memory_types", List.of("DDR4", "DDR5"),
                        "has_integrated_graphics", false)),
                part(PartSlot.CPU, I5_GRAPHICS, 3600, Map.of("socket", "LGA1700", "cores", 6, "tdp_watts", 65,
                        "memory_types", List.of("DDR4", "DDR5"), "has_integrated_graphics", true)),
                part(PartSlot.CPU, RYZEN, 6000, Map.of("socket", "AM5", "cores", 8, "tdp_watts", 65, "memory_types", List.of("DDR5"),
                        "has_integrated_graphics", true)),
                part(PartSlot.MAINBOARD, "B760 DDR4", 2500, Map.of("socket", "LGA1700", "chipset", "B760", "ram_type", "DDR4", "ram_slots", 4,
                        "form_factor", "mATX", "m2_slots", 2)),
                part(PartSlot.MAINBOARD, "B650 DDR5", 3500, Map.of("socket", "AM5", "chipset", "B650", "ram_type", "DDR5", "ram_slots", 2,
                        "form_factor", "ATX", "m2_slots", 2)),
                part(PartSlot.RAM, "DDR4 16GB", 1500, Map.of("form", "desktop", "ram_type", "DDR4", "capacity_gb", 16, "kit_modules", 1,
                        "speed_mhz", 3200)),
                part(PartSlot.RAM, "DDR5 32GB", 6000, Map.of("form", "desktop", "ram_type", "DDR5", "capacity_gb", 32, "kit_modules", 2,
                        "speed_mhz", 6000)),
                card(RTX_3060, "RTX 3060", 12, 7000, 170, 240, "1x8-pin"),
                card(RTX_5060, "RTX 5060", 8, 8500, 145, 240, "1x8-pin"),
                card(RTX_5090, "RTX 5090", 32, 90000, 575, 340, "1x16-pin"),
                part(PartSlot.SSD, "SSD 1TB", 2000, Map.of("capacity_gb", 1000, "interface", "NVMe", "pcie_gen", 4, "form_factor", "M.2")),
                psu("Bronze 650W", 1200, 650, "bronze", false),
                psu("Gold 1200W", 5000, 1200, "gold", true),
                pcCase("Small case", 600, List.of("mATX", "ITX"), 300),
                pcCase("Large case", 1200, List.of("ATX", "mATX", "ITX"), 400),
                part(PartSlot.COOLER, "Tower cooler", 500, Map.of("cooler_height_mm", 155,
                        "supported_sockets", List.of("LGA1700", "AM5")))));
    }

    static PartOffer card(String name, String chip, int vramGb, long price, int watts, int length, String connector) {
        return part(PartSlot.GPU, name, price, Map.of("gpu_chip", chip, "vram_gb", vramGb, "tdp_watts", watts, "gpu_length_mm", length,
                "power_connectors", List.of(connector)));
    }

    static PartOffer psu(String name, long price, int watts, String efficiency, boolean sixteenPin) {
        return part(PartSlot.PSU, name, price, Map.of("wattage", watts, "efficiency_rating", efficiency, "psu_form_factor", "ATX",
                "has_12v_2x6", sixteenPin));
    }

    static PartOffer pcCase(String name, long price, List<String> boards, int gpuLength) {
        return part(PartSlot.CASE, name, price, Map.of("supported_form_factors", boards, "max_gpu_length_mm", gpuLength,
                "max_cooler_height_mm", 160, "supported_psu_form_factors", List.of("ATX")));
    }

    static PartOffer part(PartSlot slot, String name, long price, Map<String, Object> specifications) {
        return offer(slot, name, price, specifications, 10, Use.OPTIONAL);
    }

    static PartOffer offer(PartSlot slot, String name, long price, Map<String, Object> specifications, int stock, Use use) {
        return new PartOffer(new BuildPart(slot, name, specifications, 1), UUID.nameUUIDFromBytes(name.getBytes()), UUID.randomUUID(), price,
                stock, use);
    }

    /** The same offers with one of them decided by the customer. */
    static List<PartOffer> with(Use use, String name) {
        return change(name, offer -> new PartOffer(offer.part(), offer.variantId(), offer.productId(), use == Use.OWNED ? 0 : offer.price(),
                offer.stock(), use));
    }

    /** The same offers with one specification of one of them missing. */
    static List<PartOffer> without(String name, String key) {
        return change(name, offer -> {
            Map<String, Object> specifications = new HashMap<>(offer.part().specifications());
            specifications.remove(key);
            return part(offer.part().slot(), name, offer.price(), specifications);
        });
    }

    static PartOffer named(List<PartOffer> offers, String name) {
        return offers.stream().filter(offer -> offer.part().name().equals(name)).findFirst().orElseThrow();
    }

    private static List<PartOffer> change(String name, UnaryOperator<PartOffer> change) {
        List<PartOffer> offers = shop();
        PartOffer original = named(offers, name);
        offers.set(offers.indexOf(original), change.apply(original));
        return offers;
    }

    private static GpuPerformance gpu(String chip, int vramGb, int game, Integer compute, boolean encoder) {
        return GpuPerformance.builder().chip(chip).vramGb(vramGb).gameScore(BigDecimal.valueOf(game))
                .computeScore(compute == null ? null : BigDecimal.valueOf(compute)).videoEncoder(encoder).build();
    }

    private static CpuPerformance cpu(String model, int game, int fastCore, int multiCore) {
        return CpuPerformance.builder().model(model).gameScore(BigDecimal.valueOf(game)).fastCoreScore(BigDecimal.valueOf(fastCore))
                .multiCoreScore(BigDecimal.valueOf(multiCore)).build();
    }
}
