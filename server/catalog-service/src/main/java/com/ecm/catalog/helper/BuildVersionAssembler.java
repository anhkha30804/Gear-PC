package com.ecm.catalog.helper;

import com.ecm.catalog.dto.response.BuildVersionResponse;
import com.ecm.catalog.dto.response.BuildVersionSummaryResponse;
import com.ecm.catalog.entity.PcBuildItem;
import com.ecm.catalog.entity.PcBuildVersion;
import com.ecm.catalog.repository.PcBuildItemRepository;
import com.ecm.catalog.util.builder.PartOffer;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;

import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.stream.Collectors;

/** Turns saved versions into responses, with the price and stock of today next to those of the version. */
@Component
@RequiredArgsConstructor
public class BuildVersionAssembler {

    private final PcBuildItemRepository itemRepository;
    private final PartOfferLoader partOfferLoader;

    public List<BuildVersionResponse> toResponses(List<PcBuildVersion> versions) {
        Map<UUID, List<PcBuildItem>> items = itemRepository.findByVersionIdIn(versions.stream().map(PcBuildVersion::getId).toList()).stream()
                .collect(Collectors.groupingBy(PcBuildItem::getVersionId));
        Map<UUID, PartOffer> onSale = partOfferLoader.onSale(items.values().stream().flatMap(List::stream).filter(item -> !item.owned())
                .map(PcBuildItem::getVariantId).collect(Collectors.toSet()));
        return versions.stream().map(version -> response(version, items.getOrDefault(version.getId(), List.of()), onSale)).toList();
    }

    private static BuildVersionResponse response(PcBuildVersion version, List<PcBuildItem> items, Map<UUID, PartOffer> onSale) {
        List<BuildVersionResponse.Part> parts = items.stream().sorted(Comparator.comparing(PcBuildItem::getSlot))
                .map(item -> part(item, onSale.get(item.getVariantId()))).toList();
        Long currentTotalPrice = parts.stream().anyMatch(part -> part.currentUnitPrice() == null) ? null
                : parts.stream().mapToLong(part -> part.currentUnitPrice() * part.quantity()).sum();
        return new BuildVersionResponse(BuildVersionSummaryResponse.of(version), version.getWishes(), version.getNotes(), version.getTotalPrice(),
                currentTotalPrice, parts.stream().allMatch(BuildVersionResponse.Part::available), parts, version.getCompatibility());
    }

    private static BuildVersionResponse.Part part(PcBuildItem item, PartOffer offer) {
        Long currentPrice = item.owned() ? Long.valueOf(0) : offer == null ? null : Long.valueOf(offer.price());
        boolean available = item.owned() || (offer != null && offer.stock() >= item.getQuantity());
        return new BuildVersionResponse.Part(item.getSlot(), item.getVariantId(), item.getProductId(), item.getName(), item.getQuantity(),
                item.getUnitPrice(), currentPrice, available, item.getUse());
    }
}
