package com.example.moduloa;

import static org.assertj.core.api.Assertions.assertThat;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.Map;
import org.junit.jupiter.api.Test;

class ModuloAJsonSupportTest {

    private final ModuloAJsonSupport jsonSupport = new ModuloAJsonSupport(new ObjectMapper());

    @Test
    void serializesMapToJson() {
        assertThat(jsonSupport.toJson(Map.of("a", 1))).isEqualTo("{\"a\":1}");
    }
}
