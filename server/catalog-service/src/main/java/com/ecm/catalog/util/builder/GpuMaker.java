package com.ecm.catalog.util.builder;

import java.util.regex.Pattern;

/** Who makes the chip of a graphics card. The brand of the card is who builds the card around it, such as ASUS or Sapphire. */
public enum GpuMaker {
    AMD("^(RX|RADEON).*"),
    NVIDIA("^(RTX|GTX|GT|QUADRO|T\\d).*"),
    INTEL("^ARC.*");

    private final Pattern chips;

    GpuMaker(String chips) {
        this.chips = Pattern.compile(chips, Pattern.CASE_INSENSITIVE);
    }

    public boolean makes(String chip) {
        return chip != null && chips.matcher(chip).matches();
    }
}
