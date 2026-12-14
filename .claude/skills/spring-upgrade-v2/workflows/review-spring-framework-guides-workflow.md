# Workflow — review-spring-framework-guides (Revisão dos guias oficiais do Spring Framework — Upgrading Guide e Release Notes)

**Este arquivo não deve ser lido diretamente pelo agente.**
As etapas são entregues uma a uma pelo script `orchestration-steps-controller.py`, dirigido pelo `workflow-executor`.

## Objetivo do Workflow

Este sub-processo revisa os **documentos oficiais do Spring Framework** (Upgrading Guide e
Release Notes) de cada versão a processar e aplica, no código e nas configurações de **um
módulo**, as mudanças que o impactam — cobrindo os ajustes que a receita do OpenRewrite não
contempla. Por versão aplica-se **um** documento, conforme o limiar: Upgrading Guide para
versões `< 5.0`; Release Notes para versões `>= 5.0`.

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
Expandir a etapa-modelo de revisão (`[E1]`) em etapas concretas, uma por versão do Spring Framework a processar, na ordem crescente, imediatamente antes da etapa-âncora `[E2]`. Como cada versão usa **um** documento, há **uma** etapa por versão (a escolha do documento é feita pela própria `[E1]`). É o que permite rastrear quais revisões já rodaram e retomar as faltantes após uma interrupção.

**Fontes de referência**
- `[SCRIPT_STEP_CONTROLLER]`: `[SKILL_DIR]/scripts/orchestration-steps-controller.py`

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Ordene `[spring-framework-versions-to-upgrade]` em ordem crescente (semântica de versão). Se a lista for `N/A` ou vazia, não injete nada e conclua — a etapa-âncora `[E2]` encerra a revisão como sem itens.
2. Monte um array JSON com as instâncias a injetar, percorrendo as versões **em ordem crescente**. Para cada versão `{v}`, acrescente **uma** instância: `{ "id": "E1-v{v}", "title": "Revisão do guia oficial do Spring Framework {v}", "template": "E1" }`.
   - A ordem do array define a ordem de execução. A escolha do documento aplicável (Upgrading Guide ou Release Notes, conforme a versão) é decidida pela própria etapa `[E1]` — o `[P1]` não aplica esse limiar.
   - Exemplo (versões `6.1, 6.2, 7.0`): `[{"id":"E1-v6.1","title":"Revisão do guia oficial do Spring Framework 6.1","template":"E1"},{"id":"E1-v6.2","title":"Revisão do guia oficial do Spring Framework 6.2","template":"E1"},{"id":"E1-v7.0","title":"Revisão do guia oficial do Spring Framework 7.0","template":"E1"}]`.
3. Injete as etapas chamando o `[SCRIPT_STEP_CONTROLLER]` com `--add-steps`, posicionando-as antes da etapa `E2`:
   ```bash
      python3 [SCRIPT_STEP_CONTROLLER] --add-steps '{array-json-do-passo-2}' \
      --before E2 \
      --workflow-file [WORKFLOW_FILE] \
      --execution-state-file [EXECUTION_STATE_FILE]
   ```
4. Valide que o `=== STATUS ===` retornou `SUCESSO`. Em caso de `FALHA`, registre `#### Status: ❌ ERRO` com o motivo devolvido pelo controlador.

**Critério de conclusão**
O controlador confirmou a injeção, e o controle de execução passou a conter uma etapa concreta por versão a processar, na ordem crescente das versões, imediatamente antes de `[E2]`; ou não havia versões a processar.

**Parâmetros de saída**
- Nenhum.

---

# Sessão: Execuções

## [E1] Execuções: Revisão do guia oficial do Spring Framework (por versão)

**Tipo:** template

**Objetivo** (informativo, não executável)
Aplicar, para a versão indicada no título desta etapa, as mudanças descritas no guia oficial do Spring Framework que impactam o módulo. O documento aplicável depende da versão: **Upgrading Guide** para versões `< 5.0` e **Release Notes** para versões `>= 5.0`. Esta é uma etapa-modelo: não é executada diretamente — o `[P1]` a expande em uma instância por versão, e cada instância chega com a versão identificada no título da etapa.

**Fontes de referência**
- `[DOC_UPGRADING_GUIDE]` (usado quando a versão é `< 5.0`): `[SKILL_DIR]/references/springframework/Upgrading-to-Spring-Framework-{major}.x.md`, onde `{major}` é o `Major` da versão indicada no `TÍTULO`. O arquivo é por `Major` e contém uma seção por `Minor`, no formato `## Upgrading to Version {versão}`.
- `[DOC_RELEASE_NOTES]` (usado quando a versão é `>= 5.0`): `[SKILL_DIR]/references/springframework/Spring-Framework-{versão}-Release-Notes.md`, onde `{versão}` é a versão (`Major.Minor`) indicada no `TÍTULO`.

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Identifique qual versão será processada: ela está indicada no título desta etapa (`Major.Minor`).
2. Selecione e analise o documento aplicável conforme a versão:
   - **Se a versão for `>= 5.0`** → monte o caminho do `[DOC_RELEASE_NOTES]` substituindo `{versão}` e analise o documento inteiro, extraindo as mudanças que possam impactar o módulo: Upgrade Instructions, Breaking Changes, Deprecations, Removed Features e Behavior Changes.
   - **Se a versão for `< 5.0`** → monte o caminho do `[DOC_UPGRADING_GUIDE]` usando o `Major` da versão (`{major}.x`) e, **dentro dele**, localize e analise **apenas** a seção `## Upgrading to Version {versão}` correspondente à versão (`Major.Minor`) desta etapa, identificando as mudanças recomendadas.
   - Se o documento aplicável não existir (arquivo de release notes ausente; ou arquivo do `Major` ausente; ou sem a seção `## Upgrading to Version {versão}`), registre `#### Status: ⚠️ WARNING` informando a ausência e conclua a etapa (não bloqueie as demais revisões).
3. Para cada mudança, verifique se o módulo usa o recurso afetado — analise `[project-dir]/pom.xml`, `[project-dir]/src/main/**` e `[project-dir]/src/test/**` (código-fonte e arquivos de configuração `.yml`/`.yaml`/`.xml`/`.properties`).
4. Aplique no módulo as correções de cada mudança que o impacta, restrita aos recursos efetivamente usados e ao necessário para a compatibilidade. **Nunca** deixe uma mudança aplicável apenas como "recomendação" ou "observação" — aplique-a.
- **Não compile o projeto.**

**Critério de conclusão**
As mudanças do documento aplicável à versão (Release Notes para `>= 5.0`; seção `## Upgrading to Version {versão}` do Upgrading Guide para `< 5.0`) que impactam o módulo foram aplicadas; ou o documento não existia (registrado como `WARNING`).

**Parâmetros de saída**
- Nenhum.

## [E2] Execuções: Concluir a revisão de guias

**Objetivo** (informativo, não executável)
Encerrar o sub-processo após a execução de todas as revisões por versão expandidas pelo `[P1]`. Serve de âncora para a injeção do `[P1]` e marca o fim da revisão de guias do módulo.

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Confirme que as revisões expandidas pelo `[P1]` foram entregues e processadas antes desta etapa e conclua o sub-processo.
   - Se `[spring-framework-versions-to-upgrade]` era `N/A` ou vazia (nada foi injetado), registre `#### Status: ◻️ N/A`.

**Critério de conclusão**
Todas as revisões de guias aplicáveis (expandidas pelo `[P1]`) foram processadas e o sub-processo de revisão está encerrado.

**Parâmetros de saída**
- Nenhum.
