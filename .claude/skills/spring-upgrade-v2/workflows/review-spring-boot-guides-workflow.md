# Workflow — review-spring-boot-guides (Revisão dos guias oficiais do Spring Boot — Migration Guide e Release Notes)

**Este arquivo não deve ser lido diretamente pelo agente.**
As etapas são entregues uma a uma pelo script `orchestration-steps-controller.py`, dirigido pelo `workflow-executor`.

## Objetivo do Workflow

Este sub-processo revisa os **documentos oficiais do Spring Boot** (Migration Guide e Release
Notes) de cada versão a processar e aplica, no código e nas configurações de **um módulo**, as
mudanças que o impactam — cobrindo os ajustes que a receita do OpenRewrite não contempla.

**Limites de atuação:** atue apenas sobre o módulo em `[project-dir]`, restrito aos recursos que
ele efetivamente usa e ao necessário para a compatibilidade. Uma mudança aplicável deve ser
**aplicada**, nunca deixada apenas como recomendação ou observação. **Não compile o projeto em
nenhuma etapa** — a compilação é responsabilidade do processo dono (o módulo), após todas as
atualizações.

A execução deve seguir **rigorosamente, uma etapa por vez, na ordem exata em que o controlador
as entregar**. Não antecipe, não pule, não reordene nem combine etapas, e não execute nada que
não tenha sido repassado na etapa atual. Este bloco é apenas contexto para orientar decisões
diante de imprevistos — **não** é um roteiro de execução.

---

# Sessão: Preparação

## [P1] Preparação: Preparar e injetar as revisões de guias por versão

**Objetivo** (informativo, não executável)
Expandir as etapas-modelo de revisão (`[E1]` Migration Guide e `[E2]` Release Notes) em etapas concretas, uma por versão do Spring Boot a processar, na ordem crescente, imediatamente antes da etapa-âncora `[E3]`. É o que permite rastrear quais revisões já rodaram e retomar as faltantes após uma interrupção.

**Fontes de referência**
- `[SCRIPT_STEP_CONTROLLER]`: `[SKILL_DIR]/scripts/orchestration-steps-controller.py`

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Ordene `[spring-boot-versions-to-upgrade]` em ordem crescente (semântica de versão). Se a lista for `N/A` ou vazia, não injete nada e conclua — a etapa-âncora `[E3]` encerra a revisão como sem itens.
2. Monte um array JSON com as instâncias a injetar, percorrendo as versões **em ordem crescente**. Para cada versão `{v}`, acrescente ao array, **nesta ordem**:
   - **Se `{v}` for `Major.0`** (ex.: `4.0`, `5.0`): `{ "id": "E1-v{v}", "title": "Revisão do Migration Guide do Spring Boot {v}", "template": "E1" }`.
   - **Sempre**: `{ "id": "E2-v{v}", "title": "Revisão do Release Notes do Spring Boot {v}", "template": "E2" }`.
   - A ordem do array define a ordem de execução; dentro de uma mesma versão, o Migration Guide precede o Release Notes.
   - Exemplo (versões `3.4, 3.5, 4.0`): `[{"id":"E2-v3.4","title":"Revisão do Release Notes do Spring Boot 3.4","template":"E2"},{"id":"E2-v3.5","title":"Revisão do Release Notes do Spring Boot 3.5","template":"E2"},{"id":"E1-v4.0","title":"Revisão do Migration Guide do Spring Boot 4.0","template":"E1"},{"id":"E2-v4.0","title":"Revisão do Release Notes do Spring Boot 4.0","template":"E2"}]`.
3. Injete as etapas chamando o `[SCRIPT_STEP_CONTROLLER]` com `--add-steps`, posicionando-as antes da etapa `E3`:
   ```bash
      python3 [SCRIPT_STEP_CONTROLLER] --add-steps '{array-json-do-passo-2}' \
      --before E3 \
      --workflow-file [WORKFLOW_FILE] \
      --execution-state-file [EXECUTION_STATE_FILE]
   ```
4. Valide que o `=== STATUS ===` retornou `SUCESSO`. Em caso de `FALHA`, registre `#### Status: ❌ ERRO` com o motivo devolvido pelo controlador.

**Critério de conclusão**
O controlador confirmou a injeção, e o controle de execução passou a conter uma etapa concreta por revisão aplicável (Migration Guide para versões `Major.0` e Release Notes para todas), na ordem crescente das versões, imediatamente antes de `[E3]`; ou não havia versões a processar.

**Parâmetros de saída**
- Nenhum.

---

# Sessão: Execuções

## [E1] Execuções: Revisão do Migration Guide do Spring Boot

**Tipo:** template

