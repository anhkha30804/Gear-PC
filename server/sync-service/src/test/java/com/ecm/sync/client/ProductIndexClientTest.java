package com.ecm.sync.client;

import com.ecm.common.exception.ExternalServiceException;
import com.ecm.sync.entity.ProductDocument;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpMethod;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;

import java.util.List;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.content;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.method;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withServerError;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

class ProductIndexClientTest {

    private static final String INDEX = "http://index/indexes/products";
    private static final UUID ID = UUID.fromString("00000000-0000-4000-8000-0000000000a1");
    private static final UUID OTHER = UUID.fromString("00000000-0000-4000-8000-0000000000a2");

    private MockRestServiceServer server;
    private ProductIndexClient client;

    @BeforeEach
    void setUp() {
        RestClient.Builder builder = RestClient.builder().baseUrl("http://index");
        server = MockRestServiceServer.bindTo(builder).build();
        client = new ProductIndexClient(builder.build());
    }

    private void answer(HttpMethod method, String url, String requestJson, String responseJson) {
        var request = server.expect(requestTo(url)).andExpect(method(method));
        if (requestJson != null) {
            request.andExpect(content().json(requestJson));
        }
        request.andRespond(withSuccess(responseJson, MediaType.APPLICATION_JSON));
    }

    private void settingsAreApplied() {
        answer(HttpMethod.PATCH, INDEX + "/settings", null, "{\"taskUid\":1,\"status\":\"enqueued\"}");
        answer(HttpMethod.GET, "http://index/tasks/1", null, "{\"uid\":1,\"status\":\"succeeded\",\"error\":null}");
    }

    @Test
    void theFirstWriteAppliesTheSettingsAndLaterOnesDoNotRepeatThem() {
        settingsAreApplied();
        answer(HttpMethod.POST, INDEX + "/documents?primaryKey=id", "[{\"id\":\"" + ID + "\",\"inStock\":true,\"prices\":[5]}]", "{\"taskUid\":2}");
        answer(HttpMethod.POST, INDEX + "/documents/delete-batch", "[\"" + ID + "\"]", "{\"taskUid\":3}");

        assertThat(client.save(ProductDocument.builder().id(ID.toString()).inStock(true).prices(List.of(5L)).build())).isEqualTo(2);
        assertThat(client.delete(ID)).isEqualTo(3);
        server.verify();
    }

    @Test
    void settingsThatCouldNotBeAppliedAreTriedAgain() {
        server.expect(requestTo(INDEX + "/settings")).andRespond(withServerError());
        settingsAreApplied();

        assertThatThrownBy(client::applySettings).isInstanceOf(ExternalServiceException.class);
        client.applySettings();
        server.verify();
    }

    @Test
    void waitsUntilAQueuedWriteIsDone() {
        answer(HttpMethod.GET, "http://index/tasks/7", null, "{\"status\":\"enqueued\"}");
        answer(HttpMethod.GET, "http://index/tasks/7", null, "{\"status\":\"processing\"}");
        answer(HttpMethod.GET, "http://index/tasks/7", null, "{\"status\":\"succeeded\"}");

        client.await(7);
        server.verify();
    }

    @Test
    void aWriteTheIndexRefusedIsAnErrorWithItsReason() {
        answer(HttpMethod.GET, "http://index/tasks/7", null, "{\"status\":\"failed\",\"error\":{\"message\":\"bad document\",\"code\":\"x\"}}");

        assertThatThrownBy(() -> client.await(7)).isInstanceOf(ExternalServiceException.class).hasMessageContaining("bad document");
    }

    @Test
    void readsEveryPageOfTheMatchingIds() {
        settingsAreApplied();
        answer(HttpMethod.POST, INDEX + "/documents/fetch", "{\"offset\":0,\"filter\":\"brandId = \\\"" + OTHER + "\\\"\"}",
                "{\"results\":[{\"id\":\"" + ID + "\"}],\"offset\":0,\"limit\":1000,\"total\":2}");
        answer(HttpMethod.POST, INDEX + "/documents/fetch", "{\"offset\":1}",
                "{\"results\":[{\"id\":\"" + OTHER + "\"}],\"offset\":1,\"limit\":1000,\"total\":2}");

        assertThat(client.findIdsByBrand(OTHER)).containsExactly(ID, OTHER);
        server.verify();
    }

    @Test
    void renamesABrandWithoutTouchingTheOtherFields() {
        settingsAreApplied();
        answer(HttpMethod.PUT, INDEX + "/documents?primaryKey=id", "[{\"id\":\"" + ID + "\",\"brandName\":\"ROG\"}]", "{\"taskUid\":4}");

        assertThat(client.updateBrandName(List.of(ID), "ROG")).isEqualTo(4);
        server.verify();
    }
}
