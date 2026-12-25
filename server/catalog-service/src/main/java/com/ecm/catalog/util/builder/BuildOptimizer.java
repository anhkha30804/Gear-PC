package com.ecm.catalog.util.builder;

import com.ecm.catalog.util.builder.BuildCandidate.Enclosure;
import com.ecm.catalog.util.compatibility.BuildCheck;
import com.ecm.catalog.util.compatibility.BuildPart;
import com.ecm.catalog.util.compatibility.BuildVerdict;
import com.ecm.catalog.util.compatibility.CompatibilityRule;
import com.ecm.catalog.util.compatibility.PartSlot;
import com.ecm.catalog.util.compatibility.PcBuild;
import com.ecm.catalog.util.compatibility.PowerBudget;
import com.ecm.catalog.util.compatibility.SpecKeys;
import com.ecm.catalog.util.performance.PcNeed;
import com.ecm.catalog.util.performance.PerformanceScores;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

/**
 * Finds the best PC within a budget. Only the CPU, the card, the memory and the drive decide how fast a PC is, so every
 * combination of those is tried; the mainboard, the cooler, the case and the supply are then the cheapest that fit and are
 * good enough. The same offers always give the same build.
 *
 * <p>Holds caches for one request; not safe for use by several threads.
 */
public final class BuildOptimizer {

    // Scores closer than this are equal, and the cheaper build wins
    private static final double SCORE_STEP = 0.01;
    private static final int MIN_M2_SLOTS = 1;

    private record MemoryClass(String type, int modules) {
    }

    private record BoardKey(PartOffer cpu, MemoryClass memory) {
    }

    private record PlatformKey(PartOffer cpu, PartOffer gpu, MemoryClass memory) {
    }

    private record SupplyKey(Double cpuWatts, boolean hungryCpu, QualityFloor.Heat cpuHeat, PartOffer gpu) {
    }

    private record EnclosureKey(String socket, SupplyKey supply, String boardSize) {
    }

    private record Platform(PartOffer board, Enclosure enclosure, long price) {
    }

    private record Ranked(BuildCandidate candidate, long rank, long price) {

        private static final Comparator<Ranked> BEST_FIRST = Comparator.comparingLong(Ranked::rank).reversed().thenComparingLong(Ranked::price);

        /** Compares before a build is put together: most combinations lose, and this runs for each of them. */
        private static boolean beats(long rank, long price, Ranked other) {
            return other == null || rank > other.rank || (rank == other.rank && price < other.price);
        }
    }

    private final BuildRequirement requirement;
    private final PartPool pool;
    private final List<ScoredPart> cpus;
    private final List<ScoredPart> gpus;
    private final List<ScoredPart> memory;
    private final List<ScoredPart> drives;
    private final PartFit fit = new PartFit();
    private final Map<BoardKey, List<PartOffer>> boards = new HashMap<>();
    private final Map<PlatformKey, Optional<Platform>> platforms = new HashMap<>();
    private final Map<PartOffer, QualityFloor.Heat> heats = new HashMap<>();
    private final Map<SupplyKey, List<PartOffer>> supplies = new HashMap<>();
    private final Map<EnclosureKey, Optional<Enclosure>> enclosures = new HashMap<>();

    public BuildOptimizer(List<PartOffer> offers, BuildRequirement requirement, PerformanceScores scores) {
        this.requirement = requirement;
        this.pool = new PartPool(offers, requirement, scores);
        this.cpus = pool.cpus();
        this.gpus = pool.gpus();
        this.memory = pool.memory();
        this.drives = pool.drives();
    }

    public BuildRequirement requirement() {
        return requirement;
    }

    /** Parts the customer decided on that do not reach the minimum of the needs. */
    public List<PartSlot> belowMinimum() {
        return pool.belowMinimum();
    }

    /** The least money that buys a PC for these needs; empty when no amount does, for example when chosen parts clash. */
    public Optional<Long> minimumBudget() {
        return find(BuildGoal.cheapest(requirement.mainNeeds())).map(BuildCandidate::price);
    }

    Optional<BuildCandidate> find(BuildGoal goal) {
        // 1. Best build of every CPU and card, so a build the final check turns down has others behind it
        List<Ranked> found = new ArrayList<>();
        for (ScoredPart cpu : cpus) {
            for (ScoredPart gpu : gpus) {
                Ranked best = bestOfPair(cpu, gpu, goal);
                if (best != null) {
                    found.add(best);
                }
            }
        }

        // 2. Check the whole build again with every rule, best first
        return found.stream().sorted(Ranked.BEST_FIRST).map(Ranked::candidate).filter(BuildOptimizer::passesEveryRule).findFirst();
    }

