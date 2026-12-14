package com.example.moduloc.web;

import com.example.modulob.ModuloBResult;
import com.example.modulob.ModuloBService;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/modulo-c")
@Validated
public class ModuloCController {

    private final ModuloBService moduloBService;

    public ModuloCController(ModuloBService moduloBService) {
        this.moduloBService = moduloBService;
    }

    // Allow-list validation of user input (no injection / XSS payloads reach the service)
    @GetMapping
    public ModuloBResult process(@RequestParam
                          @NotBlank
                          @Size(max = 50)
                          @Pattern(regexp = "^[\\p{L} .'-]+$") String name) {
        return moduloBService.process(name);
    }
}
