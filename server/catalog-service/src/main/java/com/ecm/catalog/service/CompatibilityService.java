package com.ecm.catalog.service;

import com.ecm.catalog.dto.request.CompatibilityCheckRequest;
import com.ecm.catalog.dto.response.CompatibilityCheckResponse;
import com.ecm.catalog.entity.CatalogStatus;
import com.ecm.catalog.entity.Category;
import com.ecm.catalog.entity.Product;
import com.ecm.catalog.entity.ProductVariant;
import com.ecm.catalog.exception.CatalogErrorCode;
import com.ecm.catalog.repository.CategoryRepository;
import com.ecm.catalog.repository.ProductRepository;
import com.ecm.catalog.repository.ProductVariantRepository;
import com.ecm.catalog.util.compatibility.BuildCheck;
import com.ecm.catalog.util.compatibility.BuildPart;
import com.ecm.catalog.util.compatibility.PartSlot;
import com.ecm.catalog.util.compatibility.PcBuild;
import com.ecm.common.exception.BusinessException;
import com.ecm.common.exception.CommonErrorCode;
import com.ecm.common.exception.ResourceNotFoundException;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.function.Function;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class CompatibilityService {

    private final ProductVariantRepository variantRepository;
    private final ProductRepository productRepository;
    private final CategoryRepository categoryRepository;

    @Transactional(readOnly = true)
    public CompatibilityCheckResponse check(CompatibilityCheckRequest request) {
        // 1. Load the chosen variants with their products and hardware types
        Map<UUID, ProductVariant> variants = variantRepository.findAllById(List.copyOf(request.slots().values())).stream()
                .filter(variant -> variant.getStatus() == CatalogStatus.ACTIVE)
                .collect(Collectors.toMap(ProductVariant::getId, Function.identity()));
        Map<UUID, Product> products = productRepository
                .findAllById(variants.values().stream().map(ProductVariant::getProductId).distinct().toList()).stream()
                .filter(product -> product.getStatus() == CatalogStatus.ACTIVE)
                .collect(Collectors.toMap(Product::getId, Function.identity()));
        Map<UUID, String> hardwareTypes = categoryRepository
                .findAllWithHardwareTypeByIdIn(products.values().stream().map(Product::getCategoryId).distinct().toList()).stream()
                .collect(Collectors.toMap(Category::getId, category -> category.getHardwareType().getCode()));

        // 2. Put each product in its slot, leaving out accessories no rule looks at
        List<BuildPart> parts = new ArrayList<>();
        request.slots().forEach((slot, variantId) -> {
            ProductVariant variant = variants.get(variantId);
            Product product = variant == null ? null : products.get(variant.getProductId());
            if (product == null) {
                throw new ResourceNotFoundException("ProductVariant", variantId);
            }
            if (!slot.equals(hardwareTypes.get(product.getCategoryId()))) {
                throw new BusinessException(CatalogErrorCode.BUILD_SLOT_MISMATCH, "%s is not a %s".formatted(product.getName(), slot));
            }
            PartSlot.ofHardwareType(slot).ifPresent(partSlot -> {
                int quantity = request.quantity(slot);
                if (quantity > 1 && !partSlot.repeatable()) {
                    throw new BusinessException(CommonErrorCode.VALIDATION_ERROR, "A build holds only one " + slot);
                }
                parts.add(new BuildPart(partSlot, product.getName(), product.getSpecifications(), quantity));
            });
        });

        // 3. Run the rules
        PcBuild build = new PcBuild(parts);
        return CompatibilityCheckResponse.of(build, BuildCheck.of(build));
    }
}
