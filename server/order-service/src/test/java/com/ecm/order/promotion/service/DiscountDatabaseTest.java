package com.ecm.order.promotion.service;

import com.ecm.common.exception.BusinessException;
import com.ecm.order.promotion.dto.request.ApplyDiscountRequest;
import com.ecm.order.promotion.dto.request.ApplyDiscountRequest.DiscountCartItemRequest;
import com.ecm.order.promotion.dto.request.CreateDiscountRequest;
import com.ecm.order.promotion.dto.request.UpdateDiscountRequest;
import com.ecm.order.promotion.dto.response.ApplyDiscountResponse;
import com.ecm.order.promotion.dto.response.ApplyDiscountResponse.ItemDiscountResponse;
import com.ecm.order.promotion.dto.response.AvailableDiscountResponse;
import com.ecm.order.promotion.dto.response.DiscountResponse;
import com.ecm.order.promotion.entity.ApplicationScope;
import com.ecm.order.promotion.entity.Discount;
import com.ecm.order.promotion.entity.DiscountState;
import com.ecm.order.promotion.entity.DiscountStatus;
import com.ecm.order.promotion.entity.DiscountType;
import com.ecm.order.promotion.exception.PromotionErrorCode;
import com.ecm.order.promotion.mapper.DiscountMapperImpl;
import com.ecm.order.promotion.repository.DiscountRepository;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;
import org.springframework.context.annotation.Import;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import java.sql.DriverManager;
import java.sql.SQLException;
import java.time.Duration;
import java.time.Instant;
import java.util.List;
import java.util.Set;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;

/** Discounts on a real PostgreSQL, in a database made for this run: the queries, constraints and triggers are part of the rules. */
@DataJpaTest
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
@Transactional(propagation = Propagation.NOT_SUPPORTED)
@Import({DiscountService.class, DiscountApplyService.class, DiscountMapperImpl.class})
@EnabledIfEnvironmentVariable(named = "ORDER_TEST_JDBC_URL", matches = "jdbc:postgresql:.*")
class DiscountDatabaseTest {

    private static final String ADMIN_URL = System.getenv("ORDER_TEST_JDBC_URL");
    private static final String USER = System.getenv().getOrDefault("ORDER_TEST_DB_USER", "postgres");
    private static final String PASSWORD = System.getenv().getOrDefault("ORDER_TEST_DB_PASSWORD", "postgres");
    private static final String DATABASE = "discounts_" + UUID.randomUUID().toString().replace("-", "");
    private static final UUID EMPLOYEE = UUID.randomUUID();
    private static final UUID CPU = UUID.randomUUID();
    private static final UUID RAM = UUID.randomUUID();
    private static final UUID CPU_CATEGORY = UUID.randomUUID();
    private static final UUID RAM_CATEGORY = UUID.randomUUID();
    private static final Duration DAY = Duration.ofDays(1);

    private final Instant now = Instant.now();

