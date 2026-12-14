package com.example.moduloa;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Component;

/**
 * Thin wrapper over Jackson 2 {@link ObjectMapper}.
 * <p>
 * Upgrade hotspot: Spring Boot 4 moves to Jackson 3 (package {@code tools.jackson},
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
        } catch (JsonProcessingException e) {
            // Generic message: never leak internals to callers
            throw new IllegalArgumentException("Could not serialize value", e);
        }
    }
}
