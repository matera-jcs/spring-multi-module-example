# Workflow: review-spring-boot-guides-workflow.md
- **Dados de entrada**
    - **spring-boot-versions-to-upgrade:** 3.3, 3.4, 3.5, 4.0, 4.1, 4.2
    - **project-dir:** /workspace/build/54B590CD0B4402BC/project/modulo-a

---

## Sessão: Preparação

### [Preparação] P1: Preparação: Preparar e injetar as revisões de guias por versão
#### Status: ✅ SUCESSO
#### Ações Realizadas
   - Ordenei as versões `3.3, 3.4, 3.5, 4.0, 4.1, 4.2` (já crescentes) e montei o array de etapas-modelo: Release Notes para todas as 6 versões e Migration Guide apenas para a `Major.0` (4.0).
   - Executei `orchestration-steps-controller.py --add-steps ... --before E3` → `SUCESSO`, 7 etapas inseridas: E2-v3.3, E2-v3.4, E2-v3.5, E1-v4.0, E2-v4.0, E2-v4.1, E2-v4.2.
#### Dados Gerados
   - Etapas concretas injetadas no estado de execução antes da âncora E3, na ordem crescente das versões.
#### Alterações
   - Nenhuma alteração no projeto.
#### Justificativa
   - Rastreabilidade e retomada granular das revisões por versão, conforme desenho do sub-processo.
#### Erros
   - Nenhum.

---

## Sessão: Execuções

### [Execuções] E2-v3.3: Revisão do Release Notes do Spring Boot 3.3
#### Status: ✅ SUCESSO
#### Ações Realizadas
   - Li `references/springboot/Spring-Boot-3.3-Release-Notes.asciidoc` (309 linhas) e extraí mudanças: Jersey observability, remoção de gestão do Dropwizard Metrics, Prometheus Client 1.x, Flyway 10, Infinispan 15, git-commit-id plugin, Native Build Tools, CDS/jarmode `tools`, observability/Pulsar/Brave/Zipkin, Security JWT auto-config, service connections, virtual threads/websockets, Batch, Base64 resources, SBOM endpoint, upgrades de dependências, misc e deprecações (`@ServletEndpoint`/`@ControllerEndpoint`/`@RestControllerEndpoint`, layertools, customizers Zipkin, `layers`).
   - Confrontei cada mudança com os recursos efetivamente usados pelo módulo: `pom.xml` (apenas `spring-boot-starter-json` e `spring-boot-starter-test`, sem plugin/properties próprios), `src/main` (1 classe com `@Component` + Jackson `ObjectMapper`) e `src/test` (1 teste JUnit/AssertJ). Não existem arquivos de configuração (.yml/.properties) no módulo.
#### Dados Gerados
   - Nenhum parâmetro de saída.
#### Alterações
   - Nenhuma necessária: nenhum dos recursos afetados pelo Release Notes 3.3 é utilizado pelo módulo (sem Jersey, Dropwizard, Prometheus, Flyway, Infinispan, git-commit-id, native build tools, configuração de layers/jarmode, Pulsar, Security, Batch, Actuator customizado, WebSockets nem endpoints `@*Endpoint`).
#### Justificativa
   - Escopo de atuação exige aplicar apenas mudanças que impactam recursos efetivamente usados; o módulo é um utilitário JSON mínimo.
#### Erros
   - Nenhum.

---

