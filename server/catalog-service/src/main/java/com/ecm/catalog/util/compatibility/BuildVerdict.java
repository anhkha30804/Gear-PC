package com.ecm.catalog.util.compatibility;

/** Conclusion for the whole build. Only VERIFIED may be told to a customer as "confirmed compatible". */
public enum BuildVerdict {
    /** Every needed part is chosen and no important rule failed or lacked data. */
    VERIFIED,
    /** The parts chosen so far fit, but a needed part is missing. */
    INCOMPLETE,
    /** Nothing clashes, but an important rule could not be decided. */
    NEEDS_CHECK,
    /** At least two parts do not work together. */
    INCOMPATIBLE
}
