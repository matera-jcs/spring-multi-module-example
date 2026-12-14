# Workflow — update-dependencies (Atualização de dependências internas e externas vinculadas ao Spring)

**Este arquivo não deve ser lido diretamente pelo agente.**
As etapas são entregues uma a uma pelo script `orchestration-steps-controller.py`, dirigido pelo `workflow-executor`.

## Objetivo do Workflow

Este sub-processo atualiza as dependências de **um módulo** que ainda apontam para versões do
Spring incompatíveis com o alvo — e que não foram migradas pela receita do OpenRewrite. As
dependências são separadas em **internas (Matera)** e **externas (terceiros)**, porque cada
grupo segue um fluxo próprio de descoberta e atualização para uma versão compatível.

**Limites de atuação:** atue apenas sobre o módulo em `[project-dir]`. **Nunca infira nem
estime versões** — use somente versões com compatibilidade comprovada por fonte concreta e
publicadas no Nexus. **Não compile o projeto em nenhuma etapa** — a compilação (e a correção de
eventuais quebras de API) é responsabilidade do processo dono (o módulo), após todas as
atualizações.

A execução deve seguir **rigorosamente, uma etapa por vez, na ordem exata em que o controlador
as entregar**. Não antecipe, não pule, não reordene nem combine etapas, e não execute nada que
não tenha sido repassado na etapa atual. Este bloco é apenas contexto para orientar decisões
diante de imprevistos — **não** é um roteiro de execução.

---

# Sessão: Execuções

## [E1] Execuções: Identificar e classificar as dependências vinculadas ao Spring

**Objetivo** (informativo, não executável)
Levantar as dependências do `pom.xml` do módulo que ainda referenciam versões do Spring incompatíveis com o alvo e separá-las em duas listas — internas (Matera) e externas (terceiros) —, pois cada uma é atualizada por um fluxo distinto nas etapas seguintes.

**Fontes de referência**
- `[SCRIPT_SEARCH_SPRING_DEPS]`: `[SKILL_DIR]/scripts/search-libs-spring-deps.py`
- `[SCRIPT_CLASSIFY_DEPS]`: `[SKILL_DIR]/scripts/nexus-classify-deps.py`

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Execute o `[SCRIPT_SEARCH_SPRING_DEPS]` sobre `[project-dir]/pom.xml` para listar todas as dependências do ecossistema Spring declaradas no módulo.
   - Exemplo: `python3 [SKILL_DIR]/scripts/search-libs-spring-deps.py [project-dir]/pom.xml`
2. Remova da lista as dependências **já compatíveis** com o Spring alvo: compare a versão retornada com `[spring-boot-target-version]` e `[spring-framework-target-version]`, considerando apenas `Major.Minor` (descarte o patch). Compatível → remove; incompatível → mantém.
3. Para as incompatíveis, execute o `[SCRIPT_CLASSIFY_DEPS]` passando cada item como `groupId:artifactId:version` para classificá-las em internas e externas.
   - Exemplo: `python3 [SKILL_DIR]/scripts/nexus-classify-deps.py com.matera.gsx.rest:rest-client:3.0.4 org.apache.logging.log4j:log4j-api:2.19.0`
4. Defina `[internal-libs-to-upgrade]` e `[external-libs-to-upgrade]` com o resultado da classificação (cada uma `N/A` quando vazia).
5. Em erro de execução de qualquer script, registre `#### Status: ❌ ERRO` informando que não foi possível identificar as dependências vinculadas ao Spring.

**Critério de conclusão**
`[internal-libs-to-upgrade]` e `[external-libs-to-upgrade]` estão definidas (listas de `groupId:artifactId:version`, ou `N/A`), contendo apenas dependências incompatíveis com o Spring alvo.

**Parâmetros de saída**
- `[internal-libs-to-upgrade]`: lista das dependências internas (Matera) a atualizar, ou `N/A`.
- `[external-libs-to-upgrade]`: lista das dependências externas (terceiros) a atualizar, ou `N/A`.

## [E2] Execuções: Atualizar dependências internas (Matera)

**Objetivo** (informativo, não executável)
Atualizar cada dependência interna para uma versão compatível com o Spring alvo, delegando à skill `/maven-nexus-dependency-update` — que é quem descobre a versão correta (via Nexus) e edita o `pom.xml`. Esta etapa **não** adapta código-fonte: eventuais quebras de API de libs internas são corrigidas no passo de compilação/testes do módulo.

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
- Pule esta etapa (registre `#### Status: ◻️ N/A`) se `[internal-libs-to-upgrade]` for `N/A`.
1. Para **cada** dependência de `[internal-libs-to-upgrade]`, **individualmente**, delegue a um subagente anônimo (tool `#task`) a execução da skill `/maven-nexus-dependency-update`:
   - No campo `prompt`: `"Execute a skill /maven-nexus-dependency-update com o parâmetro groupId:artifactId, project-dir: [project-dir]"`.
   - No campo `description`: `Update internal dep <artifactId>`.
