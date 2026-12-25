package com.ecm.search.client;

import com.ecm.common.exception.ExternalServiceException;
import com.ecm.search.client.ProductIndexClient.Matching;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.content;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withServerError;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

class ProductIndexClientTest {

    private MockRestServiceServer server;
    private ProductIndexClient client;

    @BeforeEach
    void setUp() {
        RestClient.Builder builder = RestClient.builder().baseUrl("http://index");
        server = MockRestServiceServer.bindTo(builder).build();
        client = new ProductIndexClient(builder.build());
    }

    @Test
    void asksForThePageCountedFromOneAndReadsTheHits() {
        server.expect(requestTo("http://index/indexes/products/search"))
                .andExpect(content().json("""
                        {"q":"rtx","filter":["inStock = true"],"matchingStrategy":"all","page":3,"hitsPerPage":20}
                        """))
                .andRespond(withSuccess("""
                        {"hits":[{"id":"00000000-0000-4000-8000-0000000000a1","name":"RTX 4070","brandName":"Asus",
                                  "minPrice":7000000,"maxPrice":null,"inStock":true}],
                         "query":"rtx","processingTimeMs":1,"hitsPerPage":20,"page":3,"totalPages":3,"totalHits":41}
                        """, MediaType.APPLICATION_JSON));

        ProductIndexClient.Result result = client.search("rtx", List.of("inStock = true"), Matching.ALL, 2, 20);

        assertThat(result.totalHits()).isEqualTo(41);
        assertThat(result.hits()).singleElement().satisfies(hit -> {
            assertThat(hit.name()).isEqualTo("RTX 4070");
            assertThat(hit.minPrice()).isEqualTo(7_000_000L);
            assertThat(hit.maxPrice()).isNull();
            assertThat(hit.inStock()).isTrue();
        });
        server.verify();
    }

    @Test
    void anIndexThatDoesNotAnswerIsAnUnavailableService() {
        server.expect(requestTo("http://index/indexes/products/search")).andRespond(withServerError());

        assertThatThrownBy(() -> client.search("rtx", List.of(), Matching.ALL, 0, 20)).isInstanceOf(ExternalServiceException.class);
    }
}
