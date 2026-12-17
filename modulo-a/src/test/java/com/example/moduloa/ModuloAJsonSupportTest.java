package com.example.moduloa;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.Map;
import org.junit.jupiter.api.Test;
import tools.jackson.databind.json.JsonMapper;

class ModuloAJsonSupportTest {

    private final ModuloAJsonSupport jsonSupport = new ModuloAJsonSupport(JsonMapper.builder().build());

    @Test
    void serializesMapToJson() {
        assertThat(jsonSupport.toJson(Map.of("a", 1))).isEqualTo("{\"a\":1}");
    }
}
