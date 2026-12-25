package com.ecm.catalog.util.builder;

import com.ecm.catalog.entity.GpuPerformance;
import com.ecm.catalog.util.compatibility.BuildPart;
import com.ecm.catalog.util.compatibility.CpuGeneration;
import com.ecm.catalog.util.compatibility.PartSlot;
import com.ecm.catalog.util.compatibility.SpecKeys;
import com.ecm.catalog.util.performance.PerformanceScores;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.function.BiPredicate;
import java.util.function.Function;
import java.util.regex.Pattern;
import java.util.stream.IntStream;

/**
 * The parts worth trying: they meet the minimums, and no cheaper part does everything they do. A slot the customer decided
 * on holds that one part, whether or not it meets the minimum.
 */
final class PartPool {

    private static final String DESKTOP = "desktop";
    private static final String M2 = "M.2";
    private static final int MAX_KITS = 2;
    private static final int MAX_MODULES = 4;
    // A drive sold as 500GB counts as 512GB
    private static final double CAPACITY_TOLERANCE = 0.97;
    private static final Pattern NVIDIA_CHIP = Pattern.compile("^(RTX|GTX|GT|QUADRO|T\\d).*", Pattern.CASE_INSENSITIVE);
    private static final Comparator<PartOffer> CHEAPEST_FIRST = Comparator.comparingLong(PartOffer::price)
            .thenComparing(offer -> String.valueOf(offer.variantId()));

    private final Map<PartSlot, List<PartOffer>> offers = new EnumMap<>(PartSlot.class);
    private final BuildRequirement requirement;
    private final PerformanceScores scores;
    private final BuildScorer scorer;

    PartPool(List<PartOffer> offers, BuildRequirement requirement, PerformanceScores scores) {
        this.requirement = requirement;
        this.scores = scores;
        this.scorer = new BuildScorer(requirement, scores);
        for (PartSlot slot : PartSlot.values()) {
            List<PartOffer> inSlot = offers.stream().filter(offer -> offer.part().slot() == slot).sorted(CHEAPEST_FIRST).toList();
            List<PartOffer> decided = inSlot.stream().filter(PartOffer::fixed).toList();
            this.offers.put(slot, decided.isEmpty() ? inSlot : decided);
        }
    }

    BuildScorer scorer() {
        return scorer;
    }

    /** Cheapest first. */
    List<PartOffer> offers(PartSlot slot) {
        return offers.get(slot);
    }

    List<ScoredPart> cpus() {
        List<ScoredPart> usable = offers(PartSlot.CPU).stream()
                .filter(offer -> offer.fixed() || meetsMinimum(offer))
                .map(scorer::cpu).flatMap(Optional::stream).toList();
        return withoutWorse(usable, cpu -> {
            BuildPart part = cpu.offer().part();
            return Arrays.asList(part.text(SpecKeys.SOCKET), CpuGeneration.ofName(part.name()), part.flag(SpecKeys.INTEGRATED_GRAPHICS),
                    QualityFloor.hungry(part), QualityFloor.Heat.of(part));
        }, (better, worse) -> better.scoresAtLeast(worse) && better.gameScore() >= worse.gameScore() && noMore(better, worse, SpecKeys.TDP));
    }

    /** Holds null, no card, when integrated graphics will do. */
    List<ScoredPart> gpus() {
        List<ScoredPart> usable = offers(PartSlot.GPU).stream()
                .filter(offer -> offer.fixed() || meetsMinimum(offer))
                .map(scorer::gpu).flatMap(Optional::stream).toList();
        List<ScoredPart> cards = new ArrayList<>(withoutWorse(usable,
                gpu -> List.of(QualityFloor.needsNativeCable(gpu), Optional.ofNullable(gpu.offer().part().list(SpecKeys.POWER_CONNECTORS))),
                (better, worse) -> better.scoresAtLeast(worse) && QualityFloor.cardGrade(better) <= QualityFloor.cardGrade(worse)
                        && noMore(better, worse, SpecKeys.TDP) && noMore(better, worse, SpecKeys.GPU_LENGTH)
                        && noMore(better, worse, SpecKeys.RECOMMENDED_PSU)));
        boolean cardDecided = offers(PartSlot.GPU).stream().anyMatch(PartOffer::fixed);
        if (!requirement.needsCard() && !cardDecided) {
            cards.addFirst(null);
        }
        return cards;
    }

