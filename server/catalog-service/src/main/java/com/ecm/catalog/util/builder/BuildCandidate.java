package com.ecm.catalog.util.builder;

import com.ecm.catalog.util.compatibility.BuildPart;
import com.ecm.catalog.util.compatibility.PcBuild;
import com.ecm.catalog.util.compatibility.SpecKeys;
import com.ecm.catalog.util.performance.PcNeed;

import java.util.List;
import java.util.stream.Stream;

/**
 * A complete PC.
 *
 * @param gpu     null when the CPU drives the screen
 * @param balance what the CPU leaves of the score, see {@link BuildScorer#balance}
 */
public record BuildCandidate(ScoredPart cpu, ScoredPart gpu, ScoredPart memory, ScoredPart drive, PartOffer board, Enclosure enclosure,
                             double balance) {

    /** The parts that only have to fit: cooler, case and power supply. */
    record Enclosure(PartOffer cooler, PartOffer pcCase, PartOffer psu) {

        long price() {
            return cooler.price() + pcCase.price() + psu.price();
        }
    }

    /** One line of the parts list. */
    public record Line(PartOffer offer, int quantity) {

        /** The part as the rules see it, with the units of this line. */
        public BuildPart part() {
            return PartFit.units(offer, quantity);
        }
    }

    public List<Line> lines() {
        return Stream.concat(
                Stream.of(cpu, gpu, memory, drive).filter(part -> part != null).map(part -> new Line(part.offer(), part.quantity())),
                Stream.of(board, enclosure.psu(), enclosure.pcCase(), enclosure.cooler()).map(offer -> new Line(offer, 1))).toList();
    }

    public long price() {
        return lines().stream().mapToLong(line -> line.offer().price() * line.quantity()).sum();
    }

    /** 0-100: how well the parts serve these needs. */
    public double score(List<PcNeed> needs) {
        double sum = cpu.value(needs) + (gpu == null ? 0 : gpu.value(needs)) + memory.value(needs) + drive.value(needs);
        return sum * balance;
    }

    public PcBuild build() {
        return new PcBuild(lines().stream().map(Line::part).toList());
    }

    /** Only the CPU, the card and the amount of memory make another build; another case or drive does not. */
    public boolean differsFrom(BuildCandidate other) {
        return !sameModel(cpu, other.cpu) || !sameModel(gpu, other.gpu) || memoryGb() != other.memoryGb();
    }

    public String socket() {
        return cpu.offer().part().text(SpecKeys.SOCKET);
    }

    private double memoryGb() {
        Double perKit = memory.offer().part().number(SpecKeys.CAPACITY);
        return perKit == null ? 0 : perKit * memory.quantity();
    }

    private static boolean sameModel(ScoredPart one, ScoredPart two) {
        return one == null || two == null ? one == two : one.model().equals(two.model());
    }
}
