package com.ecm.catalog.util.performance;

import java.util.Locale;
import java.util.Optional;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Model of a CPU as {@code cpu_performance} writes it, read from the product name because the shop has no field for it. */
public final class CpuModel {

    private static final Pattern CORE_ULTRA = Pattern.compile("\\bULTRA\\s+(\\d)\\s+(\\d{3}[A-Z]*)(\\s+PLUS\\b)?");
    private static final Pattern CORE_I = Pattern.compile("\\bI([3579])[- ]\\s*(\\d{4,5}[A-Z]*)");
    private static final Pattern RYZEN = Pattern.compile("\\bRYZEN\\s+(\\d)\\s+(\\d{4}(?:X3D2|X3D|[A-Z]*))\\b");
    private static final Pattern PENTIUM = Pattern.compile("\\bPENTIUM\\b.*?\\b(G\\d{4})\\b");

    private CpuModel() {
    }

    /** Empty when the name holds no known model, so the CPU stays without a score instead of taking a wrong one. */
    public static Optional<String> ofName(String productName) {
        String name = productName.toUpperCase(Locale.ROOT);
        Matcher ultra = CORE_ULTRA.matcher(name);
        if (ultra.find()) {
            return Optional.of("Ultra " + ultra.group(1) + " " + ultra.group(2) + (ultra.group(3) == null ? "" : " Plus"));
        }
        Matcher core = CORE_I.matcher(name);
        if (core.find()) {
            return Optional.of("i" + core.group(1) + "-" + core.group(2));
        }
        Matcher ryzen = RYZEN.matcher(name);
        if (ryzen.find()) {
            return Optional.of("Ryzen " + ryzen.group(1) + " " + ryzen.group(2));
        }
        Matcher pentium = PENTIUM.matcher(name);
        return pentium.find() ? Optional.of("Pentium " + pentium.group(1)) : Optional.empty();
    }
}