    private Ranked bestOfPair(ScoredPart cpu, ScoredPart gpu, BuildGoal goal) {
        if (gpu == null && !Boolean.TRUE.equals(cpu.offer().part().flag(SpecKeys.INTEGRATED_GRAPHICS))) {
            return null;
        }
        double balance = pool.scorer().balance(cpu, gpu);
        long pairPrice = cpu.price() + (gpu == null ? 0 : gpu.price());
        if (balance == 0 || pairPrice > goal.budget()) {
            return null;
        }
        double pairValue = cpu.value(goal.needs()) + (gpu == null ? 0 : gpu.value(goal.needs()));
        Ranked best = null;
        for (ScoredPart kit : memory) {
            if (pairPrice + kit.price() > goal.budget()) {
                continue;
            }
            Platform platform = platform(cpu, gpu, kit);
            if (platform == null) {
                continue;
            }
            double value = pairValue + kit.value(goal.needs());
            for (ScoredPart drive : drives) {
                long price = pairPrice + platform.price() + kit.price() + drive.price();
                if (price > goal.budget()) {
                    continue;
                }
                long rank = goal.cheapest() ? -price : Math.round((value + drive.value(goal.needs())) * balance / SCORE_STEP);
                if (!Ranked.beats(rank, price, best)) {
                    continue;
                }
                BuildCandidate candidate = new BuildCandidate(cpu, gpu, kit, drive, platform.board(), platform.enclosure(), balance);
                if (goal.accepted().test(candidate)) {
                    best = new Ranked(candidate, rank, price);
                }
            }
        }
        return best;
    }

    /** Null when nothing fits these parts. */
    private Platform platform(ScoredPart cpu, ScoredPart gpu, ScoredPart kit) {
        PlatformKey key = new PlatformKey(cpu.offer(), gpu == null ? null : gpu.offer(), memoryClass(kit));
        Optional<Platform> known = platforms.get(key);
        if (known == null) {
            known = cheapestPlatform(cpu, gpu, kit);
            platforms.put(key, known);
        }
        return known.orElse(null);
    }

    private Optional<Platform> cheapestPlatform(ScoredPart cpu, ScoredPart gpu, ScoredPart kit) {
        return boards.computeIfAbsent(new BoardKey(cpu.offer(), memoryClass(kit)), ignored -> cheapestBoards(cpu.offer(), kit)).stream()
                .flatMap(board -> enclosure(cpu.offer(), gpu, board).stream()
                        .map(enclosure -> new Platform(board, enclosure, board.price() + enclosure.price())))
                .min(Comparator.comparingLong(Platform::price));
    }

    /** The cheapest board of each size, because a small board may fit a cheaper case. */
    private List<PartOffer> cheapestBoards(PartOffer cpu, ScoredPart kit) {
        boolean hungry = QualityFloor.hungry(cpu.part());
        BuildPart kits = PartFit.units(kit.offer(), kit.quantity());
        Map<String, PartOffer> bySize = new LinkedHashMap<>();
        for (PartOffer board : pool.offers(PartSlot.MAINBOARD)) {
            String size = board.part().text(SpecKeys.FORM_FACTOR);
            if (bySize.containsKey(size) || !(board.fixed() || (QualityFloor.board(board.part(), hungry) && takesM2Drive(board)))) {
                continue;
            }
            boolean fits = fit.pair(cpu, board, CompatibilityRule.CPU_MOBO_SOCKET, CompatibilityRule.CPU_MOBO_CHIPSET, CompatibilityRule.MOBO_BIOS,
                    CompatibilityRule.CPU_RAM_TYPE)
                    && PartFit.accepts(new PcBuild(List.of(board.part(), kits)), board.fixed() || kit.offer().fixed(),
                    CompatibilityRule.RAM_MOBO_TYPE, CompatibilityRule.RAM_MOBO_SLOTS);
            if (fits) {
                bySize.put(size, board);
            }
        }
        return List.copyOf(bySize.values());
    }

    // Asked of every board, also next to a SATA drive: nearly all have a slot, and the customer can add a drive later
    private static boolean takesM2Drive(PartOffer board) {
        Double slots = board.part().number(SpecKeys.M2_SLOTS);
        return slots != null && slots >= MIN_M2_SLOTS;
    }