2. Avalie o retorno de cada dependência em **um** destes casos:
   - **Sucesso** → dependência atualizada; prossiga para a próxima.
   - **Executou mas não atualizou**: se a dependência for o `<parent>` do `pom.xml`, registre `#### Status: ❌ ERRO` (o parent precisa ser compatível com o alvo). Se **não** for o parent, adicione `<exclusions>` para as dependências transitivas do Spring que ela traga e registre `#### Status: ⚠️ WARNING` (versão possivelmente incompatível, não atualizável automaticamente).
   - **Status indeterminado** → reexecute o `#task` (máximo 3 tentativas). Após a 3ª sem status final, registre `#### Status: ❌ ERRO` com o retorno recebido.
3. Não tente descobrir versão compatível por conta própria — isso é responsabilidade exclusiva da skill.

**Critério de conclusão**
Todas as dependências de `[internal-libs-to-upgrade]` foram processadas individualmente pela skill, com desfecho registrado (atualizada, ou mantida com `<exclusions>` + `WARNING`).

**Parâmetros de saída**
- Nenhum.

## [E3] Execuções: Atualizar dependências externas (terceiros)

**Objetivo** (informativo, não executável)
Atualizar as dependências externas para versões compatíveis com a versão alvo do Spring Boot e do Spring Framework. Cada dependência pode ter os seguintes desfechos: **(a)** nova versão da mesma lib, **(b)** lib(s) substituta(s) quando a original foi descontinuada, ou **(c)** manter a original e adicionar `<exclusions>` dos pacotes Spring transitivos quando não há alternativa.

**Fontes de referência**
- `[SCRIPT_NEXUS_GET_DEP_VERSIONS]`: `[SKILL_DIR]/scripts/nexus-get-dep-versions.py` — lista as versões de uma lib publicadas no Nexus. É o **único** meio autorizado de consultar o Nexus (não use as tools do MCP Nexus).
- **MCP Context7** (tools `#resolve-library-id` / `#get-library-docs`) e **busca na web** — meios para confirmar compatibilidade quando o conhecimento interno não bastar.

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
- Pule esta etapa (registre `#### Status: ◻️ N/A`) se `[external-libs-to-upgrade]` for `N/A`.
- Para **cada** dependência `groupId:artifactId:version` de `[external-libs-to-upgrade]`, **individualmente e em sequência** (nunca em paralelo — o `pom.xml` e o `src/` do módulo são compartilhados, e edições simultâneas geram conflito), delegue a um subagente anônimo (tool `#task`) a execução do **Template de atividades** abaixo:
   - No campo `prompt`: repasse **integralmente** o texto do **Template de atividades**, substituindo cada placeholder pelo valor concreto — `dependency-info` = a lib atual (`groupId:artifactId:version`), além de `[project-dir]`, `[spring-boot-target-version]`, `[spring-framework-target-version]`, `[SKILL_DIR]` e `[WORK_DIR]`.
   - No campo `description`: `Update external dep <artifactId>`.
- Avalie o retorno de cada lib pela linha `Status Final`:
   - **`SUCESSO`** → lib tratada; prossiga para a próxima.
   - **`WARNING`** → registre `#### Status: ⚠️ WARNING` (tipicamente lib mantida com `<exclusions>`) e prossiga.
   - **`ERRO`** → registre `#### Status: ❌ ERRO` com o retorno recebido.
   - **Sem linha `Status Final`** (indeterminado) → reexecute o `#task` (máximo 3 tentativas). Após a 3ª sem status final, registre `#### Status: ❌ ERRO` com o retorno recebido.

**Template de atividades** (executado por um subagente `#task`, para **uma** biblioteca `dependency-info`)
> Repassado por valor no `prompt` do `#task`, com os placeholders já resolvidos. Execute os passos 1 a 4 na ordem; **não compile** o projeto; ao final, retorne a linha `Status Final: {SUCESSO | WARNING | ERRO}` e um resumo do que foi feito.

