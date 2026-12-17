package com.example.moduloc;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.resttestclient.TestRestTemplate;
import org.springframework.boot.resttestclient.autoconfigure.AutoConfigureTestRestTemplate;
import org.springframework.boot.test.context.SpringBootTest;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@AutoConfigureTestRestTemplate
class ModuloCApplicationTests {

    @Autowired
    TestRestTemplate rest;

    @Test
    void worksEndToEndAcrossModules() {
        var response = rest.getForEntity("/api/modulo-c?name=Jean", String.class);
        assertThat(response.getStatusCode().is2xxSuccessful()).isTrue();
        assertThat(response.getBody()).contains("Hello, Jean!");
    }

    @Test
    void openApiDocsAreExposedBySpringdoc() {
        assertThat(rest.getForEntity("/v3/api-docs", String.class).getStatusCode().is2xxSuccessful()).isTrue();
    }
}
