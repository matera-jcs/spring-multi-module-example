package com.example.moduloc;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.resttestclient.autoconfigure.AutoConfigureRestTestClient;
import org.springframework.test.web.servlet.client.RestTestClient;

@AutoConfigureRestTestClient
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class ModuloCApplicationTests {

    @Autowired
    RestTestClient client;

    @Test
    void worksEndToEndAcrossModules() {
        var result = client.get()
                .uri("/api/modulo-c?name=Jean")
                .exchange()
                .expectStatus().is2xxSuccessful()
                .expectBody(String.class)
                .returnResult();
        assertThat(result.getResponseBody()).contains("Hello, Jean!");
    }

    @Test
    void openApiDocsAreExposedBySpringdoc() {
        client.get()
                .uri("/v3/api-docs")
                .exchange()
                .expectStatus().is2xxSuccessful()
                .expectBody(Void.class);
    }
}