### [Execuções] E2-v3.4: Revisão do Release Notes do Spring Boot 3.4
#### Status: ✅ SUCESSO
#### Ações Realizadas
   - Li `references/springboot/Spring-Boot-3.4-Release-Notes.asciidoc` (603 linhas) e extraí as mudanças com potencial impacto: factories de RestClient/RestTemplate e redirects, Apache HttpClient/Envoy, validação `@Valid` aninhada em `@ConfigurationProperties`, mudança de semântica de `@ConditionalOnBean/@ConditionalOnMissingBean` com `annotation`, graceful shutdown padrão, builder Paketo tiny, `DynamicPropertyRegistry` com Testcontainers, `@AutoConfigureTestDatabase`, modelo de acesso a endpoints Actuator (`enabled-by-default` → `access`), `EndpointExposure.CLOUD_FOUNDRY`, HtmlUnit 4.5, Selenium HtmlUnit, webjars-locator-lite, remoção de gestão do OkHttp, Netty em native image, deprecação de `@MockBean/@SpyBean`, Tomcat APR, mapas YAML vazios, remoção de APIs deprecadas em 3.2, logging estruturado, `@Fallback`, ClientHttpRequestFactoryBuilder, observabilidade, AssertJ/MockMvc, Pulsar, Couchbase, FreeMarker, ActiveMQ, metadata de configuração, build-image, Docker Compose/Testcontainers, Actuator, upgrades de dependências e deprecações 3.4.
   - Confrontei com o uso real do módulo (`pom.xml`: apenas `spring-boot-starter-json` e `spring-boot-starter-test`; `src/main`: 1 `@Component` com Jackson `ObjectMapper`; `src/test`: 1 teste JUnit/AssertJ instanciando `new ObjectMapper()`; sem arquivos de configuração).
#### Dados Gerados
   - Nenhum parâmetro de saída.
#### Alterações
   - Nenhuma necessária: nenhum recurso listado é utilizado pelo módulo. O teste não usa `@MockBean`/`@SpyBean` nem Testcontainers; não há `@ConfigurationProperties`, Actuator, web server, YAML/properties, plugins do build nem libs impactadas.
#### Justificativa
   - Aplicação restrita aos recursos efetivamente usados, conforme diretriz da etapa.
#### Erros
   - Nenhum.

---

### [Execuções] E2-v3.5: Revisão do Release Notes do Spring Boot 3.5
#### Status: ✅ SUCESSO
#### Ações Realizadas
   - Li `references/springboot/Spring-Boot-3.5-Release-Notes.asciidoc` (639 linhas): `spring-boot-parent` não publicado, heapdump `access=NONE`, aperto de booleanos `.enabled`, validação de nomes de perfil, redirects no `TestRestTemplate`, remoção do alias `taskExecutor`, propriedades Groovy, Redis URL, Prometheus Pushgateway, nativeTest, ECS nested, Pulsar 4.x, Couchbase Capella, condições de bean com genéricos, remoção de deprecadas da 3.3, anotações de registro Servlet/Filter, `env:` de múltiplas propriedades, logging estruturado, `ClientHttpConnectorBuilder`, SSL em service connections, task decoration, `spring.task.execution.mode`, OpenTelemetry, Batch, configuration-processor, OAuth2 granular, `bootstrapExecutor`, Liquibase, Vibur, Buildpacks Noble, Quartz via Actuator, métricas SSL, mappings, upgrades de dependências e deprecações 3.5.
   - Confrontei com o uso do módulo: só `spring-boot-starter-json`/`spring-boot-starter-test`; 1 `@Component` com `tools.jackson.databind.ObjectMapper`; 1 teste JUnit/AssertJ; nenhum arquivo de configuração, nenhum método `@Bean`, nenhum Actuator/Testcontainers/Web/Redis/etc.
#### Dados Gerados
   - Nenhum parâmetro de saída.
#### Alterações
   - Nenhuma necessária: nenhum recurso impactado é utilizado (inclusive o `<parent>` do projeto é `spring-boot-starter-parent`, não o `spring-boot-parent` removido).
#### Justificativa
   - Escopo restrito aos recursos efetivamente usados pelo módulo.
#### Erros
   - Nenhum.

---

### [Execuções] E1-v4.0: Revisão do Migration Guide do Spring Boot 4.0
#### Status: ✅ SUCESSO
#### Ações Realizadas
   - Analisei `references/springboot/Spring-Boot-4.0-Migration-Guide.asciidoc` (1508 linhas), com foco em "Module Dependencies"/"Starters" e "Upgrading Jackson".
   - Confirmei que o módulo usa Jackson via `tools.jackson.databind.ObjectMapper`, captura exceção de serialização e possui testes com tecnologia Jackson.
   - Verifiquei que não há arquivos `.yml`, `.yaml`, `.properties`, Actuator, Web/Jersey/Tomcat, Data/Messaging/IO, Mockito, `@SpringBootTest`, `@MockBean`/`@SpyBean`, `@PropertyMapping`, plugins de build ou configurações de loader impactadas pelas demais seções.
