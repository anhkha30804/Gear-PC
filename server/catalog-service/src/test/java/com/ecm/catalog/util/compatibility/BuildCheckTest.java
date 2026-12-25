package com.ecm.catalog.util.compatibility;

import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.EnumMap;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import static com.ecm.catalog.util.compatibility.CheckStatus.INCOMPATIBLE;
import static com.ecm.catalog.util.compatibility.CheckStatus.OK;
import static com.ecm.catalog.util.compatibility.CheckStatus.UNKNOWN;
import static com.ecm.catalog.util.compatibility.CheckStatus.WARNING;
import static com.ecm.catalog.util.compatibility.CompatibilityRule.*;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Every test starts from a complete build that passes all rules and changes only what it is about. */
class BuildCheckTest {

    private final Map<PartSlot, String> names = new EnumMap<>(PartSlot.class);
    private final Map<PartSlot, Map<String, Object>> specs = new EnumMap<>(PartSlot.class);
    private final Map<PartSlot, Integer> quantities = new EnumMap<>(PartSlot.class);

    BuildCheckTest() {
        part(PartSlot.CPU, "CPU Intel Core i5-12400F", Map.of("socket", "LGA1700", "memory_types", List.of("DDR4", "DDR5"),
                "tdp_watts", 65, "has_integrated_graphics", false));
        part(PartSlot.MAINBOARD, "Mainboard B760M", Map.of("socket", "LGA1700", "chipset", "B760", "ram_type", "DDR5",
                "ram_slots", 4, "form_factor", "mATX", "m2_slots", 2));
        part(PartSlot.RAM, "RAM 2x16GB", Map.of("ram_type", "DDR5", "form", "desktop", "kit_modules", 2));
        part(PartSlot.GPU, "RTX 4060", Map.of("gpu_length_mm", 250, "tdp_watts", 115, "recommended_psu_w", 550,
                "power_connectors", List.of("1x16-pin")));
        part(PartSlot.SSD, "SSD 1TB", Map.of("form_factor", "M.2"));
        part(PartSlot.PSU, "PSU 650W", Map.of("wattage", 650, "length_mm", 140, "has_12v_2x6", true, "psu_form_factor", "ATX"));
        part(PartSlot.CASE, "Case", Map.of("supported_form_factors", List.of("ATX", "mATX", "ITX"), "max_gpu_length_mm", 330,
                "max_cooler_height_mm", 165, "max_radiator_mm", 360, "max_psu_length_mm", 180, "supported_psu_form_factors", List.of("ATX")));
        part(PartSlot.COOLER, "Tản nhiệt khí", Map.of("supported_sockets", List.of("LGA1700", "AM5"), "cooler_height_mm", 155, "tdp_watts", 180));
    }

    @Test
    void aBuildThatPassesEveryRuleIsVerified() {
        BuildCheck check = check();
        assertEquals(BuildVerdict.VERIFIED, check.verdict());
        assertEquals(OK, check.overall());
        assertTrue(check.missingParts().isEmpty());
        assertTrue(check.results().stream().allMatch(result -> result.finding().status() == OK));
    }

    @Test
    void onlyRulesForChosenPartsRun() {
        specs.keySet().removeIf(slot -> slot != PartSlot.CPU);
        BuildCheck check = check();
        assertEquals(List.of(DISPLAY_OUTPUT, CPU_NEEDS_COOLER), check.results().stream().map(BuildCheck.Result::rule).toList());
        assertEquals(BuildVerdict.INCOMPLETE, check.verdict());
        assertEquals(WARNING, status(DISPLAY_OUTPUT));
    }

    @Test
    void anEmptyBuildIsIncompleteNotVerified() {
        specs.clear();
        assertEquals(BuildVerdict.INCOMPLETE, check().verdict());
    }

    @Test
    void differentSocketsClashAndTheChipsetIsNotJudged() {
        set(PartSlot.MAINBOARD, "socket", "AM5");
        assertBlocks(CPU_MOBO_SOCKET);
        assertTrue(finding(CPU_MOBO_CHIPSET).isEmpty());
    }

