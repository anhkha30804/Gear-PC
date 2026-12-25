package com.ecm.catalog.util.builder;

import com.ecm.catalog.entity.CpuPerformance;
import com.ecm.catalog.entity.GpuPerformance;
import com.ecm.catalog.util.compatibility.BuildPart;
import com.ecm.catalog.util.compatibility.SpecKeys;
import com.ecm.catalog.util.performance.CpuModel;
import com.ecm.catalog.util.performance.GpuScore;
import com.ecm.catalog.util.performance.PcNeed;
import com.ecm.catalog.util.performance.PerformanceScores;

import java.math.BigDecimal;
import java.util.EnumMap;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.function.Function;
import java.util.function.ToIntFunction;

/** Points of each part, following docs/PC_BUILD_BY_NEED.md as approved by the shop owner on 2026-12-25. */
final class BuildScorer {

    private static final double FULL = 100;
    // Capacity: the minimum earns 80 points and twice the minimum 100. More earns nothing, or spare money ends up in memory.
    private static final double MINIMUM_CAPACITY = 80;
    private static final double SINGLE_MODULE_PENALTY = 10;
    private static final double SLOW_MEMORY_PENALTY = 5;
    private static final String DDR5 = "DDR5";
    private static final int FULL_SPEED_DDR5 = 6000;
    private static final int FULL_SPEED_DDR4 = 3200;
    private static final double SATA_PENALTY = 20;
    private static final double OLD_PCIE_PENALTY = 5;
    private static final String SATA = "SATA";
    private static final int CURRENT_PCIE_GENERATION = 4;
    // An i5-12400 is all an office PC can use
    private static final double ENOUGH_FOR_OFFICE = 58;
    // An i5-14600K compiles fast enough for nearly every programmer: it earns 90 points, and the many cores beyond it share
    // the last 10. Counted in full, they once paired an i9 with a GTX 1660 SUPER for light games and programming.
    private static final double ENOUGH_FOR_CODING = 45.7;
    private static final double ENOUGH_FOR_CODING_POINTS = 90;
    // CPU score a card needs at 1080p: 40 + 0.4 x the score of the card
    private static final double CPU_BASE = 40;
    private static final double CPU_PER_GPU_POINT = 0.4;
    private static final double LOSS_PER_MISSING_POINT = 0.01;
    private static final double UNUSABLE_GAP = 15;

    private final BuildRequirement requirement;
    private final PerformanceScores scores;

    BuildScorer(BuildRequirement requirement, PerformanceScores scores) {
        this.requirement = requirement;
        this.scores = scores;
    }

    /** Empty when a main need has no score for this CPU, unless the customer decided on it. */
    Optional<ScoredPart> cpu(PartOffer offer) {
        Optional<CpuPerformance> performance = scores.cpu(offer.part());
        String model = CpuModel.ofName(offer.part().name()).orElse(offer.part().name());
        return scored(offer, 1, model, performance.map(CpuPerformance::getGameScore).orElse(null), need -> need.weights().cpu(),
                need -> performance.map(cpu -> cpuPoints(need, cpu)).orElse(null));
    }

    /** Empty when a main need has no score for this card, unless the customer decided on it. */
    Optional<ScoredPart> gpu(PartOffer offer) {
        Optional<GpuPerformance> performance = scores.gpu(offer.part());
        return scored(offer, 1, cardModel(offer.part()), performance.map(GpuPerformance::getGameScore).orElse(null), need -> need.weights().gpu(),
                need -> need.gpuScore() == GpuScore.NONE ? Double.valueOf(0) : performance.map(gpu -> gpuPoints(need, gpu)).orElse(null));
    }

    ScoredPart memory(PartOffer kit, int quantity) {
        BuildPart part = kit.part();
        double points = capacityPoints(number(part, SpecKeys.CAPACITY) * quantity, requirement.ramGb());
        if (number(part, SpecKeys.KIT_MODULES) * quantity == 1) {
            points -= SINGLE_MODULE_PENALTY;
        }
        int fullSpeed = DDR5.equals(part.text(SpecKeys.RAM_TYPE)) ? FULL_SPEED_DDR5 : FULL_SPEED_DDR4;
        if (number(part, SpecKeys.RAM_SPEED) < fullSpeed) {
            points -= SLOW_MEMORY_PENALTY;
        }
        double total = Math.max(0, points);
        return scored(kit, quantity, kit.part().name(), null, need -> need.weights().ram(), need -> total).orElseThrow();
    }

