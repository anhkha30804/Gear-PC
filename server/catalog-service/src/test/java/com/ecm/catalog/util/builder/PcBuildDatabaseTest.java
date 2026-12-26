package com.ecm.catalog.util.builder;

import com.ecm.catalog.dto.request.BuildSuggestionRequest;
import com.ecm.catalog.dto.request.BuildSuggestionRequest.OwnedPart;
import com.ecm.catalog.dto.request.CreateBuildRequest;
import com.ecm.catalog.dto.request.EditBuildRequest;
import com.ecm.catalog.dto.request.EditBuildRequest.PartChange;
import com.ecm.catalog.dto.request.RestoreBuildRequest;
import com.ecm.catalog.dto.request.SaveBuildRequest;
import com.ecm.catalog.dto.response.BuildVersionResponse;
import com.ecm.catalog.dto.response.KeptBuildResponse;
import com.ecm.catalog.dto.response.SavedBuildsResponse;
import com.ecm.catalog.entity.BuildOrigin;
import com.ecm.catalog.exception.CatalogErrorCode;
import com.ecm.catalog.helper.BuildPartsEditor;
import com.ecm.catalog.helper.BuildPlanner;
import com.ecm.catalog.helper.BuildVersionAssembler;
import com.ecm.catalog.helper.BuildVersionWriter;
import com.ecm.catalog.helper.PartOfferLoader;
import com.ecm.catalog.service.KeptBuildService;
import com.ecm.catalog.service.PcBuildService;
import com.ecm.catalog.service.UnsavedBuildExpiry;
import com.ecm.catalog.util.builder.PartOffer.Use;
import com.ecm.catalog.util.compatibility.BuildCheck;
import com.ecm.catalog.util.compatibility.PartSlot;
import com.ecm.catalog.util.performance.PcNeed;
import com.ecm.common.exception.BusinessException;
import com.ecm.common.exception.ResourceNotFoundException;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;
import org.springframework.context.annotation.Import;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.Collection;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.Callable;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.function.Function;
import java.util.stream.Collectors;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyCollection;
import static org.mockito.Mockito.when;

/**
 * Saved builds on a real PostgreSQL, in a database made for this run: the retries depend on its locks and constraints.
 * Lives next to the builder to share its small shop. No transaction around a test, so that requests can really run side by side.
 */
@DataJpaTest
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
@Transactional(propagation = Propagation.NOT_SUPPORTED)
@Import({PcBuildService.class, KeptBuildService.class, UnsavedBuildExpiry.class, BuildPlanner.class, BuildPartsEditor.class, BuildVersionWriter.class,
        BuildVersionAssembler.class})
@EnabledIfEnvironmentVariable(named = "SEED_TEST_JDBC_URL", matches = "jdbc:postgresql:.*")
class PcBuildDatabaseTest {

    private static final String ADMIN_URL = System.getenv("SEED_TEST_JDBC_URL");
    private static final String USER = System.getenv().getOrDefault("SEED_TEST_DB_USER", "postgres");
    private static final String PASSWORD = System.getenv().getOrDefault("SEED_TEST_DB_PASSWORD", "postgres");
    private static final String DATABASE = "pc_builds_" + UUID.randomUUID().toString().replace("-", "");
    private static final int PARALLEL_REQUESTS = 6;

    private final UUID customer = UUID.randomUUID();
    private List<PartOffer> shop;

    @Autowired
    private PcBuildService service;
    @Autowired
    private KeptBuildService kept;
    @Autowired
    private UnsavedBuildExpiry expiry;
    @Autowired
    private JdbcTemplate jdbc;
    @MockitoBean
    private PartOfferLoader loader;

    @DynamicPropertySource
    static void database(DynamicPropertyRegistry registry) throws SQLException {
        execute("CREATE DATABASE " + DATABASE);
        registry.add("spring.datasource.url", () -> ADMIN_URL.replaceFirst("/[^/?]+(\\?|$)", "/" + DATABASE + "$1"));
        registry.add("spring.datasource.username", () -> USER);
        registry.add("spring.datasource.password", () -> PASSWORD);
    }

    @AfterAll
    static void dropDatabase() throws SQLException {
        execute("DROP DATABASE IF EXISTS " + DATABASE + " WITH (FORCE)");
    }