**Objetivo** (informativo, não executável)
Aplicar, para a versão indicada no título desta etapa, as mudanças descritas no Migration Guide oficial do Spring Boot que impactam o módulo. Esta é uma etapa-modelo: não é executada diretamente — o `[P1]` a expande em uma instância por versão `Major.0`, e cada instância chega com a versão identificada no título da etapa.

**Fontes de referência**
- `[DOC_MIGRATION_GUIDE]`: `[SKILL_DIR]/references/springboot/Spring-Boot-{versão}-Migration-Guide.asciidoc`, onde `{versão}` é a versão indicada no `TÍTULO`.

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Identifique qual versão será processada: ela está indicada no título desta etapa (`Revisão do Migration Guide do Spring Boot {versão}`).
2. Monte o caminho do `[DOC_MIGRATION_GUIDE]` substituindo `{versão}` e analise o documento, identificando as mudanças recomendadas.
   - Se o arquivo do guia não existir para a versão, registre `#### Status: ⚠️ WARNING` informando a ausência e conclua a etapa (não bloqueie as demais revisões).
3. Para cada mudança, verifique se o módulo usa o recurso afetado — analise `[project-dir]/pom.xml`, `[project-dir]/src/main/**` e `[project-dir]/src/test/**` (código-fonte e arquivos de configuração `.yml`/`.yaml`/`.xml`/`.properties`).
4. Aplique no módulo as correções de cada mudança que o impacta, restrita aos recursos efetivamente usados e ao necessário para a compatibilidade. **Nunca** deixe uma mudança aplicável apenas como "recomendação" ou "observação" — aplique-a.
- **Não compile o projeto.**

**Critério de conclusão**
As mudanças do Migration Guide do Spring Boot da versão desta etapa que impactam o módulo foram aplicadas; ou o guia não existia para a versão (registrado como `WARNING`).

**Parâmetros de saída**
- Nenhum.

## [E2] Execuções: Revisão do Release Notes do Spring Boot

**Tipo:** template

**Objetivo** (informativo, não executável)
Aplicar, para a versão indicada no título desta etapa, as mudanças descritas no Release Notes oficial do Spring Boot que impactam o módulo. Esta é uma etapa-modelo: não é executada diretamente — o `[P1]` a expande em uma instância por versão, e cada instância chega com a versão identificada no título da etapa.

**Fontes de referência**
- `[DOC_RELEASE_NOTES]`: `[SKILL_DIR]/references/springboot/Spring-Boot-{versão}-Release-Notes.asciidoc`, onde `{versão}` é a versão indicada no `TÍTULO`.

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Identifique qual versão será processada: ela está indicada no título desta etapa (`Revisão do Release Notes do Spring Boot {versão}`).
2. Monte o caminho do `[DOC_RELEASE_NOTES]` substituindo `{versão}` e analise o documento, extraindo as mudanças que possam impactar o módulo: Upgrade Instructions, Breaking Changes, Deprecations, Removed Features e Behavior Changes.
   - Se o arquivo de release notes não existir para a versão, registre `#### Status: ⚠️ WARNING` informando a ausência e conclua a etapa (não bloqueie as demais revisões).
3. Para cada mudança, verifique se o módulo usa o recurso afetado — analise `[project-dir]/pom.xml`, `[project-dir]/src/main/**` e `[project-dir]/src/test/**` (código-fonte e arquivos de configuração `.yml`/`.yaml`/`.xml`/`.properties`).
4. Aplique no módulo as correções de cada mudança que o impacta, restrita aos recursos efetivamente usados e ao necessário para a compatibilidade. **Nunca** deixe uma mudança aplicável apenas como "recomendação" ou "observação" — aplique-a.
- **Não compile o projeto.**

**Critério de conclusão**
As mudanças do Release Notes do Spring Boot da versão desta etapa que impactam o módulo foram aplicadas; ou o documento não existia para a versão (registrado como `WARNING`).

**Parâmetros de saída**
- Nenhum.

## [E3] Execuções: Concluir a revisão de guias

**Objetivo** (informativo, não executável)
Encerrar o sub-processo após a execução de todas as revisões por versão expandidas pelo `[P1]`. Serve de âncora para a injeção do `[P1]` e marca o fim da revisão de guias do módulo.

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Confirme que as revisões expandidas pelo `[P1]` foram entregues e processadas antes desta etapa e conclua o sub-processo.
   - Se `[spring-boot-versions-to-upgrade]` era `N/A` ou vazia (nada foi injetado), registre `#### Status: ◻️ N/A`.

**Critério de conclusão**
Todas as revisões de guias aplicáveis (expandidas pelo `[P1]`) foram processadas e o sub-processo de revisão está encerrado.

**Parâmetros de saída**
- Nenhum.