    @Test
    void sameSocketIsNotEnoughWhenTheChipsetIsTooOld() {
        lga1200("CPU Intel Core i5-11400F", "Mainboard H410M", "H410");
        assertBlocks(CPU_MOBO_CHIPSET);
        assertNotNull(finding(CPU_MOBO_CHIPSET).orElseThrow().source());
        assertTrue(finding(MOBO_BIOS).isEmpty());
    }

    @Test
    void aRenamedBoardIsUnknownRatherThanRejected() {
        lga1200("CPU Intel Core i5-11400F", "Mainboard GIGABYTE H410M H V2", "H410");
        assertNeedsCheck(CPU_MOBO_CHIPSET);
    }

    @Test
    void aNewerCpuOnTheSameChipsetNeedsABiosUpdate() {
        names.put(PartSlot.CPU, "CPU Intel Core i5-14400F");
        assertEquals(OK, status(CPU_MOBO_CHIPSET));
        assertEquals(WARNING, status(MOBO_BIOS));
        assertEquals(BuildVerdict.VERIFIED, check().verdict());
    }

    @Test
    void aCpuOrChipsetMissingFromTheTableIsUnknown() {
        names.put(PartSlot.CPU, "CPU mới chưa có trong bảng");
        assertNeedsCheck(CPU_MOBO_CHIPSET);
        names.put(PartSlot.CPU, "CPU Intel Core i5-12400F");
        set(PartSlot.MAINBOARD, "chipset", "Z999");
        assertNeedsCheck(CPU_MOBO_CHIPSET);
    }

    @Test
    void memoryTypeMustSuitTheCpuAndTheBoard() {
        set(PartSlot.RAM, "ram_type", "DDR4");
        assertBlocks(RAM_MOBO_TYPE);
        assertEquals(OK, status(CPU_RAM_TYPE));
        set(PartSlot.CPU, "memory_types", List.of("DDR5"));
        assertBlocks(CPU_RAM_TYPE);
    }

    @Test
    void laptopMemoryDoesNotFit() {
        set(PartSlot.RAM, "form", "laptop");
        assertBlocks(RAM_MOBO_TYPE);
    }

    @Test
    void memoryModulesAreCountedAcrossKits() {
        quantities.put(PartSlot.RAM, 2);
        assertEquals(OK, status(RAM_MOBO_SLOTS));
        quantities.put(PartSlot.RAM, 3);
        assertBlocks(RAM_MOBO_SLOTS);
    }

    @Test
    void m2DrivesNeedASlotEachAndSataDrivesNone() {
        quantities.put(PartSlot.SSD, 3);
        assertBlocks(SSD_MOBO_M2);
        set(PartSlot.SSD, "form_factor", "2.5\"");
        assertTrue(finding(SSD_MOBO_M2).isEmpty());
        set(PartSlot.SSD, "form_factor", "M.2");
        remove(PartSlot.MAINBOARD, "m2_slots");
        assertNeedsCheck(SSD_MOBO_M2);
    }

    @Test
    void aFinishedBuildWithoutAnyGraphicsIsRejected() {
        specs.remove(PartSlot.GPU);
        assertBlocks(DISPLAY_OUTPUT);
        set(PartSlot.CPU, "has_integrated_graphics", true);
        assertEquals(OK, status(DISPLAY_OUTPUT));
        assertEquals(BuildVerdict.VERIFIED, check().verdict());
    }

    @Test
    void theBoardMustFitTheCase() {
        set(PartSlot.MAINBOARD, "form_factor", "E-ATX");
        assertBlocks(MOBO_CASE_SIZE);
        set(PartSlot.MAINBOARD, "form_factor", "mATX");
        set(PartSlot.CASE, "supported_form_factors", List.of("E-ATX"));
        assertNeedsCheck(MOBO_CASE_SIZE);
    }

