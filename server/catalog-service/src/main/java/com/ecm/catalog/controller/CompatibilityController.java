package com.ecm.catalog.controller;

import com.ecm.catalog.dto.request.CompatibilityCheckRequest;
import com.ecm.catalog.dto.response.CompatibilityCheckResponse;
import com.ecm.catalog.service.CompatibilityService;
import com.ecm.common.response.ApiResponse;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/compatibility")
@RequiredArgsConstructor
public class CompatibilityController {

    private final CompatibilityService compatibilityService;

    // A POST only because the parts travel in the body: it reads, and visitors may call it.
    @PostMapping("/check")
    public ApiResponse<CompatibilityCheckResponse> check(@Valid @RequestBody CompatibilityCheckRequest request) {
        return ApiResponse.success(compatibilityService.check(request));
    }
}