    private Optional<Enclosure> enclosure(PartOffer cpu, ScoredPart gpu, PartOffer board) {
        BuildPart part = cpu.part();
        SupplyKey supply = new SupplyKey(part.number(SpecKeys.TDP), QualityFloor.hungry(part), heat(cpu),
                gpu == null ? null : gpu.offer());
        EnclosureKey key = new EnclosureKey(part.text(SpecKeys.SOCKET), supply, board.part().text(SpecKeys.FORM_FACTOR));
        Optional<Enclosure> known = enclosures.get(key);
        if (known == null) {
            List<PartOffer> psus = supplies.computeIfAbsent(supply, ignored -> supplies(cpu, gpu));
            known = Optional.ofNullable(cheapestEnclosure(cpu, gpu == null ? null : gpu.offer(), board, psus));
            enclosures.put(key, known);
        }
        return known;
    }

    // Read from the product name, which is too slow to repeat for every combination
    private QualityFloor.Heat heat(PartOffer cpu) {
        return heats.computeIfAbsent(cpu, offer -> QualityFloor.Heat.of(offer.part()));
    }

    private List<PartOffer> supplies(PartOffer cpu, ScoredPart gpu) {
        List<BuildPart> powered = gpu == null ? List.of(cpu.part()) : List.of(cpu.part(), gpu.offer().part());
        PowerBudget power = PowerBudget.of(new PcBuild(powered));
        boolean hungry = QualityFloor.hungry(cpu.part());
        return pool.offers(PartSlot.PSU).stream()
                .filter(psu -> psu.fixed() || QualityFloor.supply(psu.part(), power, hungry, heat(cpu), gpu))
                .filter(psu -> gpu == null || fit.pair(gpu.offer(), psu, CompatibilityRule.GPU_PSU_CONNECTOR))
                .toList();
    }

    /** All lists are cheapest first, so each loop stops once nothing cheaper can follow. */
    private Enclosure cheapestEnclosure(PartOffer cpu, PartOffer gpu, PartOffer board, List<PartOffer> psus) {
        if (psus.isEmpty()) {
            return null;
        }
        long cheapestPsu = psus.getFirst().price();
        Enclosure best = null;
        long limit = Long.MAX_VALUE;
        for (PartOffer cooler : pool.offers(PartSlot.COOLER)) {
            if (cooler.price() + cheapestPsu >= limit) {
                break;
            }
            if (!(cooler.fixed() || QualityFloor.cooler(cooler.part(), heat(cpu)))
                    || !fit.pair(cpu, cooler, CompatibilityRule.COOLER_CPU_SOCKET, CompatibilityRule.COOLER_TDP)) {
                continue;
            }
            for (PartOffer pcCase : pool.offers(PartSlot.CASE)) {
                if (cooler.price() + pcCase.price() + cheapestPsu >= limit) {
                    break;
                }
                if (!caseFits(pcCase, board, gpu, cooler)) {
                    continue;
                }
                Optional<PartOffer> psu = psus.stream()
                        .filter(supply -> fit.pair(supply, pcCase, CompatibilityRule.PSU_CASE_FORM, CompatibilityRule.PSU_CASE_LENGTH)).findFirst();
                if (psu.isPresent() && cooler.price() + pcCase.price() + psu.get().price() < limit) {
                    best = new Enclosure(cooler, pcCase, psu.get());
                    limit = best.price();
                }
            }
        }
        return best;
    }

    private boolean caseFits(PartOffer pcCase, PartOffer board, PartOffer gpu, PartOffer cooler) {
        // A case that comes with a supply would make the customer pay for two
        if (!pcCase.fixed() && Boolean.TRUE.equals(pcCase.part().flag(SpecKeys.PSU_INCLUDED))) {
            return false;
        }
        return fit.pair(board, pcCase, CompatibilityRule.MOBO_CASE_SIZE)
                && fit.pair(cooler, pcCase, CompatibilityRule.COOLER_CASE_HEIGHT, CompatibilityRule.COOLER_CASE_RADIATOR)
                && (gpu == null || (fit.pair(gpu, pcCase, CompatibilityRule.GPU_CASE_LENGTH)
                && (cooler.part().number(SpecKeys.RADIATOR) == null
                || PartFit.accepts(List.of(gpu, cooler, pcCase), CompatibilityRule.GPU_RADIATOR_SPACE))));
    }

    private static boolean passesEveryRule(BuildCandidate candidate) {
        boolean customersParts = candidate.lines().stream().anyMatch(line -> line.offer().fixed());
        BuildCheck check = BuildCheck.of(candidate.build());
        return (customersParts ? check.verdict() != BuildVerdict.INCOMPATIBLE : check.verdict() == BuildVerdict.VERIFIED)
                && check.results().stream().allMatch(result -> PartFit.accepts(result.rule(), result.finding(), customersParts));
    }

    private static MemoryClass memoryClass(ScoredPart kit) {
        return new MemoryClass(kit.offer().part().text(SpecKeys.RAM_TYPE), PartPool.modules(kit));
    }
}
