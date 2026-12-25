package com.ecm.catalog.controller;

import com.ecm.catalog.dto.request.BuildSuggestionRequest;
import com.ecm.catalog.dto.response.BuildSuggestionResponse;
import com.ecm.catalog.service.BuildSuggestionService;
import com.ecm.common.response.ApiResponse;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/pc-builds")
@RequiredArgsConstructor
public class BuildSuggestionController {

    private final BuildSuggestionService buildSuggestionService;

    // A POST only because the wishes travel in the body: it saves nothing, and visitors may call it.
    @PostMapping("/suggestions")
    public ApiResponse<BuildSuggestionResponse> suggest(@Valid @RequestBody BuildSuggestionRequest request) {
        return ApiResponse.success(buildSuggestionService.suggest(request));
    }
}
