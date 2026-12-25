package com.ecm.order.service;

import com.ecm.common.exception.BusinessException;
import com.ecm.common.response.ApiResponse;
import com.ecm.order.client.CatalogServiceClient;
import com.ecm.order.dto.request.AddAllToCartRequest;
import com.ecm.order.dto.request.AddToCartRequest;
import com.ecm.order.dto.response.CartItemResponse;
import com.ecm.order.dto.response.CartVariantDetailsResponse;
import com.ecm.order.helper.CatalogVariantLookup;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;
import org.springframework.context.annotation.Import;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.Collections;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.Callable;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.anyList;
import static org.mockito.Mockito.when;

/** Adding a whole PC on a real PostgreSQL, in a database made for this run: "once" depends on its locks and rollbacks. */
@DataJpaTest
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
@Transactional(propagation = Propagation.NOT_SUPPORTED)
@Import({CartService.class, CatalogVariantLookup.class})
@EnabledIfEnvironmentVariable(named = "ORDER_TEST_JDBC_URL", matches = "jdbc:postgresql:.*")
class CartAdditionDatabaseTest {

    private static final String ADMIN_URL = System.getenv("ORDER_TEST_JDBC_URL");
    private static final String USER = System.getenv().getOrDefault("ORDER_TEST_DB_USER", "postgres");
    private static final String PASSWORD = System.getenv().getOrDefault("ORDER_TEST_DB_PASSWORD", "postgres");
    private static final String DATABASE = "cart_additions_" + UUID.randomUUID().toString().replace("-", "");
    private static final int PARALLEL_REQUESTS = 6;
    private static final UUID CPU = UUID.randomUUID();
    private static final UUID RAM = UUID.randomUUID();

    private final UUID customer = UUID.randomUUID();

    @Autowired
    private CartService service;
    @MockitoBean
    private CatalogServiceClient catalogClient;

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
        catalogSells(5);
    }

    @Test
    void theSameConfirmationSentManyTimesAtOnceAddsOnce() throws Exception {
        AddAllToCartRequest request = request(4000);

        atOnce(() -> service.addAll(customer, request));

        assertEquals(List.of(1, 2), quantities());
    }

    @Test
    void differentConfirmationsAtOnceAllCount() throws Exception {
        catalogSells(100);

        atOnce(() -> service.addAll(customer, request(4000)));

        assertEquals(List.of(PARALLEL_REQUESTS, 2 * PARALLEL_REQUESTS), quantities());
    }

    @Test
    void aRefusedConfirmationLeavesNoTraceAndCanBeSentAgain() {
        catalogSells(1);
        AddAllToCartRequest request = request(4000);
        assertThrows(BusinessException.class, () -> service.addAll(customer, request));
        assertTrue(service.getCart(customer).items().isEmpty());

        catalogSells(5);
        assertEquals(4000, service.addAll(customer, request).subtotalAmount());
    }

    private static AddAllToCartRequest request(long total) {
        return new AddAllToCartRequest(UUID.randomUUID(), List.of(new AddToCartRequest(CPU, 1), new AddToCartRequest(RAM, 2)), total);
    }

    private List<Integer> quantities() {
        return service.getCart(customer).items().stream().map(CartItemResponse::quantity).sorted().toList();
    }

    private void catalogSells(int ramStock) {
        when(catalogClient.getCartVariantDetails(anyList())).thenReturn(ApiResponse.success(List.of(variant(CPU, "CPU", 2000, 100),
                variant(RAM, "RAM", 1000, ramStock))));
    }

    private static CartVariantDetailsResponse variant(UUID id, String name, long price, int stock) {
        return new CartVariantDetailsResponse(id, UUID.randomUUID(), UUID.randomUUID(), name, name, "M", null, price, stock, "ACTIVE", null, true);
    }

    private static <T> void atOnce(Callable<T> call) throws Exception {
        try (ExecutorService pool = Executors.newFixedThreadPool(PARALLEL_REQUESTS)) {
            for (Future<T> answer : pool.invokeAll(Collections.nCopies(PARALLEL_REQUESTS, call))) {
                answer.get();
            }
        }
    }

    private static void execute(String sql) throws SQLException {
        try (var connection = DriverManager.getConnection(ADMIN_URL, USER, PASSWORD); var statement = connection.createStatement()) {
            statement.execute(sql);
        }
    }
}
