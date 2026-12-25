package com.ecm.catalog.util.compatibility;

import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;

import static com.ecm.catalog.util.compatibility.CpuGeneration.*;

/**
 * Which CPU generations a mainboard chipset runs. The same socket is not enough: an H410 board takes the socket of an
 * 11th generation Core but never boots it. A pair missing here is unknown, not unsupported.
 */
public final class ChipsetSupport {

    public enum Level {
        READY,
        /** Works once the BIOS is new enough; a board that has been in stock for long may not be. */
        BIOS_UPDATE,
        UNSUPPORTED,
        /** The makers' pages disagree or only some boards of the chipset work. */
        UNCLEAR
    }

    public record Support(Level level, String source) {
    }

    private static final String INTEL_LGA1200 = "https://www.intel.com/content/www/us/en/support/articles/000058324.html";
    private static final String INTEL_LGA1700 = "https://www.intel.com/content/www/us/en/support/articles/000092294/processors.html";
    private static final String INTEL_LGA1851 = "https://www.asrock.com/news/index.asp?ID=5756";
    private static final String AMD_AM4 = "https://www.amd.com/en/products/processors/chipsets/am4.html";
    private static final String AMD_AM5 = "https://www.amd.com/en/products/processors/chipsets/am5.html";

    // Gigabyte sells "V2" boards named H410 or B460 that carry another chipset, so their name does not settle 11th gen support
    private static final List<String> RENAMED_CHIPSETS = List.of("H410", "B460");
    private static final String RENAMED_BOARD_MARK = "V2";

    private static final Map<String, Map<CpuGeneration, Support>> TABLE = new HashMap<>();

    static {
        // LGA1200
        put(INTEL_LGA1200, List.of("H410", "B460"), Map.of(INTEL_10, Level.READY, INTEL_11, Level.UNSUPPORTED));
        put(INTEL_LGA1200, List.of("H470", "Z490"), Map.of(INTEL_10, Level.READY, INTEL_11, Level.BIOS_UPDATE));
        put(INTEL_LGA1200, List.of("H510", "B560", "H570", "Z590"), Map.of(INTEL_10, Level.READY, INTEL_11, Level.READY));
        // LGA1700
        put(INTEL_LGA1700, List.of("H610", "B660", "H670", "Z690", "B760", "H770", "Z790"),
                Map.of(INTEL_12, Level.READY, INTEL_13, Level.BIOS_UPDATE, INTEL_14, Level.BIOS_UPDATE));
        // LGA1851
        put(INTEL_LGA1851, List.of("H810", "B860", "Z890"),
                Map.of(CORE_ULTRA_200, Level.READY, CORE_ULTRA_200_PLUS, Level.BIOS_UPDATE));
        // AM4: AMD only says that newer CPUs may need a BIOS update; the exact rows were not checked against its table,
        // so they lean towards a warning. Sources disagree on 3200G/3400G with A520, B550 and X570.
        put(AMD_AM4, List.of("A520", "B550"), Map.of(RYZEN_3000, Level.READY, RYZEN_3000_G, Level.UNCLEAR,
                RYZEN_4000, Level.BIOS_UPDATE, RYZEN_5000, Level.BIOS_UPDATE));
        put(AMD_AM4, List.of("B450", "X470"), Map.of(RYZEN_3000_G, Level.BIOS_UPDATE, RYZEN_3000, Level.BIOS_UPDATE,
                RYZEN_4000, Level.BIOS_UPDATE, RYZEN_5000, Level.BIOS_UPDATE));
        put(AMD_AM4, List.of("X570", "X570S"), Map.of(RYZEN_3000_G, Level.UNCLEAR, RYZEN_3000, Level.READY,
                RYZEN_4000, Level.BIOS_UPDATE, RYZEN_5000, Level.BIOS_UPDATE));
        // AM5
        put(AMD_AM5, List.of("A620", "B650", "B650E", "X670", "X670E"),
                Map.of(RYZEN_7000, Level.READY, RYZEN_8000, Level.BIOS_UPDATE, RYZEN_9000, Level.BIOS_UPDATE));
        put(AMD_AM5, List.of("B840", "B850", "X870", "X870E"),
                Map.of(RYZEN_7000, Level.READY, RYZEN_8000, Level.READY, RYZEN_9000, Level.READY));
    }

    private ChipsetSupport() {
    }

    public static Optional<Support> of(String chipset, String boardName, CpuGeneration generation) {
        Support support = TABLE.getOrDefault(chipset, Map.of()).get(generation);
        if (support != null && support.level() == Level.UNSUPPORTED && RENAMED_CHIPSETS.contains(chipset)
                && boardName.toUpperCase(Locale.ROOT).contains(RENAMED_BOARD_MARK)) {
            return Optional.of(new Support(Level.UNCLEAR, support.source()));
        }
        return Optional.ofNullable(support);
    }

    private static void put(String source, List<String> chipsets, Map<CpuGeneration, Level> levels) {
        Map<CpuGeneration, Support> row = new HashMap<>();
        levels.forEach((generation, level) -> row.put(generation, new Support(level, source)));
        chipsets.forEach(chipset -> TABLE.put(chipset, row));
    }
}
