package com.ecm.catalog.util.compatibility;

import java.util.List;

/**
 * What a rule found. {@code minor} marks an UNKNOWN that is told to the customer without holding back the verdict,
 * because the shop lacks that spec for most products.
 */
public record Finding(CheckStatus status, String message, String suggestion, List<String> missingSpecs, String source, boolean minor) {

    public static Finding ok(String message) {
        return new Finding(CheckStatus.OK, message, null, List.of(), null, false);
    }

    public static Finding warning(String message, String suggestion) {
        return new Finding(CheckStatus.WARNING, message, suggestion, List.of(), null, false);
    }

    public static Finding incompatible(String message, String suggestion) {
        return new Finding(CheckStatus.INCOMPATIBLE, message, suggestion, List.of(), null, false);
    }

    public static Finding unknown(String message, String... missingSpecs) {
        return new Finding(CheckStatus.UNKNOWN, message, null, List.of(missingSpecs), null, false);
    }

    public Finding asMinor() {
        return new Finding(status, message, suggestion, missingSpecs, source, true);
    }

    public Finding from(String source) {
        return new Finding(status, message, suggestion, missingSpecs, source, minor);
    }
}
