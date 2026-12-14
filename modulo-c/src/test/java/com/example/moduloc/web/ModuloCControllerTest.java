package com.example.moduloc.web;

import static org.mockito.BDDMockito.given;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.example.moduloc.config.ModuloCSecurityConfig;
import com.example.modulob.ModuloBResult;
import com.example.modulob.ModuloBService;
import java.time.Instant;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.context.annotation.Import;
import org.springframework.test.web.servlet.MockMvc;

@WebMvcTest(ModuloCController.class)
@Import({ModuloCSecurityConfig.class, ModuloCExceptionHandler.class})
class ModuloCControllerTest {

    @Autowired
    MockMvc mockMvc;

    @MockBean // removed in Spring Boot 4 -> @MockitoBean (org.springframework.test.context.bean.override.mockito)
    ModuloBService greetingService;

    @Test
    void returnsGreeting() throws Exception {
        given(greetingService.greet("Maria"))
                .willReturn(new ModuloBResult("Hello, Maria!", Instant.parse("2026-01-01T00:00:00Z")));

        mockMvc.perform(get("/api/greetings").param("name", "Maria"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.message").value("Hello, Maria!"))
                .andExpect(header().string("X-Frame-Options", "DENY"))
                .andExpect(header().exists("Content-Security-Policy"));
    }

    @Test
    void rejectsMaliciousInputWithGenericError() throws Exception {
        mockMvc.perform(get("/api/greetings").param("name", "<script>alert(1)</script>"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.detail").value("Invalid request"));
    }
}
