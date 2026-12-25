package com.ecm.catalog.util.builder;

import com.ecm.catalog.controller.BuildSuggestionController;
import com.ecm.catalog.helper.BuildPlanner;
import com.ecm.catalog.helper.PartOfferLoader;
import com.ecm.catalog.repository.CpuPerformanceRepository;
import com.ecm.catalog.repository.GpuPerformanceRepository;
import com.ecm.catalog.service.BuildSuggestionService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.ResultActions;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import static org.hamcrest.Matchers.hasSize;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/** Lives next to the builder to share its small shop. */
class BuildSuggestionServiceTest {

    private MockMvc mvc;

    @BeforeEach
    void setUp() {
        PartOfferLoader loader = mock(PartOfferLoader.class);
        GpuPerformanceRepository gpus = mock(GpuPerformanceRepository.class);
        CpuPerformanceRepository cpus = mock(CpuPerformanceRepository.class);
        when(loader.load(any())).thenReturn(TestParts.shop());
        when(gpus.findAll()).thenReturn(TestParts.GPU_SCORES);
        when(cpus.findAll()).thenReturn(TestParts.CPU_SCORES);
        var service = new BuildSuggestionService(new BuildPlanner(loader, gpus, cpus));
        mvc = MockMvcBuilders.standaloneSetup(new BuildSuggestionController(service)).build();
    }

    @Test
    void returnsACompleteCheckedBuild() throws Exception {
        suggest("{\"budget\":20000,\"mainNeeds\":[\"GAMING_AAA\"]}")
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.requirement.resolution").value("FHD"))
                .andExpect(jsonPath("$.data.builds[0].kind").value("RECOMMENDED"))
                .andExpect(jsonPath("$.data.builds[0].parts", hasSize(8)))
                .andExpect(jsonPath("$.data.builds[0].check.verdict").value("VERIFIED"))
                .andExpect(jsonPath("$.data.minimumBudget").doesNotExist());
    }

    @Test
    void servesTheMainNeedAndSaysWhatTheRestWouldTake() throws Exception {
        suggest("{\"budget\":20000,\"mainNeeds\":[\"GAMING_AAA\"],\"secondaryNeeds\":[\"AI\"]}")
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.unmetNeeds[0]").value("AI"))
                .andExpect(jsonPath("$.data.builds[0].kind").value("RECOMMENDED"))
                .andExpect(jsonPath("$.data.minimumBudget").isNumber());
    }

    @Test
    void offersNothingWhenTheMoneyBuysNoPc() throws Exception {
        suggest("{\"budget\":3000,\"mainNeeds\":[\"OFFICE\"]}")
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.builds", hasSize(0)))
                .andExpect(jsonPath("$.data.unmetNeeds", hasSize(0)))
                .andExpect(jsonPath("$.data.minimumBudget").isNumber());
    }

    @ParameterizedTest
    @ValueSource(strings = {
            "{\"mainNeeds\":[\"OFFICE\"]}",
            "{\"budget\":0,\"mainNeeds\":[\"OFFICE\"]}",
            "{\"budget\":20000,\"mainNeeds\":[]}",
            "{\"budget\":20000,\"mainNeeds\":[\"MINING\"]}",
            "{\"budget\":20000,\"mainNeeds\":[\"OFFICE\"],\"ownedParts\":{\"GPU\":{}}}",
            "{\"budget\":20000,\"mainNeeds\":[\"OFFICE\"],\"ownedParts\":{\"HDD\":{\"name\":\"Old drive\"}}}",
            "{\"budget\":20000,\"mainNeeds\":[\"OFFICE\"],\"ownedParts\":{\"GPU\":{\"name\":\"Old card\"}},"
                    + "\"chosenParts\":{\"GPU\":\"018f0000-0000-7000-8000-000000000001\"}}"
    })
    void refusesARequestThatMakesNoSense(String body) throws Exception {
        suggest(body).andExpect(status().isBadRequest());
    }

    private ResultActions suggest(String body) throws Exception {
        return mvc.perform(post("/pc-builds/suggestions").contentType(MediaType.APPLICATION_JSON).content(body));
    }
}