    @Test
    void sizesExactlyAtTheLimitFit() {
        set(PartSlot.GPU, "gpu_length_mm", 330);
        set(PartSlot.COOLER, "cooler_height_mm", 165);
        set(PartSlot.PSU, "length_mm", 180);
        assertEquals(BuildVerdict.VERIFIED, check().verdict());
    }

    @Test
    void sizesOverTheLimitDoNotFitAndTheMessageNamesBothNumbers() {
        set(PartSlot.GPU, "gpu_length_mm", 330.5);
        assertBlocks(GPU_CASE_LENGTH);
        String message = finding(GPU_CASE_LENGTH).orElseThrow().message();
        assertTrue(message.contains("330.5mm") && message.contains("330mm"), message);
        set(PartSlot.GPU, "gpu_length_mm", 250);
        set(PartSlot.COOLER, "cooler_height_mm", 166);
        assertBlocks(COOLER_CASE_HEIGHT);
        set(PartSlot.COOLER, "cooler_height_mm", 155);
        set(PartSlot.PSU, "length_mm", 181);
        assertBlocks(PSU_CASE_LENGTH);
    }

    @Test
    void theCoolerMustHoldTheSocket() {
        set(PartSlot.COOLER, "supported_sockets", List.of("AM4"));
        assertBlocks(COOLER_CPU_SOCKET);
    }

    @Test
    void aRadiatorMustFitTheCase() {
        aio(360);
        assertEquals(OK, status(COOLER_CASE_RADIATOR));
        assertTrue(finding(COOLER_CASE_HEIGHT).isEmpty());
        aio(420);
        assertBlocks(COOLER_CASE_RADIATOR);
        aio(280);
        assertNeedsCheck(COOLER_CASE_RADIATOR);
        set(PartSlot.CASE, "max_radiator_mm", 0);
        assertBlocks(COOLER_CASE_RADIATOR);
    }

    @Test
    void aLongCardMayTouchAFrontRadiator() {
        aio(360);
        set(PartSlot.GPU, "gpu_length_mm", 275);
        assertEquals(OK, status(GPU_RADIATOR_SPACE));
        set(PartSlot.GPU, "gpu_length_mm", 276);
        assertEquals(WARNING, status(GPU_RADIATOR_SPACE));
    }

    @Test
    void aWeakCoolerIsAWarning() {
        set(PartSlot.COOLER, "tdp_watts", 60);
        assertEquals(WARNING, status(COOLER_TDP));
    }

    @Test
    void aBuildWithoutACoolerIsNotVerified() {
        specs.remove(PartSlot.COOLER);
        assertEquals(WARNING, status(CPU_NEEDS_COOLER));
        assertEquals(List.of(PartSlot.COOLER), check().missingParts());
        assertEquals(BuildVerdict.INCOMPLETE, check().verdict());
    }

    @Test
    void thePowerSupplyHasAMinimumAndARecommendedLevel() {
        // 65 + 115 + 100 = 280 W of load; the card maker advises 550 W
        assertEquals(new PowerBudget(280, 550), check().power());
        set(PartSlot.PSU, "wattage", 280);
        assertEquals(OK, status(PSU_MINIMUM_POWER));
        assertEquals(WARNING, status(PSU_RECOMMENDED_POWER));
        set(PartSlot.PSU, "wattage", 279);
        assertBlocks(PSU_MINIMUM_POWER);
        assertTrue(finding(PSU_RECOMMENDED_POWER).isEmpty());
        remove(PartSlot.GPU, "recommended_psu_w");
        assertEquals(new PowerBudget(280, 350), check().power());
    }

    @Test
    void thePowerSupplySizeMustSuitTheCase() {
        set(PartSlot.CASE, "supported_psu_form_factors", List.of("SFX"));
        assertBlocks(PSU_CASE_FORM);
        set(PartSlot.CASE, "supported_psu_form_factors", List.of("ATX"));
        set(PartSlot.PSU, "psu_form_factor", "SFX");
        assertEquals(WARNING, status(PSU_CASE_FORM));
        remove(PartSlot.PSU, "psu_form_factor");
        assertNeedsCheck(PSU_CASE_FORM);
    }

