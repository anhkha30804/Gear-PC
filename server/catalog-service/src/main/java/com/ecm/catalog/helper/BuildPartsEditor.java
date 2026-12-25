package com.ecm.catalog.helper;

import com.ecm.catalog.dto.request.EditBuildRequest;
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
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;

import java.util.EnumMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.function.Function;
import java.util.stream.Collectors;

/** Works out the parts of a version made by hand from an older one, at today's prices and stock. */
@Component
@RequiredArgsConstructor
public class BuildPartsEditor {

    private final PcBuildItemRepository itemRepository;
    private final PartOfferLoader partOfferLoader;

    public List<BuildCandidate.Line> edit(UUID versionId, Map<PartSlot, EditBuildRequest.PartChange> changes, Set<PartSlot> removedSlots) {
        // 1. The parts that stay
        Map<PartSlot, PcBuildItem> kept = itemRepository.findByVersionIdIn(List.of(versionId)).stream()
                .collect(Collectors.toMap(PcBuildItem::getSlot, Function.identity()));
        for (PartSlot slot : removedSlots) {
            if (kept.remove(slot) == null) {
                throw new BusinessException(CommonErrorCode.VALIDATION_ERROR, "The build has no " + slot);
            }
        }
        kept.keySet().removeAll(changes.keySet());

        // 2. What the shop sells now, for the parts that stay and the new ones
        Set<UUID> variantIds = new HashSet<>();
        kept.values().stream().filter(item -> !item.owned()).forEach(item -> variantIds.add(item.getVariantId()));
        changes.values().forEach(change -> variantIds.add(change.variantId()));
        Map<UUID, PartOffer> onSale = partOfferLoader.onSale(variantIds);

        // 3. One line per slot
        Map<PartSlot, BuildCandidate.Line> lines = new EnumMap<>(PartSlot.class);
        kept.forEach((slot, item) -> lines.put(slot, item.owned() ? owned(item)
                : line(onSale.get(item.getVariantId()), item.getName(), item.getQuantity(), item.getUse())));
        changes.forEach((slot, change) -> lines.put(slot, changed(slot, change, onSale.get(change.variantId()))));
        return List.copyOf(lines.values());
    }

    private static BuildCandidate.Line changed(PartSlot slot, EditBuildRequest.PartChange change, PartOffer offer) {
        if (offer == null) {
            throw new ResourceNotFoundException("ProductVariant", change.variantId());
        }
        if (offer.part().slot() != slot) {
            throw new BusinessException(CatalogErrorCode.BUILD_SLOT_MISMATCH, "%s is not a %s".formatted(offer.part().name(), slot));
        }
        if (change.quantity() > 1 && !slot.repeatable()) {
            throw new BusinessException(CommonErrorCode.VALIDATION_ERROR, "A build holds only one " + slot);
        }
        return line(offer, offer.part().name(), change.quantity(), PartOffer.Use.CHOSEN);
    }

    private static BuildCandidate.Line line(PartOffer offer, String name, int quantity, PartOffer.Use use) {
        if (offer == null || offer.stock() < quantity) {
            throw new BusinessException(CatalogErrorCode.BUILD_PART_OUT_OF_STOCK, "%s can no longer be bought in this quantity".formatted(name));
        }
        PartOffer kept = new PartOffer(offer.part(), offer.variantId(), offer.productId(), offer.price(), offer.stock(), use);
        return new BuildCandidate.Line(kept, quantity);
    }

    private static BuildCandidate.Line owned(PcBuildItem item) {
        BuildPart part = new BuildPart(item.getSlot(), item.getName(), item.getSpecifications(), 1);
        return new BuildCandidate.Line(new PartOffer(part, item.getVariantId(), item.getProductId(), 0, item.getQuantity(), PartOffer.Use.OWNED),
                item.getQuantity());
    }
}
