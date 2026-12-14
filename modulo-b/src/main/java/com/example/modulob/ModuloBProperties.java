package com.example.modulob;

import jakarta.validation.constraints.NotBlank;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.validation.annotation.Validated;

/** Bound from {@code greeting.*}. Constructor binding is implicit for single-constructor records. */
@Validated
@ConfigurationProperties(prefix = "greeting")
public record ModuloBProperties(@NotBlank String prefix) {

    public ModuloBProperties {
        if (prefix == null) {
            prefix = "Hello";
        }
    }
}
