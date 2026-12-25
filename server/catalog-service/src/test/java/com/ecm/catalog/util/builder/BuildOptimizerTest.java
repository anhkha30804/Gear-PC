package com.ecm.catalog.util.builder;

import com.ecm.catalog.util.builder.BuildProposal.Kind;
import com.ecm.catalog.util.builder.PartOffer.Use;
import com.ecm.catalog.util.compatibility.BuildCheck;
import com.ecm.catalog.util.compatibility.BuildVerdict;
import com.ecm.catalog.util.compatibility.PartSlot;
import com.ecm.catalog.util.performance.PcNeed;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import static com.ecm.catalog.util.builder.TestParts.I5;
import static com.ecm.catalog.util.builder.TestParts.I5_GRAPHICS;
import static com.ecm.catalog.util.builder.TestParts.RTX_3060;
import static com.ecm.catalog.util.builder.TestParts.RTX_5060;
import static com.ecm.catalog.util.builder.TestParts.RTX_5090;
import static com.ecm.catalog.util.builder.TestParts.RYZEN;
import static com.ecm.catalog.util.builder.TestParts.SCORES;
import static com.ecm.catalog.util.builder.TestParts.shop;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class BuildOptimizerTest {

    private static final long PLENTY = 1_000_000;

    @Test
    void takesTheHighestScoreWithinTheBudget() {
        BuildCandidate build = best(shop(), 20_000, PcNeed.GAMING_AAA).orElseThrow();

        assertEquals(RTX_5060, name(build, PartSlot.GPU));
        assertEquals(I5, name(build, PartSlot.CPU));
        assertTrue(build.price() <= 20_000);
        assertEquals(BuildVerdict.VERIFIED, BuildCheck.of(build.build()).verdict());
    }

    @Test
    void neverSpendsMoreThanTheBudgetAndNeedsExactlyTheMinimum() {
        long minimum = optimizer(shop(), PcNeed.GAMING_AAA).minimumBudget().orElseThrow();

        assertEquals(minimum, best(shop(), minimum, PcNeed.GAMING_AAA).orElseThrow().price());
        assertTrue(best(shop(), minimum - 1, PcNeed.GAMING_AAA).isEmpty());
    }

    @Test
    void agreesWithTryingEveryCombinationOfTheShop() {
        for (PcNeed need : List.of(PcNeed.GAMING_AAA, PcNeed.GAMING_ESPORTS, PcNeed.CODING, PcNeed.CAD)) {
            for (long budget = 12_000; budget <= 40_000; budget += 2_000) {
                assertEquals(bruteForce(shop(), budget, need), best(shop(), budget, need).map(build -> hundredths(build, need)),
                        need + " with " + budget);
            }
        }
    }

    @Test
    void leavesOutTheCardWhenTheCpuDrivesTheScreen() {
        BuildCandidate build = best(shop(), 15_000, PcNeed.OFFICE).orElseThrow();

        assertTrue(names(build, PartSlot.GPU).isEmpty());
        assertEquals(I5_GRAPHICS, name(build, PartSlot.CPU));
    }

    @Test
    void aStrongCardGetsACpuThatKeepsUpAndASupplyWithItsOwnCable() {
        BuildCandidate build = best(shop(), PLENTY, PcNeed.GAMING_AAA).orElseThrow();

        assertEquals(RTX_5090, name(build, PartSlot.GPU));
        assertEquals(RYZEN, name(build, PartSlot.CPU));
        assertEquals("Gold 1200W", name(build, PartSlot.PSU));
        assertEquals("Large case", name(build, PartSlot.CASE));
    }

    @Test
    void missingDataIsNeverTakenForAFit() {
        assertTrue(best(TestParts.without("B760 DDR4", "m2_slots"), 20_000, PcNeed.GAMING_AAA).isEmpty());
        assertFalse(names(best(TestParts.without(RTX_5060, "gpu_length_mm"), 20_000, PcNeed.GAMING_AAA).orElseThrow(), PartSlot.GPU)
                .contains(RTX_5060));
    }

    @Test
    void anOwnedPartIsFreeAndKeptEvenBelowTheMinimum() {
        List<PartOffer> offers = shop();
        offers.add(TestParts.offer(PartSlot.GPU, "Old card", 0, Map.of("gpu_chip", "RX 6500 XT", "vram_gb", 4, "tdp_watts", 107,
                "gpu_length_mm", 200, "power_connectors", List.of("1x6-pin")), 1, Use.OWNED));
        BuildOptimizer optimizer = optimizer(offers, PcNeed.GAMING_AAA);
        BuildCandidate build = optimizer.find(BuildGoal.bestFor(List.of(PcNeed.GAMING_AAA), 15_000)).orElseThrow();

        assertEquals("Old card", name(build, PartSlot.GPU));
        assertEquals(List.of(PartSlot.GPU), optimizer.belowMinimum());
        assertEquals(build.lines().stream().filter(line -> line.offer().use() != Use.OWNED)
                .mapToLong(line -> line.offer().price() * line.quantity()).sum(), build.price());
    }

    @Test
    void aVeryHotCpuIsLeftOutWithoutARadiatorUnlessTheCustomerChoseTheCooler() {
        assertTrue(best(onlyVeryHotCpu(Use.OPTIONAL), PLENTY, PcNeed.CODING).isEmpty());

        BuildCandidate build = best(onlyVeryHotCpu(Use.CHOSEN), PLENTY, PcNeed.CODING).orElseThrow();
        assertEquals("Tower cooler", name(build, PartSlot.COOLER));
        assertEquals("Gold 1200W", name(build, PartSlot.PSU));
    }

    private static List<PartOffer> onlyVeryHotCpu(Use cooler) {
        List<PartOffer> offers = TestParts.with(cooler, "Tower cooler");
        PartOffer similar = TestParts.named(offers, I5_GRAPHICS);
        offers.removeIf(offer -> offer.part().slot() == PartSlot.CPU);
        offers.add(TestParts.part(PartSlot.CPU, "CPU Intel Core i7-14700K", 10_000, similar.part().specifications()));
        return offers;
    }

    @Test
    void aChosenPartIsPaidForAndNeverReplaced() {
        BuildCandidate build = best(TestParts.with(Use.CHOSEN, RTX_3060), 40_000, PcNeed.GAMING_AAA).orElseThrow();

        assertEquals(RTX_3060, name(build, PartSlot.GPU));
        assertTrue(build.lines().stream().anyMatch(line -> line.offer().fixed() && line.offer().price() == 7_000));
    }

    @Test
    void chosenPartsThatClashHaveNoPriceAtAll() {
        List<PartOffer> offers = TestParts.with(Use.CHOSEN, RYZEN);
        PartOffer board = TestParts.named(offers, "B760 DDR4");
        offers.set(offers.indexOf(board), new PartOffer(board.part(), board.variantId(), board.productId(), board.price(), 10, Use.CHOSEN));

        assertTrue(optimizer(offers, PcNeed.OFFICE).minimumBudget().isEmpty());
    }

    @Test
    void aSecondKitNeedsStock() {
        List<PartOffer> offers = shop();
        PartOffer kit = TestParts.named(offers, "DDR4 16GB");
        offers.set(offers.indexOf(kit), TestParts.offer(PartSlot.RAM, "DDR4 16GB", 1500, kit.part().specifications(), 1, Use.OPTIONAL));

        assertEquals(1, best(offers, 22_000, PcNeed.GAMING_AAA).orElseThrow().memory().quantity());
        assertEquals(2, best(shop(), 22_000, PcNeed.GAMING_AAA).orElseThrow().memory().quantity());
    }

    @Test
    void otherBuildsAreRealTradeOffs() {
        BuildOptimizer optimizer = optimizer(shop(), PcNeed.GAMING_AAA);
        List<BuildProposal> proposals = BuildProposals.of(optimizer, 32_000);

        assertEquals(Kind.RECOMMENDED, proposals.getFirst().kind());
        assertTrue(proposals.size() > 1);
        for (int i = 0; i < proposals.size(); i++) {
            assertTrue(proposals.get(i).build().price() <= 32_000);
            for (int j = 0; j < i; j++) {
                assertTrue(proposals.get(i).build().differsFrom(proposals.get(j).build()));
            }
        }
        assertEquals(List.of(), BuildProposals.of(optimizer, 5_000));
    }

    private static BuildOptimizer optimizer(List<PartOffer> offers, PcNeed need) {
        return new BuildOptimizer(offers, BuildRequirement.of(List.of(need), List.of(), Resolution.FHD, false), SCORES);
    }

    private static Optional<BuildCandidate> best(List<PartOffer> offers, long budget, PcNeed need) {
        return optimizer(offers, need).find(BuildGoal.bestFor(List.of(need), budget));
    }

    /** Tries everything without any shortcut. Memory comes as one or two kits. */
    private static Optional<Long> bruteForce(List<PartOffer> offers, long budget, PcNeed need) {
        BuildRequirement requirement = BuildRequirement.of(List.of(need), List.of(), Resolution.FHD, false);
        BuildScorer scorer = new BuildScorer(requirement, SCORES);
        List<PartOffer> cards = new ArrayList<>(in(offers, PartSlot.GPU));
        cards.removeIf(card -> card.part().number("vram_gb") < requirement.vramGb());
        if (!requirement.needsCard()) {
            cards.add(null);
        }
        Long best = null;
        for (PartOffer cpu : in(offers, PartSlot.CPU)) for (PartOffer card : cards) for (PartOffer board : in(offers, PartSlot.MAINBOARD))
            for (PartOffer kit : in(offers, PartSlot.RAM)) for (int kits = 1; kits <= 2; kits++) for (PartOffer psu : in(offers, PartSlot.PSU))
                for (PartOffer pcCase : in(offers, PartSlot.CASE)) {
                    ScoredPart scoredCpu = scorer.cpu(cpu).orElseThrow();
                    ScoredPart scoredCard = card == null ? null : scorer.gpu(card).orElseThrow();
                    BuildCandidate build = new BuildCandidate(scoredCpu, scoredCard, scorer.memory(kit, kits),
                            scorer.drive(in(offers, PartSlot.SSD).getFirst()), board,
                            new BuildCandidate.Enclosure(in(offers, PartSlot.COOLER).getFirst(), pcCase, psu), scorer.balance(scoredCpu, scoredCard));
                    BuildCheck check = BuildCheck.of(build.build());
                    boolean usable = build.balance() > 0 && build.price() <= budget && check.verdict() == BuildVerdict.VERIFIED
                            && cpu.part().number("cores") >= requirement.cores() && kit.part().number("capacity_gb") * kits >= requirement.ramGb()
                            && QualityFloor.supply(psu.part(), check.power(), QualityFloor.hungry(cpu.part()),
                            QualityFloor.Heat.of(cpu.part()), scoredCard);
                    if (usable && (best == null || hundredths(build, need) > best)) {
                        best = hundredths(build, need);
                    }
                }
        return Optional.ofNullable(best);
    }

    private static long hundredths(BuildCandidate build, PcNeed need) {
        return Math.round(build.score(List.of(need)) * 100);
    }

    private static List<PartOffer> in(List<PartOffer> offers, PartSlot slot) {
        return offers.stream().filter(offer -> offer.part().slot() == slot).toList();
    }

    private static String name(BuildCandidate build, PartSlot slot) {
        return names(build, slot).getFirst();
    }

    private static List<String> names(BuildCandidate build, PartSlot slot) {
        return build.lines().stream().map(line -> line.offer().part()).filter(part -> part.slot() == slot).map(part -> part.name()).toList();
    }
}
