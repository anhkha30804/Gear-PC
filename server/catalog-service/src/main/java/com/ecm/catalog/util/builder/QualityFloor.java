package com.ecm.catalog.util.builder;

import com.ecm.catalog.util.compatibility.BuildPart;
import com.ecm.catalog.util.compatibility.PowerBudget;
import com.ecm.catalog.util.compatibility.SpecKeys;
import com.ecm.catalog.util.performance.CpuModel;

import java.util.List;
import java.util.Set;
import java.util.regex.Pattern;

/**
 * The least quality a mainboard, power supply and cooler need, so "the cheapest that fits" is still sensible next to an
 * expensive card or CPU. The efficiency rating stands in for the quality of a supply because the shop knows nothing better.
 */
final class QualityFloor {

    private static final List<String> EFFICIENCY = List.of("white", "bronze", "silver", "gold", "platinum", "titanium");
    private static final int ANY = 0;
    private static final int BRONZE = EFFICIENCY.indexOf("bronze");
    private static final int GOLD = EFFICIENCY.indexOf("gold");
    private static final int MIN_WATTS = 450;
    private static final double BRONZE_CARD_SCORE = 20;
    private static final double GOLD_CARD_SCORE = 44;
    private static final double NATIVE_CABLE_CARD_SCORE = 67;
    private static final String SIXTEEN_PIN = "16-pin";

    private static final int HUNGRY_CPU_WATTS = 105;
    private static final int HUNGRY_CPU_CORES = 12;
    private static final Set<String> ENTRY_CHIPSETS = Set.of("H410", "H510", "H610", "A520", "A620");

    private static final int TOWER_COOLER_MM = 150;

    /** What the heat of a CPU asks of its cooler and supply. A cooler passes with a tall enough tower or a large enough radiator. */
    enum Heat {
        NORMAL(false, 0, MIN_WATTS),
        HOT(true, 240, MIN_WATTS),
        VERY_HOT(true, 240, 650),
        EXTREME(false, 360, 750);

        /*
         * The shop only knows the base power of 65-150 W, which these Intel chips share with others drawing far less under a long
         * load, so they are told apart by name. Maximum Turbo Power on intel.com, 2026-12-25: 241-253 W and 219 W.
         */
        private static final Pattern EXTREME_MODEL = Pattern.compile("i[79]-1[34]\\d00K[FS]?|i9-12900K[FS]?|Ultra [79] 2\\d\\dKF?( Plus)?");
        private static final Pattern VERY_HOT_MODEL = Pattern.compile("i[79]-1[34]\\d00F?");
        private static final int HOT_WATTS = 120;

        private final boolean towerCoolerWillDo;
        private final int radiatorMm;
        private final int psuWatts;

        Heat(boolean towerCoolerWillDo, int radiatorMm, int psuWatts) {
            this.towerCoolerWillDo = towerCoolerWillDo;
            this.radiatorMm = radiatorMm;
            this.psuWatts = psuWatts;
        }

        static Heat of(BuildPart cpu) {
            String model = CpuModel.ofName(cpu.name()).orElse("");
            if (EXTREME_MODEL.matcher(model).matches()) {
                return EXTREME;
            }
            if (VERY_HOT_MODEL.matcher(model).matches()) {
                return VERY_HOT;
            }
            return atLeast(cpu.number(SpecKeys.TDP), HOT_WATTS) ? HOT : NORMAL;
        }
    }

    private QualityFloor() {
    }

    static boolean hungry(BuildPart cpu) {
        return atLeast(cpu.number(SpecKeys.TDP), HUNGRY_CPU_WATTS) || atLeast(cpu.number(SpecKeys.CORES), HUNGRY_CPU_CORES);
    }

    static boolean board(BuildPart board, boolean hungryCpu) {
        return !hungryCpu || !ENTRY_CHIPSETS.contains(board.text(SpecKeys.CHIPSET));
    }

    static boolean cooler(BuildPart cooler, Heat heat) {
        return heat == Heat.NORMAL || atLeast(cooler.number(SpecKeys.RADIATOR), heat.radiatorMm)
                || (heat.towerCoolerWillDo && atLeast(cooler.number(SpecKeys.COOLER_HEIGHT), TOWER_COOLER_MM));
    }

    static boolean supply(BuildPart psu, PowerBudget power, boolean hungryCpu, Heat heat, ScoredPart gpu) {
        Double watts = psu.number(SpecKeys.WATTAGE);
        if (power == null || watts == null || watts < Math.max(heat.psuWatts, power.recommendedWatts())) {
            return false;
        }
        int needed = Math.max(cardGrade(gpu), hungryCpu ? BRONZE : ANY);
        if (EFFICIENCY.indexOf(psu.text(SpecKeys.EFFICIENCY)) < needed) {
            return false;
        }
        return !needsNativeCable(gpu) || Boolean.TRUE.equals(psu.flag(SpecKeys.HAS_16_PIN));
    }

    /** Position in {@link #EFFICIENCY} that a card asks for. A card without a score is treated as a strong one. */
    static int cardGrade(ScoredPart gpu) {
        if (gpu == null) {
            return ANY;
        }
        if (gpu.gameScore() == null || gpu.gameScore() >= GOLD_CARD_SCORE) {
            return GOLD;
        }
        return gpu.gameScore() >= BRONZE_CARD_SCORE ? BRONZE : ANY;
    }

    /** An adapter on the 16-pin plug of a card this strong is a known fire risk; plugs the shop does not know count as 16-pin. */
    static boolean needsNativeCable(ScoredPart gpu) {
        if (gpu == null || gpu.gameScore() == null || gpu.gameScore() < NATIVE_CABLE_CARD_SCORE) {
            return false;
        }
        List<String> connectors = gpu.offer().part().list(SpecKeys.POWER_CONNECTORS);
        return connectors == null || connectors.stream().anyMatch(connector -> connector.endsWith(SIXTEEN_PIN));
    }

    private static boolean atLeast(Double value, int limit) {
        return value != null && value >= limit;
    }
}
