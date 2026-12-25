package com.ecm.catalog.util.compatibility;

import java.util.Locale;
import java.util.Optional;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Generation of a CPU, read from its product name because the shop has no field for it. */
public enum CpuGeneration {
    INTEL_10("Intel thế hệ 10"),
    INTEL_11("Intel thế hệ 11"),
    INTEL_12("Intel thế hệ 12"),
    INTEL_13("Intel thế hệ 13"),
    INTEL_14("Intel thế hệ 14"),
    CORE_ULTRA_200("Intel Core Ultra 200"),
    CORE_ULTRA_200_PLUS("Intel Core Ultra 200 Plus"),
    RYZEN_3000("Ryzen 3000"),
    RYZEN_3000_G("Ryzen 3000 G"),
    RYZEN_4000("Ryzen 4000"),
    RYZEN_5000("Ryzen 5000"),
    RYZEN_7000("Ryzen 7000"),
    RYZEN_8000("Ryzen 8000"),
    RYZEN_9000("Ryzen 9000");

    private static final Pattern CORE_ULTRA = Pattern.compile("ULTRA\\s*[3579]\\s*-?\\s*2\\d{2}[A-Z]*(\\s*PLUS)?");
    private static final Pattern CORE_I = Pattern.compile("\\bI[3579]\\s*-?\\s*(1[0-4])\\d{3}");
    // The Pentium Gold G6xxx and Celeron G59xx of socket LGA1200 are 10th generation
    private static final Pattern LGA1200_BUDGET = Pattern.compile("\\bG(6[45]|59)\\d{2}\\b");
    private static final Pattern RYZEN = Pattern.compile("RYZEN\\s*[3579]\\s*-?\\s*([345789])\\d{3}(GE|G)?");

    private final String label;

    CpuGeneration(String label) {
        this.label = label;
    }

    public String label() {
        return label;
    }

    /** Empty when the name does not tell, so the rule answers UNKNOWN instead of guessing. */
    public static Optional<CpuGeneration> ofName(String productName) {
        String name = productName.toUpperCase(Locale.ROOT);
        Matcher ultra = CORE_ULTRA.matcher(name);
        if (ultra.find()) {
            return Optional.of(ultra.group(1) == null ? CORE_ULTRA_200 : CORE_ULTRA_200_PLUS);
        }
        Matcher core = CORE_I.matcher(name);
        if (core.find()) {
            return Optional.of(valueOf("INTEL_" + core.group(1)));
        }
        if (LGA1200_BUDGET.matcher(name).find()) {
            return Optional.of(INTEL_10);
        }
        Matcher ryzen = RYZEN.matcher(name);
        if (ryzen.find()) {
            String series = ryzen.group(1);
            return Optional.of("3".equals(series) && ryzen.group(2) != null ? RYZEN_3000_G : valueOf("RYZEN_" + series + "000"));
        }
        return Optional.empty();
    }
}