    List<ScoredPart> memory() {
        List<ScoredPart> usable = offers(PartSlot.RAM).stream()
                .flatMap(kit -> IntStream.rangeClosed(1, kit.fixed() ? 1 : MAX_KITS)
                        .filter(quantity -> kit.fixed() || usableMemory(kit, quantity))
                        .mapToObj(quantity -> scorer.memory(kit, quantity)))
                .sorted(Comparator.comparingLong(ScoredPart::price)).toList();
        return withoutWorse(usable, kit -> Optional.ofNullable(kit.offer().part().text(SpecKeys.RAM_TYPE)),
                (better, worse) -> better.scoresAtLeast(worse) && modules(better) <= modules(worse));
    }

    List<ScoredPart> drives() {
        List<ScoredPart> usable = offers(PartSlot.SSD).stream().filter(drive -> drive.fixed() || meetsMinimum(drive)).map(scorer::drive).toList();
        return withoutWorse(usable, drive -> M2.equals(drive.offer().part().text(SpecKeys.FORM_FACTOR)), ScoredPart::scoresAtLeast);
    }

    /** Parts the customer decided on that fall short of the minimum, or whose specs do not tell. */
    List<PartSlot> belowMinimum() {
        return offers.values().stream().flatMap(List::stream).filter(offer -> offer.fixed() && !meetsMinimum(offer))
                .map(offer -> offer.part().slot()).toList();
    }

    static int modules(ScoredPart kit) {
        Double perKit = kit.offer().part().number(SpecKeys.KIT_MODULES);
        return perKit == null ? 0 : perKit.intValue() * kit.quantity();
    }

    private boolean meetsMinimum(PartOffer offer) {
        BuildPart part = offer.part();
        return switch (part.slot()) {
            case CPU -> atLeast(part, SpecKeys.CORES, requirement.cores());
            case GPU -> meetsCardMinimum(part);
            case RAM -> atLeast(part, SpecKeys.CAPACITY, requirement.ramGb());
            case SSD -> atLeast(part, SpecKeys.CAPACITY, requirement.ssdGb() * CAPACITY_TOLERANCE);
            default -> true;
        };
    }

    private boolean meetsCardMinimum(BuildPart card) {
        if (!requirement.needsCard()) {
            return true;
        }
        Optional<GpuPerformance> performance = scores.gpu(card);
        String chip = card.text(SpecKeys.GPU_CHIP);
        return performance.isPresent() && atLeast(card, SpecKeys.VRAM, requirement.vramGb())
                && performance.get().getGameScore().doubleValue() >= requirement.minGameScore()
                && (!requirement.videoEncoder() || performance.get().isVideoEncoder())
                && (!requirement.nvidiaOnly() || NVIDIA_CHIP.matcher(chip).matches());
    }

    private boolean usableMemory(PartOffer kit, int quantity) {
        Double capacity = kit.part().number(SpecKeys.CAPACITY);
        Double modules = kit.part().number(SpecKeys.KIT_MODULES);
        return DESKTOP.equals(kit.part().text(SpecKeys.RAM_FORM)) && capacity != null && modules != null && kit.stock() >= quantity
                && capacity * quantity >= requirement.ramGb() && modules * quantity <= MAX_MODULES;
    }

    /** Drops a part when a part of the same group that costs no more is at least as good. Expects the cheapest first. */
    private static List<ScoredPart> withoutWorse(List<ScoredPart> parts, Function<ScoredPart, Object> group,
                                                 BiPredicate<ScoredPart, ScoredPart> atLeastAsGood) {
        List<ScoredPart> kept = new ArrayList<>();
        for (ScoredPart part : parts) {
            boolean beaten = !part.offer().fixed() && kept.stream()
                    .anyMatch(other -> group.apply(other).equals(group.apply(part)) && atLeastAsGood.test(other, part));
            if (!beaten) {
                kept.add(part);
            }
        }
        return kept;
    }

    private static boolean atLeast(BuildPart part, String key, double minimum) {
        Double value = part.number(key);
        return value != null && value >= minimum;
    }

    private static boolean noMore(ScoredPart better, ScoredPart worse, String key) {
        Double mine = better.offer().part().number(key);
        Double other = worse.offer().part().number(key);
        return mine == null ? other == null : other != null && mine <= other;
    }
}
