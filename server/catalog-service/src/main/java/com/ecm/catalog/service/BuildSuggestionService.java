package com.ecm.catalog.service;

import com.ecm.catalog.dto.request.BuildSuggestionRequest;
import com.ecm.catalog.dto.response.BuildSuggestionResponse;
import com.ecm.catalog.helper.BuildPlanner;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@RequiredArgsConstructor
public class BuildSuggestionService {

    private final BuildPlanner buildPlanner;

    @Transactional(readOnly = true)
    public BuildSuggestionResponse suggest(BuildSuggestionRequest request) {
        BuildPlanner.Plan plan = buildPlanner.plan(request);
        return BuildSuggestionResponse.of(plan.requirement(), plan.proposals(), plan.notes().unmetNeeds(), plan.notes().belowMinimum(),
                plan.notes().minimumBudget());
    }
}
