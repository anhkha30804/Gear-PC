package com.ecm.catalog.util.compatibility;

import java.util.List;
import java.util.Optional;
import java.util.function.Function;

/** Every compatibility rule. A new rule is one constant here and one function; nothing else changes. */
public enum CompatibilityRule {
    CPU_MOBO_SOCKET(PlatformRules::socket, PartSlot.CPU, PartSlot.MAINBOARD),
    CPU_MOBO_CHIPSET(PlatformRules::chipset, PartSlot.CPU, PartSlot.MAINBOARD),
    MOBO_BIOS(PlatformRules::bios, PartSlot.CPU, PartSlot.MAINBOARD),
    CPU_RAM_TYPE(PlatformRules::cpuMemory, PartSlot.CPU, PartSlot.RAM),
    RAM_MOBO_TYPE(PlatformRules::boardMemory, PartSlot.RAM, PartSlot.MAINBOARD),
    RAM_MOBO_SLOTS(PlatformRules::memorySlots, PartSlot.RAM, PartSlot.MAINBOARD),
    SSD_MOBO_M2(PlatformRules::m2Slots, PartSlot.SSD, PartSlot.MAINBOARD),
    DISPLAY_OUTPUT(PlatformRules::displayOutput, PartSlot.CPU, PartSlot.GPU),
    MOBO_CASE_SIZE(FitRules::boardSize, PartSlot.MAINBOARD, PartSlot.CASE),
    GPU_CASE_LENGTH(FitRules::gpuLength, PartSlot.GPU, PartSlot.CASE),
    GPU_RADIATOR_SPACE(FitRules::radiatorSpace, PartSlot.GPU, PartSlot.COOLER, PartSlot.CASE),
    CPU_NEEDS_COOLER(FitRules::coolerChosen, PartSlot.CPU, PartSlot.COOLER),
    COOLER_CPU_SOCKET(FitRules::coolerSocket, PartSlot.COOLER, PartSlot.CPU),
    COOLER_CASE_HEIGHT(FitRules::coolerHeight, PartSlot.COOLER, PartSlot.CASE),
    COOLER_CASE_RADIATOR(FitRules::radiatorSize, PartSlot.COOLER, PartSlot.CASE),
    COOLER_TDP(FitRules::coolerPower, PartSlot.COOLER, PartSlot.CPU),
    PSU_MINIMUM_POWER(PowerRules::minimum, PartSlot.PSU, PartSlot.CPU, PartSlot.GPU),
    PSU_RECOMMENDED_POWER(PowerRules::recommended, PartSlot.PSU, PartSlot.CPU, PartSlot.GPU),
    PSU_CASE_FORM(PowerRules::caseForm, PartSlot.PSU, PartSlot.CASE),
    PSU_CASE_LENGTH(PowerRules::caseLength, PartSlot.PSU, PartSlot.CASE),
    GPU_PSU_CONNECTOR(PowerRules::gpuConnector, PartSlot.GPU, PartSlot.PSU);

    private final Function<PcBuild, Finding> check;
    private final List<PartSlot> slots;

    CompatibilityRule(Function<PcBuild, Finding> check, PartSlot... slots) {
        this.check = check;
        this.slots = List.of(slots);
    }

    public List<PartSlot> slots() {
        return slots;
    }

    /** Empty when the parts this rule compares are not chosen yet. */
    public Optional<Finding> check(PcBuild build) {
        return Optional.ofNullable(check.apply(build));
    }
}
