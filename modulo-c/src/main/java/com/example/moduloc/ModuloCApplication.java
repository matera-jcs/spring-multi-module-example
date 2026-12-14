package com.example.moduloc;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

// Base package "com.example" so components of the sibling modules are scanned too.
@SpringBootApplication(scanBasePackages = "com.example")
public class ModuloCApplication {

    public static void main(String[] args) {
        SpringApplication.run(ModuloCApplication.class, args);
    }
}
