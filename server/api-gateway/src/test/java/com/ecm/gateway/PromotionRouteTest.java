package com.ecm.gateway;

import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.Answers;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.context.bean.override.mockito.MockitoBean;

import java.io.IOException;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.CopyOnWriteArrayList;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.Mockito.when;

/** The web calls the discounts under /promotion-service, although order-service answers there. */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT, properties = "eureka.client.enabled=false")
class PromotionRouteTest {

    private static final String REJECTED = "{\"data\":null,\"message\":\"MINIMUM_ORDER_NOT_MET\",\"errors\":[]}";
    private static final String TOKEN = "Bearer customer-token";

    private static final List<Received> RECEIVED = new CopyOnWriteArrayList<>();
    private static final HttpServer DISCOUNTS = startDiscounts();

    private record Received(String method, String path, String authorization, String body) {
    }

    @LocalServerPort
    private int port;
    @MockitoBean
    private JwtDecoder jwtDecoder;
    @MockitoBean(answers = Answers.RETURNS_DEEP_STUBS)
    private StringRedisTemplate redisTemplate;

    @DynamicPropertySource
    static void discountsService(DynamicPropertyRegistry registry) {
        registry.add("spring.cloud.discovery.client.simple.instances.order-service[0].uri",
                () -> "http://127.0.0.1:" + DISCOUNTS.getAddress().getPort());
    }

    @AfterAll
    static void stopDiscounts() {
        DISCOUNTS.stop(0);
    }

    @BeforeEach
    void setUp() {
        RECEIVED.clear();
        when(jwtDecoder.decode("customer-token")).thenReturn(Jwt.withTokenValue("customer-token").header("alg", "none")
                .claim("accountId", UUID.randomUUID().toString()).claim("role", "CUSTOMER").build());
    }

    @Test
    void aVisitorReachesTheAvailableCodes() throws Exception {
        call("GET", "/promotion-service/discounts/available", null, null);

        assertEquals(List.of(new Received("GET", "/discounts/available", null, "")), RECEIVED);
    }

    @Test
    void theTokenAndTheCartArePassedOnAndTheAnswerComesBackUnchanged() throws Exception {
        HttpResponse<String> response = call("POST", "/promotion-service/discounts/apply", TOKEN, "{\"code\":\"TET\"}");

        assertEquals(List.of(new Received("POST", "/discounts/apply", TOKEN, "{\"code\":\"TET\"}")), RECEIVED);
        assertEquals(400, response.statusCode());
        assertEquals(REJECTED, response.body());
    }

    @Test
    void aVisitorIsStoppedAtTheGatewayOnEveryOtherRoute() throws Exception {
        assertEquals(401, call("GET", "/promotion-service/discounts", null, null).statusCode());
        assertEquals(401, call("POST", "/promotion-service/discounts/apply", null, "{}").statusCode());
        assertEquals(List.of(), RECEIVED);
    }

    private HttpResponse<String> call(String method, String path, String authorization, String body) throws Exception {
        HttpRequest.Builder request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + path))
                .method(method, body == null ? HttpRequest.BodyPublishers.noBody() : HttpRequest.BodyPublishers.ofString(body));
        if (body != null) {
            request.header("Content-Type", "application/json");
        }
        if (authorization != null) {
            request.header("Authorization", authorization);
        }
        try (HttpClient client = HttpClient.newHttpClient()) {
            return client.send(request.build(), HttpResponse.BodyHandlers.ofString());
        }
    }

    private static HttpServer startDiscounts() {
        try {
            HttpServer server = HttpServer.create(new InetSocketAddress(InetAddress.getLoopbackAddress(), 0), 0);
            server.createContext("/", exchange -> {
                RECEIVED.add(new Received(exchange.getRequestMethod(), exchange.getRequestURI().getPath(),
                        exchange.getRequestHeaders().getFirst("Authorization"),
                        new String(exchange.getRequestBody().readAllBytes(), StandardCharsets.UTF_8)));
                byte[] answer = REJECTED.getBytes(StandardCharsets.UTF_8);
                exchange.getResponseHeaders().add("Content-Type", "application/json");
                exchange.sendResponseHeaders(400, answer.length);
                exchange.getResponseBody().write(answer);
                exchange.close();
            });
            server.start();
            return server;
        } catch (IOException ex) {
            throw new IllegalStateException(ex);
        }
    }
}
