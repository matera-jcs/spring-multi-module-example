package com.example.modulob;

import static org.assertj.core.api.Assertions.assertThat;

import com.example.moduloa.ModuloAJsonSupport;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.SerializationFeature;
import com.fasterxml.jackson.datatype.jsr310.JavaTimeModule;
import org.junit.jupiter.api.Test;

class ModuloBServiceTest {

    private final ObjectMapper mapper = new ObjectMapper()
            .registerModule(new JavaTimeModule())
            .disable(SerializationFeature.WRITE_DATES_AS_TIMESTAMPS);
    private final ModuloBService service =
            new ModuloBService(new ModuloBProperties("Olá"), new ModuloAJsonSupport(mapper));

    @Test
    void buildsGreetingMessage() {
        assertThat(service.greet("Maria").message()).isEqualTo("Olá, Maria!");
    }

    @Test
    void rendersGreetingAsJson() {
        assertThat(service.greetAsJson("Maria")).contains("\"message\":\"Olá, Maria!\"");
    }
}