#### Dados Gerados
   - Nenhum parâmetro de saída.
#### Alterações
   - Substituí `spring-boot-starter-json` por `spring-boot-starter-jackson` em `modulo-a/pom.xml`, seguindo o starter indicado para a tecnologia Jackson no Spring Boot 4.
   - Substituí `spring-boot-starter-test` por `spring-boot-starter-jackson-test` com escopo `test` em `modulo-a/pom.xml`, usando o companion de teste de Jackson; esse starter traz transitivamente a infraestrutura de teste.
   - Em `ModuloAJsonSupport.java`, troquei `tools.jackson.core.JsonProcessingException`, que não existe no artefato local `jackson-core:3.1.9`, por `tools.jackson.core.JacksonException`, mantendo o wrapping em `IllegalArgumentException` para exceções de serialização.
   - Atualizei comentário Javadoc obsoleto de "Jackson 2" para "Jackson 3".
#### Justificativa
   - As mudanças do Migration Guide 4.0 que impactam o módulo são a renomeação/harmonização do starter para Jackson e a migração Jackson 2 para Jackson 3; nenhuma outra seção afeta os recursos efetivamente usados pelo módulo.
#### Erros
   - Nenhum.

---

### [Execuções] E2-v4.0: Revisão do Release Notes do Spring Boot 4.0
#### Status: ✅ SUCESSO
#### Ações Realizadas
   - Analisei `references/springboot/Spring-Boot-4.0-Release-Notes.asciidoc` (278 linhas): Upgrading from 3.5, Gradle 9, HTTP Service Clients, API Versioning, JmsClient, Task Decoration, OpenTelemetry, configuration metadata, SSL, MongoDB, Kotlin serialization, RestTestClient, Redis, dependency upgrades, miscellaneous e deprecations.
   - Confrontei com o módulo atual: `spring-boot-starter-jackson`, `spring-boot-starter-jackson-test`, uma classe `@Component` usando `tools.jackson.databind.ObjectMapper`/`tools.jackson.core.JacksonException` e um teste JUnit/AssertJ; sem configuração Actuator, Web, SSL, MongoDB, Redis, Kafka/JMS, Kotlin, Gradle, Mockito/SpringBootTest ou Jackson 2.
#### Dados Gerados
   - Nenhum parâmetro de saída.
#### Alterações
   - Nenhuma alteração adicional foi necessária nesta etapa: a mudança de relevo do Release Notes 4.0 para este módulo é Jackson 3, já tratada no Migration Guide da versão 4.0; Jackson 2 está apenas como suporte deprecated e não é usado.
#### Justificativa
   - As demais novidades/quebras do Release Notes 4.0 não se aplicam aos recursos efetivamente usados pelo módulo.
#### Erros
   - Nenhum.

---

### [Execuções] E2-v4.1: Revisão do Release Notes do Spring Boot 4.1
#### Status: ✅ SUCESSO
#### Ações Realizadas
   - Analisei `references/springboot/Spring-Boot-4.1-Release-Notes.asciidoc` (481 linhas): remoção de deprecated da 4.0, Derby, layertools, skipTests/AOT, Spring Data JPA, Tomcat, Reactor HTTP clients, requisitos mínimos, gRPC, Jackson, configuração de factory, HTTP clients, observabilidade, RabbitMQ Streams, Log4j, LDAP, JMS, Docker Compose, OAuth2, MongoDB/Batch, Redis, Actuator, plugins Gradle/Maven, Spock, upgrades de dependências e deprecations.
   - Verifiquei o módulo após E1-v4.0: usa apenas starters Jackson/Jackson-test, uma classe `@Component` com `tools.jackson.databind.ObjectMapper`/`tools.jackson.core.JacksonException`, teste JUnit/AssertJ, sem configuração, sem Jackson customizer/factory properties, sem Maven/Gradle plugin próprio, HTTP clients, Actuator, Data/JMS/Kafka/RabbitMQ, LDAP, gRPC, Spock ou Testcontainers.
#### Dados Gerados
   - Nenhum parâmetro de saída.