1. **Levantar os candidatos compatíveis** para a lib `dependency-info`:
   1. Procure versões da **própria** lib (mesmo `groupId:artifactId`) compatíveis com `[spring-boot-target-version]` e `[spring-framework-target-version]`.
   2. **Só** se a lib não tiver nenhuma versão compatível — tipicamente por estar descontinuada ou sem atualização recente — procure **biblioteca(s) substituta(s)** (geralmente a sucessora que a comunidade adotou) que entreguem a mesma funcionalidade e tenham versão compatível com o Spring alvo.
   - Liste **todos** os candidatos encontrados (lib/versões), **sem filtrar pelo contexto do projeto** — esta é uma descoberta exaustiva; a escolha é o passo 2. Se não houver nem versão compatível da lib original nem substituta, siga direto ao passo 3 pelo desfecho de exclusão.
   - **Nunca infira nem estime uma versão:** só considere candidata a versão cuja compatibilidade esteja confirmada por uma fonte concreta (release notes, matriz de compatibilidade, changelog). Pesquise nesta ordem, parando ao ter certeza — **(a)** conhecimento interno (só vale citando a fonte; trate como não-confiável tudo sobre versões do Spring próximas ou posteriores ao seu corte de conhecimento), **(b)** MCP Context7 (`#resolve-library-id` pelo `artifactId`, depois `#get-library-docs` focando em compatibilidade com o Spring), **(c)** web (doc/repositório oficial → releases/changelog → comunidade). Anote de qual fonte veio a confirmação de cada candidato (conhecimento interno / Context7 / web), para registro no resumo.

2. **Confirmar no Nexus e eleger uma versão.** Para os candidatos do passo 1:
   - Execute `[SCRIPT_NEXUS_GET_DEP_VERSIONS]` e mantenha apenas as versões que estejam, ao mesmo tempo, entre as compatíveis (passo 1) e as publicadas no Nexus — compatível só é utilizável se também existir no Nexus. Descarte versões instáveis (`-SNAPSHOT`, `-RC`, `-M`, `-alpha`, `-beta`…).
     - Exemplo: `python3 [SKILL_DIR]/scripts/nexus-get-dep-versions.py {groupId}:{artifactId}`
   - Se, após o cruzamento, nenhuma versão sobrar para nenhum candidato, trate como "sem alternativa" e siga ao passo 3 pelo desfecho de exclusão.
   - **Escolha uma** entre as que sobraram, nesta ordem de preferência:
     - Prefira **manter a lib original** a substituí-la, quando ambas forem viáveis (menor impacto no projeto).
     - Mantendo a lib original: escolha a **maior versão dentro da mesma `Major`** da versão atual (minimiza quebras de API).
     - Substituindo a lib, ou quando não houver compatível na mesma `Major`: escolha a **maior versão estável** disponível.
     - Se **mais de uma biblioteca substituta** for viável, desempate pelo uso real: analise como a lib original é usada no projeto (`[project-dir]/src/**`, `pom.xml` — imports, anotações, classes, métodos) e quais módulos Spring o projeto efetivamente consome (`mvn --non-recursive help:effective-pom` a partir de `[project-dir]`, com a saída redirecionada para `[WORK_DIR]`), e fique com a que melhor cobre esses pontos. Se o projeto **não** usa a lib original, considere apenas removê-la, sem substituta.
   - Se a versão eleita for **gerenciada pelo BOM do Spring Boot**, ela será herdada do BOM — não fixe `<version>`.

3. **Aplicar no `pom.xml`** conforme o desfecho dos passos 1–2, atualizando **todas** as ocorrências da dependência (em `<dependencies>` da raiz, `<dependencyManagement>` e `<profiles>`) e preservando `<scope>`, `<type>` e `<classifier>` quando existirem:
   - **Nova versão da mesma lib** → ajuste a `<version>` (ou remova-a, se gerenciada pelo BOM).
   - **Substituição** → troque `groupId`/`artifactId` pela(s) nova(s) lib(s) com a versão eleita (ou deixe o BOM gerenciar).
   - **Sem alternativa compatível e disponível no Nexus** → **mantenha a lib original** e adicione `<exclusions>` para os artefatos do ecossistema Spring que ela arraste transitivamente, impedindo que rebaixem as versões do alvo. Conclua com `Status Final: WARNING`, informando que a lib permaneceu sem atualização.

4. **Adaptar o projeto à lib eleita** (quando houve atualização no passo 3). Aplique os ajustes que a troca exigir — imports, APIs, anotações e arquivos de configuração/testes —, restritos ao que o projeto realmente usa e ao estritamente necessário para a compatibilidade. Se houver **receita oficial do OpenRewrite** para a migração, prefira aplicá-la antes dos ajustes manuais. Para identificar as mudanças que afetam o projeto, consulte a documentação da lib eleita nesta ordem de prioridade: Migration Guide → Upgrade Guide → Release Notes → Changelog → documentação oficial. **Não compile** o projeto.

**Critério de conclusão**
Cada biblioteca de `[external-libs-to-upgrade]` foi delegada e processada individualmente, com `Status Final` avaliado e registrado, em um destes desfechos: atualizada para versão compatível da mesma lib; substituída por biblioteca compatível; ou mantida com `<exclusions>` + `WARNING`. Toda versão aplicada é comprovadamente compatível com o Spring alvo **e** está publicada no Nexus (nenhuma foi inferida), e, onde houve troca de versão/biblioteca, o projeto foi adaptado às mudanças documentadas.

**Parâmetros de saída**
- Nenhum.
