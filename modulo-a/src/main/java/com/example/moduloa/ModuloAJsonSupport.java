package com.example.moduloa;

import tools.jackson.core.JacksonException;
import tools.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Component;

/**
 * Thin wrapper over Jackson 3 {@link ObjectMapper}.
 * <p>
 * Upgrade hotspot: Spring Boot 4 uses Jackson 3 (package {@code tools.jackson},
 * unchecked exceptions, {@code JsonMapper}).
 */
@Component
public class ModuloAJsonSupport {

    private final ObjectMapper objectMapper;

    public ModuloAJsonSupport(ObjectMapper objectMapper) {
        this.objectMapper = objectMapper;
    }

    public String toJson(Object value) {
        try {
            return objectMapper.writeValueAsString(value);
        } catch (JacksonException e) {
            // Generic message: never leak internals to callers
            throw new IllegalArgumentException("Could not serialize value", e);
        }
    }
}
