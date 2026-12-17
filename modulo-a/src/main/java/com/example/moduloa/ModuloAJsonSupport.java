package com.example.moduloa;

import org.springframework.stereotype.Component;
import tools.jackson.core.JacksonException;
import tools.jackson.databind.json.JsonMapper;

/**
 * Thin wrapper over Jackson 3 {@link JsonMapper}.
 * <p>
 * Spring Boot 4 uses Jackson 3, whose serialization errors are unchecked.
 */
@Component
public class ModuloAJsonSupport {

    private final JsonMapper jsonMapper;

    public ModuloAJsonSupport(JsonMapper jsonMapper) {
        this.jsonMapper = jsonMapper;
    }

    public String toJson(Object value) {
        try {
            return jsonMapper.writeValueAsString(value);
        } catch (JacksonException e) {
            throw new IllegalArgumentException("Could not serialize value", e);
        }
    }
}
