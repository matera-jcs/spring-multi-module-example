package com.example.modulob;

import com.example.moduloa.ModuloAJsonSupport;
import java.time.Clock;
import java.time.Instant;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.stereotype.Service;

@Service
@EnableConfigurationProperties(ModuloBProperties.class)
public class ModuloBService {

    private final ModuloBProperties properties;
    private final ModuloAJsonSupport jsonSupport;
    private final Clock clock;

    public ModuloBService(ModuloBProperties properties, ModuloAJsonSupport jsonSupport) {
        this.properties = properties;
        this.jsonSupport = jsonSupport;
        this.clock = Clock.systemUTC();
    }

    public ModuloBResult process(String name) {
        return new ModuloBResult(properties.prefix() + ", " + name + "!", Instant.now(clock));
    }

    public String describeAsJson(String name) {
        return jsonSupport.toJson(process(name));
    }
}