#### Alterações
   - Nenhuma alteração necessária: as novidades de Jackson 4.1 são propriedades de auto-configuração e customizers de factory não usados pelo módulo; demais mudanças não se aplicam aos recursos efetivamente usados.
#### Justificativa
   - A etapa exige aplicar apenas mudanças que impactem recursos efetivamente utilizados; o módulo é mínimo e já está alinhado ao starter Jackson 3 do Boot 4.0.
#### Erros
   - Nenhum.

---

### [Execuções] E2-v4.2: Revisão do Release Notes do Spring Boot 4.2
#### Status: ✅ SUCESSO
#### Ações Realizadas
   - Analisei `references/springboot/Spring-Boot-4.2-Release-Notes.asciidoc` (527 linhas): deprecações removidas da 4.0, deprecação de `RestTemplate`/`TestRestTemplate`, Pulsar, AMQP 0.9, forwarded headers, Tomcat, Buildpacks/Spring Cloud Bindings, LDAP, Redis, WebFlux multipart, SSL bundle, collections/config properties, Janino, Micrometer, AMQP 1.0, placeholders, migrator, startup, observabilidade, GraphQL, Maven plugin test classpath, dependency upgrades e deprecations.
   - Confrontei com o módulo após revisões anteriores: `spring-boot-starter-jackson` e `spring-boot-starter-jackson-test`, uma classe `@Component` com `tools.jackson.databind.ObjectMapper`/`tools.jackson.core.JacksonException`, um teste JUnit Jupiter/AssertJ com `new ObjectMapper()`; nenhum arquivo de configuração ou uso de `RestTemplate`, Pulsar, AMQP, Tomcat/Web, Buildpacks, LDAP, Redis, WebFlux, SSL, Janino, Micrometer, `@ConfigurationProperties`, Maven plugin `run/start` ou APIs deprecadas em 4.0.
#### Dados Gerados
   - Nenhum parâmetro de saída.
#### Alterações
   - Nenhuma alteração necessária para 4.2: as mudanças listadas não atingem os recursos usados pelo módulo; o teste usa apenas JUnit Jupiter/AssertJ e Jackson, sem as APIs de `RestTemplate`/`TestRestTemplate` deprecadas.
#### Justificativa
   - Escopo da etapa é aplicar apenas mudanças que impactem o módulo; nenhuma mudança 4.2 é aplicável aqui.
#### Erros
   - Nenhum.

---

### [Execuções] E3: Execuções: Concluir a revisão de guias
#### Status: ✅ SUCESSO
#### Ações Realizadas
   - Confirmei no estado de execução que `P1` e todas as etapas expandidas para `3.3, 3.4, 3.5, 4.0, 4.1, 4.2` estão `DONE`: `E2-v3.3`, `E2-v3.4`, `E2-v3.5`, `E1-v4.0`, `E2-v4.0`, `E2-v4.1` e `E2-v4.2`.
   - Confirmei no relatório as entradas correspondentes às sete revisões expandidas.
#### Dados Gerados
   - Nenhum parâmetro de saída.
#### Alterações
   - Nenhuma alteração adicional foi necessária nesta etapa de conclusão. Alterações anteriores da revisão já foram aplicadas em `modulo-a/pom.xml` e `ModuloAJsonSupport.java`.
#### Justificativa
   - Todas as revisões de guias aplicáveis ao módulo foram processadas; o sub-processo pode ser encerrado.
#### Erros
   - Nenhum.

---

## Considerações Finais

- Subprocesso concluído com sucesso: todas as revisões de Migration Guide e Release Notes para as versões `3.3, 3.4, 3.5, 4.0, 4.1, 4.2` foram processadas.
- Alterações aplicadas durante a revisão: em `modulo-a/pom.xml`, substituição de `spring-boot-starter-json` por `spring-boot-starter-jackson` e inclusão de `spring-boot-starter-jackson-test` em escopo `test`; em `ModuloAJsonSupport.java`, substituição de `tools.jackson.core.JsonProcessingException` por `tools.jackson.core.JacksonException` na importação e no `catch`, com atualização do comentário para Jackson 3.
- Nenhuma ação manual foi exigida pelo subprocesso.

---
