package com.ecm.catalog.controller;

import com.ecm.catalog.dto.request.CreateBuildRequest;
import com.ecm.catalog.dto.request.EditBuildRequest;
import com.ecm.catalog.dto.request.RestoreBuildRequest;
import com.ecm.catalog.dto.request.SaveBuildRequest;
import com.ecm.catalog.dto.response.BuildVersionResponse;
import com.ecm.catalog.dto.response.BuildVersionSummaryResponse;
import com.ecm.catalog.dto.response.KeptBuildResponse;
import com.ecm.catalog.dto.response.SavedBuildsResponse;
import com.ecm.catalog.service.KeptBuildService;
import com.ecm.catalog.service.PcBuildService;
import com.ecm.common.response.ApiResponse;
import com.ecm.common.response.PageResponse;
import com.ecm.common.security.CurrentUser;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import java.util.UUID;

@RestController
@RequiredArgsConstructor
public class PcBuildController {

    private final PcBuildService pcBuildService;
    private final KeptBuildService keptBuildService;

    // 200 and not 201, here and below: when no build serves the needs nothing is created, and that is an answer, not an error
    @PostMapping("/pc-builds")
    public ApiResponse<SavedBuildsResponse> create(@Valid @RequestBody CreateBuildRequest request, Authentication authentication) {
        return ApiResponse.success(pcBuildService.create(request, CurrentUser.requireAccountId(authentication)));
    }

    @GetMapping("/pc-builds/saved")
    public ApiResponse<PageResponse<KeptBuildResponse>> listKept(@RequestParam(defaultValue = "0") int page,
                                                                 @RequestParam(defaultValue = "20") int size, Authentication authentication) {
        return ApiResponse.success(keptBuildService.list(page, size, CurrentUser.requireAccountId(authentication)));
    }

    @PutMapping("/pc-builds/{buildId}/saved")
    public ApiResponse<KeptBuildResponse> keep(@PathVariable UUID buildId, @Valid @RequestBody SaveBuildRequest request,
                                               Authentication authentication) {
        return ApiResponse.success(keptBuildService.keep(buildId, request, CurrentUser.requireAccountId(authentication)));
    }

    @DeleteMapping("/pc-builds/{buildId}/saved")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void release(@PathVariable UUID buildId, Authentication authentication) {
        keptBuildService.release(buildId, CurrentUser.requireAccountId(authentication));
    }

    @GetMapping("/pc-build-versions")
    public ApiResponse<PageResponse<BuildVersionSummaryResponse>> list(@RequestParam(required = false) UUID buildId,
                                                                       @RequestParam(defaultValue = "0") int page,
                                                                       @RequestParam(defaultValue = "20") int size,
                                                                       Authentication authentication) {
        return ApiResponse.success(pcBuildService.getVersions(buildId, page, size, CurrentUser.requireAccountId(authentication)));
    }

    @GetMapping("/pc-build-versions/{versionId}")
    public ApiResponse<BuildVersionResponse> get(@PathVariable UUID versionId, Authentication authentication) {
        return ApiResponse.success(pcBuildService.getVersion(versionId, CurrentUser.requireAccountId(authentication)));
    }

    @PostMapping("/pc-build-versions/{versionId}/suggestions")
    public ApiResponse<SavedBuildsResponse> suggestAgain(@PathVariable UUID versionId, @Valid @RequestBody CreateBuildRequest request,
                                                         Authentication authentication) {
        return ApiResponse.success(pcBuildService.suggestAgain(versionId, request, CurrentUser.requireAccountId(authentication)));
    }

    @PostMapping("/pc-build-versions/{versionId}/edits")
    @ResponseStatus(HttpStatus.CREATED)
    public ApiResponse<BuildVersionResponse> edit(@PathVariable UUID versionId, @Valid @RequestBody EditBuildRequest request,
                                                  Authentication authentication) {
        return ApiResponse.success(pcBuildService.edit(versionId, request, CurrentUser.requireAccountId(authentication)));
    }

    @PostMapping("/pc-build-versions/{versionId}/restore")
    @ResponseStatus(HttpStatus.CREATED)
    public ApiResponse<BuildVersionResponse> restore(@PathVariable UUID versionId, @Valid @RequestBody RestoreBuildRequest request,
                                                     Authentication authentication) {
        return ApiResponse.success(pcBuildService.restore(versionId, request, CurrentUser.requireAccountId(authentication)));
    }
}
