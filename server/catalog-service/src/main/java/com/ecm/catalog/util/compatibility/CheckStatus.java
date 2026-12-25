package com.ecm.catalog.util.compatibility;

/** Result of one rule. UNKNOWN means the shop lacks a spec, and is never treated as a match. From best to worst. */
public enum CheckStatus {
    OK,
    WARNING,
    UNKNOWN,
    INCOMPATIBLE
}
