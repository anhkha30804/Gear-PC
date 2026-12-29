package com.ecm.gateway;

import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.AfterAll;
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

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.UUID;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.Mockito.when;

/** The web talks to the chat agent under /ai-service, and the answer has to arrive while it is being written. */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT, properties = "eureka.client.enabled=false")
class AiRouteTest {

    private static final CountDownLatch FIRST_EVENT_READ = new CountDownLatch(1);
    private static final HttpServer AGENT = startAgent();

    @LocalServerPort
    private int port;
    @MockitoBean
    private JwtDecoder jwtDecoder;
    @MockitoBean(answers = Answers.RETURNS_DEEP_STUBS)
    private StringRedisTemplate redisTemplate;

    @DynamicPropertySource
    static void agent(DynamicPropertyRegistry registry) {
        registry.add("AI_AGENT_URL", () -> "http://127.0.0.1:" + AGENT.getAddress().getPort());
    }

    @AfterAll
    static void stopAgent() {
        AGENT.stop(0);
    }

    @Test
    void eventsArriveBeforeTheAnswerIsFinished() throws Exception {
        when(jwtDecoder.decode("customer-token")).thenReturn(Jwt.withTokenValue("customer-token").header("alg", "none")
                .claim("accountId", UUID.randomUUID().toString()).claim("role", "CUSTOMER").build());

        HttpResponse<InputStream> response = send("Bearer customer-token");

        assertEquals(200, response.statusCode());
        try (BufferedReader events = new BufferedReader(new InputStreamReader(response.body(), StandardCharsets.UTF_8))) {
            // The agent sends the second event only after this one was read: a gateway that buffers would hang here
            assertEquals("data: /api/v1/chat", events.readLine());
            FIRST_EVENT_READ.countDown();
            assertEquals("", events.readLine());
            assertEquals("data: done", events.readLine());
        }
    }

    @Test
    void aVisitorIsStoppedAtTheGateway() throws Exception {
        assertEquals(401, send(null).statusCode());
    }

    private HttpResponse<InputStream> send(String authorization) throws Exception {
        HttpRequest.Builder request = HttpRequest
                .newBuilder(URI.create("http://127.0.0.1:" + port + "/ai-service/api/v1/chat"))
                .timeout(Duration.ofSeconds(20))
                .POST(HttpRequest.BodyPublishers.ofString("{}"))
                .header("Content-Type", "application/json");
        if (authorization != null) {
            request.header("Authorization", authorization);
        }
        return HttpClient.newHttpClient().send(request.build(), HttpResponse.BodyHandlers.ofInputStream());
    }

    private static HttpServer startAgent() {
        try {
            HttpServer server = HttpServer.create(new InetSocketAddress(InetAddress.getLoopbackAddress(), 0), 0);
            server.createContext("/", exchange -> {
                exchange.getResponseHeaders().add("Content-Type", "text/event-stream");
                exchange.sendResponseHeaders(200, 0);
                try (OutputStream body = exchange.getResponseBody()) {
                    body.write(("data: " + exchange.getRequestURI().getPath() + "\n\n").getBytes(StandardCharsets.UTF_8));
                    body.flush();
                    if (FIRST_EVENT_READ.await(10, TimeUnit.SECONDS)) {
                        body.write("data: done\n\n".getBytes(StandardCharsets.UTF_8));
                    }
                } catch (InterruptedException ex) {
                    Thread.currentThread().interrupt();
                }
            });
            server.start();
            return server;
        } catch (IOException ex) {
            throw new IllegalStateException(ex);
        }
    }
}