    @Autowired
    private DiscountService service;
    @Autowired
    private DiscountApplyService applyService;
    @Autowired
    private DiscountRepository repository;
    @Autowired
    private JdbcTemplate jdbc;
    @MockitoBean
    private DiscountCategoryChecker categoryChecker;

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
        jdbc.update("TRUNCATE discount_categories, discounts");
    }

    @Test
    void aCartGetsTheBestDiscountPerLineAndThenTheVoucher() {
        DiscountResponse everything = running(null, DiscountType.PERCENT, 5, ApplicationScope.ALL_ITEMS, Set.of());
        DiscountResponse cpus = running(null, DiscountType.PERCENT, 10, ApplicationScope.CATEGORY, Set.of(CPU_CATEGORY));
        DiscountResponse voucher = running("tet", DiscountType.FIXED, 100, ApplicationScope.ORDER, Set.of());

        // 2 x 1000 of the CPU at 10%, 1 x 1000 of the RAM at 5%, then 100 off with a code typed in lower case
        ApplyDiscountResponse result = applyService.apply(cart(" tet "));

        assertEquals(Set.of(new ItemDiscountResponse(CPU, cpus.id(), 200), new ItemDiscountResponse(RAM, everything.id(), 50)),
                Set.copyOf(result.itemDiscounts()));
        assertEquals(voucher.id(), result.orderDiscountId());
        assertEquals(100, result.orderDiscountAmount());
        assertEquals(350, result.discountAmount());
    }

    @Test
    void withoutACodeOnlyAnOrderDiscountThatHasNoneApplies() {
        running("TET", DiscountType.FIXED, 900, ApplicationScope.ORDER, Set.of());
        DiscountResponse automatic = running(null, DiscountType.FIXED, 100, ApplicationScope.ORDER, Set.of());

        assertEquals(automatic.id(), applyService.apply(cart(null)).orderDiscountId());
    }

    @Test
    void discountsOutsideTheirPeriodLockedOrDeletedDoNotApply() {
        create(null, ApplicationScope.ALL_ITEMS, Set.of(), now.minus(DAY.multipliedBy(2)), now.minus(DAY));
        create(null, ApplicationScope.CATEGORY, Set.of(CPU_CATEGORY), now.plus(DAY), now.plus(DAY.multipliedBy(2)));
        DiscountResponse locked = running(null, DiscountType.FIXED, 100, ApplicationScope.ORDER, Set.of());
        service.updateStatus(locked.id(), DiscountStatus.INACTIVE, EMPLOYEE);
        DiscountResponse deleted = running("GONE", DiscountType.FIXED, 100, ApplicationScope.ORDER, Set.of());
        service.updateStatus(deleted.id(), DiscountStatus.INACTIVE, EMPLOYEE);
        service.delete(deleted.id(), EMPLOYEE);

        ApplyDiscountResponse result = applyService.apply(cart(null));

        assertEquals(0, result.discountAmount());
        assertNull(result.orderDiscountId());
        assertEquals(List.of(), result.itemDiscounts());
        BusinessException unknown = assertThrows(BusinessException.class, () -> applyService.apply(cart("GONE")));
        assertEquals(PromotionErrorCode.DISCOUNT_NOT_APPLICABLE, unknown.getErrorCode());
    }

    @Test
    void theListIsNewestFirstAndEachStateFindsItsOwn() {
        DiscountResponse expired = create("OLD", ApplicationScope.ORDER, Set.of(), now.minus(DAY.multipliedBy(2)), now.minus(DAY));
        DiscountResponse scheduled = create("NEXT", ApplicationScope.ORDER, Set.of(), now.plus(DAY), now.plus(DAY.multipliedBy(2)));
        DiscountResponse running = running(null, DiscountType.PERCENT, 5, ApplicationScope.CATEGORY, Set.of(CPU_CATEGORY, RAM_CATEGORY));
        DiscountResponse locked = running("STOP", DiscountType.PERCENT, 5, ApplicationScope.ORDER, Set.of());
        service.updateStatus(locked.id(), DiscountStatus.INACTIVE, EMPLOYEE);

        assertEquals(List.of(locked.id(), running.id(), scheduled.id(), expired.id()), ids(null));
        assertEquals(List.of(expired.id()), ids(DiscountState.EXPIRED));
        assertEquals(List.of(scheduled.id()), ids(DiscountState.SCHEDULED));
        assertEquals(List.of(running.id()), ids(DiscountState.RUNNING));
        assertEquals(List.of(locked.id()), ids(DiscountState.LOCKED));
        assertEquals(Set.of(CPU_CATEGORY, RAM_CATEGORY),
                service.list(0, 20, DiscountState.RUNNING).getContent().getFirst().categoryIds());
    }

    @Test
    void theHomePageShowsRunningCodesThatEndSoonestFirst() {
        create("LATER", ApplicationScope.ORDER, Set.of(), now.minus(DAY), now.plus(DAY.multipliedBy(9)));
        create("SOON", ApplicationScope.ORDER, Set.of(), now.minus(DAY), now.plus(DAY));
        create("NOT_YET", ApplicationScope.ORDER, Set.of(), now.plus(DAY), now.plus(DAY.multipliedBy(2)));
        running(null, DiscountType.PERCENT, 5, ApplicationScope.ORDER, Set.of());

        assertEquals(List.of("SOON", "LATER"), service.listAvailable().stream().map(AvailableDiscountResponse::code).toList());
    }

    @Test
    void anUpdateReplacesTheTargets() {
        DiscountResponse discount = running(null, DiscountType.PERCENT, 5, ApplicationScope.CATEGORY, Set.of(CPU_CATEGORY));

        service.update(discount.id(), new UpdateDiscountRequest(null, "New", DiscountType.PERCENT, 20, ApplicationScope.CATEGORY,
                null, now.minus(DAY), now.plus(DAY), null, Set.of(CPU_CATEGORY, RAM_CATEGORY)), EMPLOYEE);

        assertEquals(Set.of(CPU_CATEGORY, RAM_CATEGORY), service.get(discount.id()).categoryIds());
        assertEquals(600, applyService.apply(cart(null)).discountAmount());
    }

    @Test
    void theCodeOfADeletedDiscountCanBeUsedAgain() {
        DiscountResponse first = create("TET", ApplicationScope.ORDER, Set.of(), now.plus(DAY), now.plus(DAY.multipliedBy(2)));
        assertThrows(BusinessException.class, () -> running("tet", DiscountType.PERCENT, 5, ApplicationScope.ORDER, Set.of()));
        service.delete(first.id(), EMPLOYEE);

        DiscountResponse second = running("tet", DiscountType.PERCENT, 5, ApplicationScope.ORDER, Set.of());

        assertEquals("TET", second.code());
        assertEquals(List.of(second.id()), ids(null));
    }

    /** What the service checks first, two employees at once could still get past; the database is the last guard. */
    @Test
    void theDatabaseItselfRefusesADuplicateCodeAndTargetsThatDoNotFitTheScope() {
        running("TET", DiscountType.PERCENT, 5, ApplicationScope.ORDER, Set.of());

        assertThrows(DataIntegrityViolationException.class, () -> repository.saveAndFlush(entity("tet", ApplicationScope.ORDER)));
        assertThrows(RuntimeException.class, () -> repository.saveAndFlush(entity(null, ApplicationScope.CATEGORY)));
        assertEquals(1, repository.count());
    }

    private DiscountResponse running(String code, DiscountType type, int value, ApplicationScope scope, Set<UUID> categories) {
        return service.create(new CreateDiscountRequest(code, "Discount", type, value, scope, null,
                now.minus(DAY), now.plus(DAY), null, categories), EMPLOYEE);
    }

    private DiscountResponse create(String code, ApplicationScope scope, Set<UUID> categories, Instant from, Instant to) {
        return service.create(new CreateDiscountRequest(code, "Discount", DiscountType.PERCENT, 50, scope, null,
                from, to, null, categories), EMPLOYEE);
    }

    private Discount entity(String code, ApplicationScope scope) {
        return Discount.builder().code(code).title("Discount").discountType(DiscountType.PERCENT).value(5).applicationScope(scope)
                .minOrderAmount(0L).startAt(now.minus(DAY)).endAt(now.plus(DAY)).status(DiscountStatus.ACTIVE).build();
    }

    private List<UUID> ids(DiscountState state) {
        return service.list(0, 20, state).getContent().stream().map(DiscountResponse::id).toList();
    }

    private static ApplyDiscountRequest cart(String code) {
        return new ApplyDiscountRequest(code, 3000, List.of(
                new DiscountCartItemRequest(CPU, 2, 1000, CPU_CATEGORY), new DiscountCartItemRequest(RAM, 1, 1000, RAM_CATEGORY)));
    }

    private static void execute(String sql) throws SQLException {
        try (var connection = DriverManager.getConnection(ADMIN_URL, USER, PASSWORD); var statement = connection.createStatement()) {
            statement.execute(sql);
        }
    }
}