    @Test
    void aSupplyWithoutThe16PinPlugIsAWarning() {
        set(PartSlot.PSU, "has_12v_2x6", false);
        assertEquals(WARNING, status(GPU_PSU_CONNECTOR));
    }

    @Test
    void missingNotesAreListedButDoNotHoldBackTheVerdict() {
        remove(PartSlot.PSU, "length_mm");
        remove(PartSlot.COOLER, "tdp_watts");
        remove(PartSlot.GPU, "power_connectors");
        for (CompatibilityRule rule : List.of(PSU_CASE_LENGTH, COOLER_TDP, GPU_PSU_CONNECTOR)) {
            assertEquals(UNKNOWN, status(rule));
            assertTrue(finding(rule).orElseThrow().minor());
        }
        assertEquals(BuildVerdict.VERIFIED, check().verdict());
        assertEquals(WARNING, check().overall());
    }

    @Test
    void aCaseWithItsOwnSupplyNeedsNoOtherButItsPowerIsUnknown() {
        set(PartSlot.CASE, "psu_included", true);
        specs.remove(PartSlot.PSU);
        assertTrue(check().missingParts().isEmpty());
        assertNeedsCheck(PSU_MINIMUM_POWER);
    }

    @Test
    void withoutAnySpecsNoRuleEverPasses() {
        specs.replaceAll((slot, values) -> new HashMap<>());
        List<CompatibilityRule> passed = check().results().stream()
                .filter(result -> result.finding().status() == OK).map(BuildCheck.Result::rule).toList();
        // These two only ask whether a part is chosen
        assertEquals(List.of(DISPLAY_OUTPUT, CPU_NEEDS_COOLER), passed);
        assertEquals(BuildVerdict.NEEDS_CHECK, check().verdict());
    }

    private void part(PartSlot slot, String name, Map<String, Object> values) {
        names.put(slot, name);
        specs.put(slot, new HashMap<>(values));
    }

    private void set(PartSlot slot, String key, Object value) {
        specs.get(slot).put(key, value);
    }

    private void remove(PartSlot slot, String key) {
        specs.get(slot).remove(key);
    }

    private void lga1200(String cpu, String board, String chipset) {
        names.put(PartSlot.CPU, cpu);
        names.put(PartSlot.MAINBOARD, board);
        set(PartSlot.CPU, "socket", "LGA1200");
        set(PartSlot.MAINBOARD, "socket", "LGA1200");
        set(PartSlot.MAINBOARD, "chipset", chipset);
        set(PartSlot.COOLER, "supported_sockets", List.of("LGA1200"));
    }

    private void aio(int radiator) {
        part(PartSlot.COOLER, "Tản nhiệt nước", Map.of("supported_sockets", List.of("LGA1700"), "radiator_mm", radiator, "tdp_watts", 250));
    }

    private BuildCheck check() {
        List<BuildPart> parts = new ArrayList<>();
        specs.forEach((slot, values) -> parts.add(new BuildPart(slot, names.get(slot), values, quantities.getOrDefault(slot, 1))));
        return BuildCheck.of(new PcBuild(parts));
    }

    private Optional<Finding> finding(CompatibilityRule rule) {
        return check().results().stream().filter(result -> result.rule() == rule).map(BuildCheck.Result::finding).findFirst();
    }

    private CheckStatus status(CompatibilityRule rule) {
        return finding(rule).orElseThrow().status();
    }

    private void assertBlocks(CompatibilityRule rule) {
        assertEquals(INCOMPATIBLE, status(rule));
        assertFalse(finding(rule).orElseThrow().suggestion().isBlank());
        assertEquals(BuildVerdict.INCOMPATIBLE, check().verdict());
    }

    private void assertNeedsCheck(CompatibilityRule rule) {
        assertEquals(UNKNOWN, status(rule));
        assertFalse(finding(rule).orElseThrow().missingSpecs().isEmpty());
        assertEquals(BuildVerdict.NEEDS_CHECK, check().verdict());
    }
}