    ScoredPart drive(PartOffer drive) {
        BuildPart part = drive.part();
        double points = capacityPoints(number(part, SpecKeys.CAPACITY), requirement.ssdGb());
        if (SATA.equals(part.text(SpecKeys.DRIVE_INTERFACE))) {
            points -= SATA_PENALTY;
        } else if (number(part, SpecKeys.PCIE_GENERATION) < CURRENT_PCIE_GENERATION) {
            points -= OLD_PCIE_PENALTY;
        }
        double total = Math.max(0, points);
        return scored(drive, 1, drive.part().name(), null, need -> need.weights().ssd(), need -> total).orElseThrow();
    }

    /** What is left of the score when the CPU holds the card back in games: 1 when it does not, 0 when the pair makes no sense. */
    double balance(ScoredPart cpu, ScoredPart gpu) {
        if (gpu == null || !requirement.mainlyGames() || cpu.gameScore() == null || gpu.gameScore() == null) {
            return 1;
        }
        double wanted = CPU_BASE + CPU_PER_GPU_POINT * gpu.gameScore() - requirement.cpuRelief();
        double gap = Math.max(0, wanted - cpu.gameScore());
        boolean customersPair = cpu.offer().fixed() && gpu.offer().fixed();
        if (gap >= UNUSABLE_GAP && !customersPair) {
            return 0;
        }
        return 1 - LOSS_PER_MISSING_POINT * Math.min(gap, UNUSABLE_GAP);
    }

    private Optional<ScoredPart> scored(PartOffer offer, int quantity, String model, BigDecimal gameScore,
                                        ToIntFunction<PcNeed> weight, Function<PcNeed, Double> points) {
        Map<PcNeed, Double> shares = new EnumMap<>(PcNeed.class);
        for (PcNeed need : requirement.mainNeeds()) {
            Double earned = points.apply(need);
            if (earned == null && !offer.fixed()) {
                return Optional.empty();
            }
            shares.put(need, earned == null ? 0 : earned * weight.applyAsInt(need) / FULL);
        }
        return Optional.of(new ScoredPart(offer, quantity, model, shares, gameScore == null ? null : gameScore.doubleValue()));
    }

    private static String cardModel(BuildPart card) {
        String chip = card.text(SpecKeys.GPU_CHIP);
        return chip == null ? card.name() : chip.toUpperCase(Locale.ROOT) + " " + card.number(SpecKeys.VRAM);
    }

    private static Double cpuPoints(PcNeed need, CpuPerformance cpu) {
        BigDecimal score = switch (need.cpuScore()) {
            case GAME -> cpu.getGameScore();
            case FAST_CORE -> cpu.getFastCoreScore();
            case MULTI_CORE -> cpu.getMultiCoreScore();
        };
        if (score == null) {
            return null;
        }
        return switch (need) {
            case OFFICE -> Math.min(FULL, score.doubleValue() / ENOUGH_FOR_OFFICE * FULL);
            case CODING -> codingPoints(score.doubleValue());
            default -> score.doubleValue();
        };
    }

    private static double codingPoints(double score) {
        if (score <= ENOUGH_FOR_CODING) {
            return score / ENOUGH_FOR_CODING * ENOUGH_FOR_CODING_POINTS;
        }
        return ENOUGH_FOR_CODING_POINTS + (score - ENOUGH_FOR_CODING) / (FULL - ENOUGH_FOR_CODING) * (FULL - ENOUGH_FOR_CODING_POINTS);
    }

    private static Double gpuPoints(PcNeed need, GpuPerformance gpu) {
        BigDecimal score = need.gpuScore() == GpuScore.GAME ? gpu.getGameScore() : gpu.getComputeScore();
        return score == null ? null : score.doubleValue();
    }

    private static double capacityPoints(double capacity, int minimum) {
        double doublings = capacity <= minimum ? 0 : Math.min(1, Math.log(capacity / minimum) / Math.log(2));
        return MINIMUM_CAPACITY + (FULL - MINIMUM_CAPACITY) * doublings;
    }

    private static double number(BuildPart part, String key) {
        Double value = part.number(key);
        return value == null ? 0 : value;
    }
}