    @BeforeEach
    void setUp() {
        shop = TestParts.shop();
        when(loader.load(any())).thenAnswer(call -> shop);
        when(loader.onSale(anyCollection())).thenAnswer(call -> shop.stream()
                .filter(offer -> call.<Collection<UUID>>getArgument(0).contains(offer.variantId()))
                .collect(Collectors.toMap(PartOffer::variantId, Function.identity())));
    }

    @Test
    void keepsEveryProposalAndReadsItBackUnchanged() {
        SavedBuildsResponse saved = service.create(request(32_000), customer);

        assertTrue(saved.versions().size() > 1);
        for (int i = 0; i < saved.versions().size(); i++) {
            BuildVersionResponse version = saved.versions().get(i);
            assertEquals(i + 1, version.version().versionNo());
            assertEquals(saved.buildId(), version.version().buildId());
            assertEquals(version, service.getVersion(version.version().id(), customer));
            assertEquals(BuildCheck.RULES_VERSION, version.compatibility().rulesVersion());
            assertEquals(version.totalPrice(), version.currentTotalPrice());
            assertTrue(version.available());
        }
    }

    @Test
    void keepsWhatTheCustomerOwnsAndAskedFor() {
        BuildSuggestionRequest wishes = new BuildSuggestionRequest(32_000L, List.of(PcNeed.GAMING_AAA), List.of(PcNeed.CODING), null, true,
                Map.of(PartSlot.CPU, UUID.randomUUID()), Map.of(PartSlot.GPU, new OwnedPart(null, "Old card", Map.of("vram_gb", 8))), null, 32, 500, GpuMaker.AMD);

        BuildVersionResponse saved = service.create(new CreateBuildRequest(UUID.randomUUID(), wishes), customer).versions().getFirst();

        assertEquals(wishes, service.getVersion(saved.version().id(), customer).wishes());
    }

    @Test
    void savesNothingWhenNoBuildIsFound() {
        SavedBuildsResponse saved = service.create(request(3_000), customer);

        assertNull(saved.buildId());
        assertTrue(saved.notes().minimumBudget() > 3_000);
        assertEquals(0, service.getVersions(null, 0, 10, customer).getTotalElements());
    }

    @Test
    void theSameRequestSentManyTimesAtOnceSavesOneBuild() throws Exception {
        CreateBuildRequest request = request(32_000);
        Set<UUID> builds = atOnce(() -> service.create(request, customer).buildId());
        assertEquals(1, builds.size());

        UUID source = service.create(request, customer).versions().getFirst().version().id();
        EditBuildRequest edit = edit(PartSlot.GPU, TestParts.RTX_3060);
        assertEquals(1, atOnce(() -> service.edit(source, edit, customer).version().id()).size());
        assertEquals(1, atOnce(() -> service.suggestAgain(source, request(40_000, edit.idempotencyKey()), customer).versions().getFirst()
                .version().id()).size());
        assertEquals(service.create(request, customer).versions().size() + 1,
                service.getVersions(builds.iterator().next(), 0, 50, customer).getTotalElements());
    }

    @Test
    void differentChangesAtOnceGetTheirOwnNumbers() throws Exception {
        UUID source = service.create(request(32_000), customer).versions().getFirst().version().id();

        assertEquals(PARALLEL_REQUESTS, atOnce(() -> service.edit(source, edit(PartSlot.GPU, TestParts.RTX_3060), customer).version().versionNo())
                .size());
    }

    @Test
    void anEditMakesANewVersionAndLeavesTheOldOne() {
        BuildVersionResponse source = service.create(request(20_000), customer).versions().getFirst();
        BuildVersionResponse edited = service.edit(source.version().id(), edit(PartSlot.GPU, TestParts.RTX_3060), customer);

        assertEquals(source.version().id(), edited.version().parentVersionId());
        assertEquals(BuildOrigin.EDITED, edited.version().origin());
        assertEquals(source.totalPrice() - 1_500, edited.totalPrice());
        assertNull(edited.version().score());
        assertEquals(source, service.getVersion(source.version().id(), customer));
        assertEquals(edited.version().id(), service.getVersions(null, 0, 10, customer).getContent().getFirst().id());
    }

