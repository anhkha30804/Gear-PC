package com.ecm.catalog.dto.request;

import com.ecm.catalog.util.builder.Resolution;
import com.ecm.catalog.util.builder.GpuMaker;
import com.ecm.catalog.util.compatibility.PartSlot;
import com.ecm.catalog.util.performance.PcNeed;
import com.fasterxml.jackson.annotation.JsonIgnore;
import jakarta.validation.Valid;
import jakarta.validation.constraints.AssertTrue;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Positive;
import jakarta.validation.constraints.Size;

import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * What the customer wants from a PC.
 *
 * @param budget         VND for the parts of the PC only, without a screen, accessories or software
 * @param mainNeeds      decide where the money goes; when the customer does not say which one matters most, send all of them here
 * @param secondaryNeeds only have to run
 * @param resolution     for demanding games; 1080p when left out
 * @param heavyAi        true for large models, which need more video memory; false when left out
 * @param chosenParts    variants the customer insists on, by slot
 * @param ownedParts     parts the customer has already, by slot; they cost nothing
 * @param brands         brand id the part of a slot must have
 * @param minRamGb       RAM the customer asked for, in total; the needs may ask for more
 * @param minSsdGb       the same for the drive
 * @param gpuMaker       whose chip the graphics card must have, whatever the brand of the card
 */
public record BuildSuggestionRequest(
        @NotNull @Positive Long budget,
        @NotEmpty @Size(max = 11) List<@NotNull PcNeed> mainNeeds,
        @Size(max = 11) List<@NotNull PcNeed> secondaryNeeds,
        Resolution resolution,
        Boolean heavyAi,
        @Size(max = 8) Map<PartSlot, @NotNull UUID> chosenParts,
        @Size(max = 8) Map<PartSlot, @NotNull @Valid OwnedPart> ownedParts,
        @Size(max = 8) Map<PartSlot, @NotNull UUID> brands,
        @Positive Integer minRamGb,
        @Positive Integer minSsdGb,
        GpuMaker gpuMaker
) {

    /** A product of the shop, or anything else with its name and the specs the customer knows, under the keys the catalog uses. */
    public record OwnedPart(UUID variantId, @Size(max = 200) String name, @Size(max = 30) Map<String, Object> specifications) {

        // Kept with the build, so nobody may fill the database through it
        private static final int MAX_SPECIFICATIONS_LENGTH = 4_000;

        @JsonIgnore
        @AssertTrue(message = "The specifications are too long")
        public boolean isShort() {
            return specifications == null || specifications.toString().length() <= MAX_SPECIFICATIONS_LENGTH;
        }

        @JsonIgnore
        @AssertTrue(message = "Send either variantId or name")
        public boolean isIdentified() {
            return (variantId == null) != (name == null || name.isBlank());
        }
    }

    public BuildSuggestionRequest {
        secondaryNeeds = secondaryNeeds == null ? List.of() : secondaryNeeds;
        resolution = resolution == null ? Resolution.FHD : resolution;
        heavyAi = Boolean.TRUE.equals(heavyAi);
        chosenParts = chosenParts == null ? Map.of() : chosenParts;
        ownedParts = ownedParts == null ? Map.of() : ownedParts;
        brands = brands == null ? Map.of() : brands;
    }

    @JsonIgnore
    @AssertTrue(message = "A slot cannot hold both a chosen and an owned part")
    public boolean isOnePartPerSlot() {
        return Collections.disjoint(chosenParts.keySet(), ownedParts.keySet());
    }

    @JsonIgnore
    @AssertTrue(message = "The builder does not add hard drives")
    public boolean isWithoutHardDrive() {
        return !chosenParts.containsKey(PartSlot.HDD) && !ownedParts.containsKey(PartSlot.HDD);
    }
}
