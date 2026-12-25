package com.ecm.catalog.helper;

import com.ecm.catalog.dto.request.EditBuildRequest.PartChange;
import com.ecm.catalog.entity.PcBuildItem;
import com.ecm.catalog.exception.CatalogErrorCode;
import com.ecm.catalog.repository.PcBuildItemRepository;
import com.ecm.catalog.util.builder.BuildCandidate;
import com.ecm.catalog.util.builder.PartOffer;
import com.ecm.catalog.util.compatibility.BuildPart;
import com.ecm.catalog.util.compatibility.PartSlot;
import com.ecm.common.exception.BusinessException;
import com.ecm.common.exception.CommonErrorCode;
import com.ecm.common.exception.ResourceNotFoundException;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.anyCollection;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class BuildPartsEditorTest {

    private static final UUID VERSION = UUID.randomUUID();

    private final List<PcBuildItem> items = new ArrayList<>();
    private final Map<UUID, PartOffer> onSale = new HashMap<>();
    private BuildPartsEditor editor;

    @BeforeEach
    void setUp() {
        PcBuildItemRepository itemRepository = mock(PcBuildItemRepository.class);
        PartOfferLoader loader = mock(PartOfferLoader.class);
        when(itemRepository.findByVersionIdIn(anyCollection())).thenReturn(items);
        when(loader.onSale(anyCollection())).thenReturn(onSale);
        editor = new BuildPartsEditor(itemRepository, loader);
    }

    @Test
    void keepsTheOtherPartsAtTodaysPrice() {
        UUID cpu = sell(PartSlot.CPU, 3_500, 5);
        keep(PartSlot.CPU, cpu, 3_000, PartOffer.Use.OPTIONAL);
        keep(PartSlot.GPU, sell(PartSlot.GPU, 7_000, 5), 7_000, PartOffer.Use.OPTIONAL);
        UUID newCard = sell(PartSlot.GPU, 9_000, 1);

        Map<PartSlot, PartOffer> offers = offers(editor.edit(VERSION, Map.of(PartSlot.GPU, new PartChange(newCard, null)), Set.of()));

        assertEquals(3_500, offers.get(PartSlot.CPU).price());
        assertEquals(PartOffer.Use.OPTIONAL, offers.get(PartSlot.CPU).use());
        assertEquals(newCard, offers.get(PartSlot.GPU).variantId());
        assertEquals(PartOffer.Use.CHOSEN, offers.get(PartSlot.GPU).use());
    }

    @Test
    void anOwnedPartStaysFreeAndNeedsNoStock() {
        keep(PartSlot.GPU, null, 0, PartOffer.Use.OWNED);
        keep(PartSlot.CPU, UUID.randomUUID(), 0, PartOffer.Use.OWNED);

        assertEquals(0, editor.edit(VERSION, Map.of(), Set.of()).stream().mapToLong(line -> line.offer().price()).sum());
    }

    @Test
    void refusesWhatCannotBeBought() {
        UUID kit = sell(PartSlot.RAM, 1_500, 1);

        assertEquals(CatalogErrorCode.BUILD_PART_OUT_OF_STOCK, codeOf(PartSlot.RAM, new PartChange(kit, 2)));
        assertThrows(ResourceNotFoundException.class,
                () -> editor.edit(VERSION, Map.of(PartSlot.RAM, new PartChange(UUID.randomUUID(), 1)), Set.of()));

        keep(PartSlot.CASE, UUID.randomUUID(), 600, PartOffer.Use.OPTIONAL);
        assertEquals(CatalogErrorCode.BUILD_PART_OUT_OF_STOCK, codeOf(PartSlot.RAM, new PartChange(kit, 1)));
    }

    @Test
    void refusesAPartInTheWrongPlaceOrTooManyOfIt() {
        UUID cpu = sell(PartSlot.CPU, 3_000, 5);

        assertEquals(CatalogErrorCode.BUILD_SLOT_MISMATCH, codeOf(PartSlot.GPU, new PartChange(cpu, 1)));
        assertEquals(CommonErrorCode.VALIDATION_ERROR, codeOf(PartSlot.CPU, new PartChange(cpu, 2)));
        assertEquals(CommonErrorCode.VALIDATION_ERROR,
                assertThrows(BusinessException.class, () -> editor.edit(VERSION, Map.of(), Set.of(PartSlot.HDD))).getErrorCode());
    }

    private Object codeOf(PartSlot slot, PartChange change) {
        return assertThrows(BusinessException.class, () -> editor.edit(VERSION, Map.of(slot, change), Set.of())).getErrorCode();
    }

    private static Map<PartSlot, PartOffer> offers(List<BuildCandidate.Line> lines) {
        Map<PartSlot, PartOffer> offers = new HashMap<>();
        lines.forEach(line -> offers.put(line.offer().part().slot(), line.offer()));
        return offers;
    }

    private UUID sell(PartSlot slot, long price, int stock) {
        UUID variantId = UUID.randomUUID();
        onSale.put(variantId, new PartOffer(new BuildPart(slot, slot.name(), Map.of(), 1), variantId, UUID.randomUUID(), price, stock,
                PartOffer.Use.OPTIONAL));
        return variantId;
    }

    private void keep(PartSlot slot, UUID variantId, long price, PartOffer.Use use) {
        items.add(PcBuildItem.builder().slot(slot).variantId(variantId).name(slot.name()).specifications(Map.of()).quantity(1).unitPrice(price)
                .use(use).build());
    }
}