    @Test
    void refusesAnEditThatBreaksThePc() {
        UUID source = service.create(request(20_000), customer).versions().getFirst().version().id();
        long before = service.getVersions(null, 0, 10, customer).getTotalElements();

        assertEquals(CatalogErrorCode.BUILD_INCOMPATIBLE, codeOf(() -> service.edit(source, edit(PartSlot.CPU, TestParts.RYZEN), customer)));
        assertEquals(CatalogErrorCode.BUILD_INCOMPLETE,
                codeOf(() -> service.edit(source, new EditBuildRequest(UUID.randomUUID(), null, Set.of(PartSlot.COOLER)), customer)));
        assertEquals(before, service.getVersions(null, 0, 10, customer).getTotalElements());
    }

    @Test
    void restoresAtTodaysPriceAndOnlyWhatIsStillSold() {
        BuildVersionResponse first = service.create(request(20_000), customer).versions().getFirst();
        service.edit(first.version().id(), edit(PartSlot.GPU, TestParts.RTX_3060), customer);
        change(TestParts.RTX_5060, 9_000, 10);

        BuildVersionResponse old = service.getVersion(first.version().id(), customer);
        assertEquals(first.totalPrice(), old.totalPrice());
        assertEquals(first.totalPrice() + 500, old.currentTotalPrice());

        BuildVersionResponse restored = service.restore(first.version().id(), new RestoreBuildRequest(UUID.randomUUID()), customer);
        assertEquals(BuildOrigin.RESTORED, restored.version().origin());
        assertEquals(first.version().id(), restored.version().parentVersionId());
        assertEquals(first.totalPrice() + 500, restored.totalPrice());

        change(TestParts.RTX_5060, 9_000, 0);
        assertFalse(service.getVersion(first.version().id(), customer).available());
        assertEquals(CatalogErrorCode.BUILD_PART_OUT_OF_STOCK,
                codeOf(() -> service.restore(first.version().id(), new RestoreBuildRequest(UUID.randomUUID()), customer)));
        shop.removeIf(offer -> offer.part().name().equals(TestParts.RTX_5060));
        assertNull(service.getVersion(first.version().id(), customer).currentTotalPrice());
    }

    @Test
    void nobodyElseSeesOrChangesABuild() {
        SavedBuildsResponse saved = service.create(request(20_000), customer);
        UUID version = saved.versions().getFirst().version().id();
        UUID stranger = UUID.randomUUID();

        assertThrows(ResourceNotFoundException.class, () -> service.getVersion(version, stranger));
        assertThrows(ResourceNotFoundException.class, () -> service.edit(version, edit(PartSlot.GPU, TestParts.RTX_3060), stranger));
        assertThrows(ResourceNotFoundException.class, () -> service.restore(version, new RestoreBuildRequest(UUID.randomUUID()), stranger));
        assertThrows(ResourceNotFoundException.class, () -> service.suggestAgain(version, request(20_000), stranger));
        assertEquals(0, service.getVersions(saved.buildId(), 0, 10, stranger).getTotalElements());
    }

    @Test
    void deletesOnlyOldBuildsNobodySaved() {
        UUID recent = service.create(request(20_000), customer).buildId();
        UUID old = service.create(request(20_000), customer).buildId();
        UUID keptBuild = service.create(request(20_000), customer).buildId();
        kept.keep(keptBuild,
                new SaveBuildRequest(service.getVersions(keptBuild, 0, 1, customer).getContent().getFirst().id(), null), customer);
        UUID oldVersion = service.getVersions(old, 0, 1, customer).getContent().getFirst().id();
        service.edit(oldVersion, edit(PartSlot.GPU, TestParts.RTX_3060), customer);
        jdbc.update("UPDATE pc_builds SET updated_at = now() - interval '31 days' WHERE id IN (?, ?)", old, keptBuild);

        expiry.deleteExpired();

        assertEquals(0, service.getVersions(old, 0, 10, customer).getTotalElements());
        assertTrue(service.getVersions(recent, 0, 10, customer).getTotalElements() > 0);
        assertTrue(service.getVersions(keptBuild, 0, 10, customer).getTotalElements() > 0);
        assertEquals(0, jdbc.queryForObject("SELECT count(*) FROM pc_build_items WHERE version_id = ?", Integer.class, oldVersion));
    }

