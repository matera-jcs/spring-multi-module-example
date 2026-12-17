package com.example.modulob;

import static org.assertj.core.api.Assertions.assertThat;

import com.example.moduloa.ModuloAJsonSupport;
import tools.jackson.databind.ObjectMapper;
import tools.jackson.databind.cfg.DateTimeFeature;
import tools.jackson.databind.json.JsonMapper;
import org.junit.jupiter.api.Test;

class ModuloBServiceTest {

    private final ObjectMapper mapper = JsonMapper.builder()
            .disable(DateTimeFeature.WRITE_DATES_AS_TIMESTAMPS)
            .build();
    private final ModuloBService service =
            new ModuloBService(new ModuloBProperties("Olá"), new ModuloAJsonSupport(mapper));

    @Test
    void buildsMessage() {
        assertThat(service.process("Maria").message()).isEqualTo("Olá, Maria!");
    }

    @Test
    void rendersResultAsJson() {
        assertThat(service.describeAsJson("Maria")).contains("\"message\":\"Olá, Maria!\"");
    }
}