    @Test
    void keepsTheVersionTheCustomerChoseUntilTheyLetItGo() throws Exception {
        SavedBuildsResponse build = service.create(request(20_000), customer);
        UUID version = build.versions().getFirst().version().id();

        assertEquals(1, atOnce(() -> kept.keep(build.buildId(), new SaveBuildRequest(version, "  Máy của Minh "), customer).version().id()).size());
        service.edit(version, edit(PartSlot.GPU, TestParts.RTX_3060), customer);

        List<KeptBuildResponse> list = kept.list(0, 20, customer).getContent();
        assertEquals(1, list.size());
        assertEquals("Máy của Minh", list.getFirst().name());
        assertEquals(version, list.getFirst().version().id());

        kept.release(build.buildId(), customer);
        kept.release(build.buildId(), customer);
        assertEquals(0, kept.list(0, 20, customer).getTotalElements());
        assertTrue(service.getVersions(build.buildId(), 0, 10, customer).getTotalElements() > 0);
    }

    @Test
    void nobodyElseKeepsOrReleasesABuild() {
        SavedBuildsResponse mine = service.create(request(20_000), customer);
        SavedBuildsResponse other = service.create(request(20_000), customer);
        SaveBuildRequest request = new SaveBuildRequest(mine.versions().getFirst().version().id(), null);
        UUID stranger = UUID.randomUUID();
        kept.keep(mine.buildId(), request, customer);

        assertThrows(ResourceNotFoundException.class, () -> kept.keep(mine.buildId(), request, stranger));
        assertThrows(ResourceNotFoundException.class, () -> kept.release(mine.buildId(), stranger));
        assertThrows(ResourceNotFoundException.class, () -> kept.keep(other.buildId(), request, customer));
        assertEquals(0, kept.list(0, 20, stranger).getTotalElements());
        assertEquals(1, kept.list(0, 20, customer).getTotalElements());
    }

    @Test
    void aCustomerKeepsALimitedNumberOfBuilds() {
        SaveBuildRequest last = null;
        UUID lastBuild = null;
        for (int i = 0; i < 20; i++) {
            SavedBuildsResponse build = service.create(request(20_000), customer);
            last = new SaveBuildRequest(build.versions().getFirst().version().id(), null);
            lastBuild = build.buildId();
            kept.keep(lastBuild, last, customer);
        }
        SavedBuildsResponse oneMore = service.create(request(20_000), customer);
        SaveBuildRequest tooMany = new SaveBuildRequest(oneMore.versions().getFirst().version().id(), null);

        assertEquals(CatalogErrorCode.TOO_MANY_SAVED_BUILDS, codeOf(() -> kept.keep(oneMore.buildId(), tooMany, customer)));
        kept.keep(lastBuild, last, customer);
        kept.release(lastBuild, customer);
        kept.keep(oneMore.buildId(), tooMany, customer);
    }

    /** What the parallel calls answered, without repeats; fails when one of them fails. */
    private static <T> Set<T> atOnce(Callable<T> call) throws Exception {
        try (ExecutorService pool = Executors.newFixedThreadPool(PARALLEL_REQUESTS)) {
            List<Callable<T>> calls = new ArrayList<>();
            for (int i = 0; i < PARALLEL_REQUESTS; i++) {
                calls.add(call);
            }
            Set<T> answers = new HashSet<>();
            for (Future<T> answer : pool.invokeAll(calls)) {
                answers.add(answer.get());
            }
            return answers;
        }
    }

    private static Object codeOf(Runnable call) {
        return assertThrows(BusinessException.class, call::run).getErrorCode();
    }

    private static CreateBuildRequest request(long budget) {
        return request(budget, UUID.randomUUID());
    }

    private static CreateBuildRequest request(long budget, UUID key) {
        return new CreateBuildRequest(key, new BuildSuggestionRequest(budget, List.of(PcNeed.GAMING_AAA), null, null, null, null, null, null, null, null, null));
    }

    private EditBuildRequest edit(PartSlot slot, String part) {
        return new EditBuildRequest(UUID.randomUUID(), Map.of(slot, new PartChange(TestParts.named(shop, part).variantId(), 1)), null);
    }

    private void change(String name, long price, int stock) {
        PartOffer offer = TestParts.named(shop, name);
        shop.set(shop.indexOf(offer), new PartOffer(offer.part(), offer.variantId(), offer.productId(), price, stock, Use.OPTIONAL));
    }

    private static void execute(String sql) throws SQLException {
        try (var connection = DriverManager.getConnection(ADMIN_URL, USER, PASSWORD); var statement = connection.createStatement()) {
            statement.execute(sql);
        }
    }
}
