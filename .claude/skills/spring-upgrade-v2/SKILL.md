---
name: spring-upgrade-v2
description: >
    Realiza a atualização de versões do Spring Boot e Framework de forma automática. Use esta skill sempre que precisar atualizar a versão do Spring Boot e Spring Framework para novas versões Major ou Minor. Essa skill deve ser invocada diretamente pelo usuário, sendo desativado a execução automática pelo agente.
user-invocable: true
disable-model-invocation: true
argument-hint: '[spring-boot-target-version] ou [spring-framework-target-version] ex.: "Spring Boot 3.5" ou "Spring Framework 6.2", (opcional) [project-dir] ex.: "/home/usuario/projeto", (opcional) [resume] ex.: "resume: true" (padrão false)'
---

**IMPORTANTE — ANTES DE QUALQUER AÇÃO:** Leia e assuma como obrigatórias as seções `## Propósito`, `## Parâmetros de entrada`, `## Parâmetros globais` e `## Regras Gerais`. Só então inicie o `## Fluxo de execução`. Você **nunca** lê o `[WORKFLOW_FILE]` diretamente: as etapas chegam exclusivamente pelo script `[SCRIPT_STEP_CONTROLLER]`.

# Skill: spring-upgrade-v2

## Propósito

Esta skill **atualiza as versões do Spring Boot e/ou do Spring Framework de um projeto Maven** (incluindo projetos multi-módulo) para uma versão-alvo `Major.Minor` informada. É de invocação explícita pelo usuário — o agente não a dispara sozinho — e conduz a atualização de ponta a ponta, de forma autônoma, do estado inicial até a verificação final do projeto.

Em linhas gerais, a forma de execução é **sempre a mesma**, independentemente do tamanho do projeto: a skill parte do diretório base informado, identifica a hierarquia e as dependências locais dos módulos sob ele, monta um grafo de precedência e atualiza os módulos **sequencialmente, em ordem topológica** — de modo que cada módulo só é atualizado depois daqueles de que depende. Um projeto de módulo único é apenas o caso em que o grafo tem um só nó. Tudo isso é conduzido por um **controlador de etapas**, que entrega o trabalho uma etapa por vez e permite **retomar** a execução de onde parou.

Esta seção é **apenas informativa**: serve para dar a visão geral do funcionamento e orientar decisões diante de imprevistos, mas **não é executável**. A execução deve seguir, passo a passo, o que está descrito nas seções subsequentes — em especial o `## Fluxo de execução`.


## Parâmetros de entrada

- `[spring-boot-target-version]`: versão alvo do Spring Boot (ex.: `"Spring Boot 3.5"`).
- `[spring-framework-target-version]`: versão alvo do Spring Framework (ex.: `"Spring Framework 6.2"`).
  - Quando `[resume]` != `true`, ao menos um entre `[spring-boot-target-version]` e `[spring-framework-target-version]` deve ser informado. Numa retomada (`[resume]` = `true`), as versões-alvo não são exigidas — elas vêm do estado salvo da execução anterior.
- `[project-dir]`: (opcional) caminho completo do diretório raiz do projeto. Se não
  informado, usar o caminho absoluto do diretório de trabalho atual (usar comando bash `pwd` ou equivalente).
- `[resume]`: (opcional) booleano (`true` ou `false`), **padrão `false`**. Controla o início da execução:
  - `false` → **nova execução**: o controlador limpa por completo o diretório `.tmp/skill-spring-upgrade-v2` do projeto e recria os arquivos de controle do zero.
  - `true` → **retomada**: se houver arquivos de controle de uma execução anterior, o controlador os carrega e continua de onde parou, sem repetir etapas já concluídas. Se **não** houver execução anterior, `true` recai, de forma leniente, em uma **nova execução** (não é erro). A decisão entre nova execução e retomada é feita pelo controlador, a partir do `[resume]` **e** da existência do estado — você apenas repassa o valor de `[resume]`.

---

## Parâmetros globais

- `[SKILL_DIR]`: caminho completo do diretório desta skill.
- `[SKILL_OUTPUT_DIR]`: `[project-dir]/.tmp/skill-spring-upgrade-v2`. Raiz dos temporários desta skill, **concentrada na raiz do projeto**. Agrupa os dois escopos como subpastas irmãs: `orchestration/` (controle e trabalho da orquestração) e `module-upgrade/{artifact-id}/` (um por módulo). É este o diretório que uma execução nova limpa por completo — e é sempre ele o `--clean-dir`.
- `[CONTROL_DIR]`: `[SKILL_OUTPUT_DIR]/orchestration/control`. Subdiretório dos arquivos de **controle interno** da orquestração (estado, relatório, grafo e plano de módulos).
- `[WORK_DIR]`: `[SKILL_OUTPUT_DIR]/orchestration/work`. Subdiretório dos arquivos de **trabalho** da orquestração (ex.: logs de `mvn`).
- `[WORKFLOW_FILE]`: `[SKILL_DIR]/workflows/orchestration-workflow.md`. Arquivo que contém a descrição completa de todas as etapas da SKILL. **Não leia esse arquivo diretamente** — é consumido exclusivamente pelo `[SCRIPT_STEP_CONTROLLER]`.
- `[SCRIPT_STEP_CONTROLLER]`: `[SKILL_DIR]/scripts/orchestration-steps-controller.py`. Controlador que gerencia as etapas que devem ser executadas, o arquivo de controle de execução e o relatório de execução. 
- `[EXECUTION_STATE_FILE]`: `[CONTROL_DIR]/execution-state-orchestration.json`. Arquivo de controle da execução (criado pelo controlador). **Não leia e altere esse arquivo diretamente** — é consumido exclusivamente pelo `[SCRIPT_STEP_CONTROLLER]`.
- `[EXECUTION_REPORT_FILE]`: `[CONTROL_DIR]/report-orchestration.md`. Arquivo contendo o relatório da execução das etapas. **Não leia e altere esse arquivo diretamente** — é consumido exclusivamente pelo `[SCRIPT_STEP_CONTROLLER]`.

---

## Regras Gerais

- **O controlador é a autoridade de sequência**: a próxima etapa a executar é sempre a que o `[SCRIPT_STEP_CONTROLLER]` devolver no `=== RESULTADO ===` do `--get-next-step`. Não antecipe, pule, reordene ou combine etapas, e não edite o `[EXECUTION_STATE_FILE]` nem o `[EXECUTION_REPORT_FILE]` manualmente — ambos são escritos exclusivamente pelo controlador.
- **Um verbo por vez**: cada etapa percorre `--get-next-step` → execução → `--done`. Nunca chame `--done` sem ter obtido a etapa, nem `--get-next-step` duas vezes seguidas esperando etapas diferentes — enquanto a etapa aberta não for registrada, o controlador reemite a mesma.
- **Execute a etapa integralmente antes de fechá-la**: o bloco **Objetivo** é informativo e não é executável; a única fonte de verdade são os **Passos a serem seguidos**. Só rode `--done` após cumprir o **Critério de conclusão**.
- **Decida por fatos, nunca por suposição**: baseie cada decisão nos dados concretos retornados por ferramentas, scripts e referências; não infira informações, nem presuma versões, compatibilidades ou uso de recursos — na dúvida, verifique. Sempre analise o que cada uma retornou, obedecendo o que cada etapa orienta ler.
- **Execução autônoma e contínua**: conduza o fluxo do início ao fim sem pausas, interrupções ou pedidos de intervenção manual. **Nunca use a tool de pergunta** e não solicite aprovação ou confirmação durante a execução. Diante de dúvidas, decida com base nos critérios definidos nas etapas e prossiga; se ainda assim não for possível concluir uma etapa, registre-a com `#### Status: ⚠️ WARNING` ou `#### Status: ❌ ERRO` (conforme o caso) e deixe o controlador seguir o fluxo — nunca pare no meio sem registrar.
- **Aguarde operações demoradas**: compilação, testes, execução de receita OpenRewrite e outras operações longas devem ser aguardadas até a conclusão real, sem limite de tempo e sem comandos de monitoramento paralelos. Avalie o resultado somente após o término, considerando o código de saída e o log completo.
- **Saída de comandos vai para `[WORK_DIR]`**: todo arquivo gerado por um comando durante a execução — logs, saídas redirecionadas, dumps e quaisquer artefatos temporários de diagnóstico — deve ser gravado em `[WORK_DIR]`. Nunca grave esses arquivos na árvore do projeto nem em qualquer outro local. Prefira redirecionar saída volumosa para um arquivo em `[WORK_DIR]` em vez de deixá-la no stdout (mantém o contexto limpo); nunca use `tee`.
- **Retomada**: a decisão entre nova execução e retomada é do controlador, a partir do valor de `[resume]` passado no `--start` **e** da existência do estado anterior. Com `--resume true` **e havendo** estado, o `--start` carrega a execução anterior — **sem limpar nem truncar nada** —, grava `resume: true` nos `input_params` e devolve no `RESULTADO` os `input_params` **originais** e um resumo de progresso; **quaisquer parâmetros adicionais informados nesta chamada são ignorados** — a execução segue com os valores originais. Em seguida, `--get-next-step` reentrega a primeira etapa ainda em `PENDING` e a execução continua de onde parou. Com `--resume true` mas **sem** estado anterior, o `--start` recai em **nova execução** (leniente). Nunca edite o `[EXECUTION_STATE_FILE]` manualmente para retomar. Se a execução anterior tiver parado por erro, o `--start --resume true` **reabre** a etapa que falhou (volta de `ERROR` para `PENDING`) e apensa ao relatório um marcador `## 🔄 Retomada`; o `--get-next-step` então a reentrega como qualquer outra etapa pendente, para ser reprocessada. Nesse caso, ao anunciar a retomada ao usuário, deixe claro que a etapa que havia falhado será reprocessada. Ao anunciar uma retomada, deixe claro também que a execução prossegue com os parâmetros originais e que parâmetros adicionais informados foram ignorados.
- **Parada por erro**: se uma etapa registrar `#### Status: ❌ ERRO` no `--content`, o controlador a marca como `ERROR` e o próximo `--get-next-step` devolve `EXECUÇÃO INTERROMPIDA`. Não tente entregar mais etapas — vá direto para o `--finish`. (A etapa só volta a ser executada se, mais tarde, o usuário iniciar uma **retomada** com `--resume true`; durante a execução viva, o erro interrompe e encerra.)
- **Parâmetros evoluem com a execução**: cada etapa declara seus **Parâmetros de saída** (as chaves exatas). Ao registrá-la com `--done`, envie no `--input-params` exatamente essas chaves, preenchidas com os valores produzidos, para que fiquem registradas em `input_params`. Se a etapa declarar `Nenhum`, chame o `--done` **sem** `--input-params`.
- **Sempre encerre com `--finish`**, inclusive quando o run for interrompido por erro. Sem ele o relatório fica sem as Considerações Finais e o run sem data de fim.

---

## Fluxo de execução

O fluxo é controlado pelo `[SCRIPT_STEP_CONTROLLER]`, que tem quatro comandos: `--start`, `--get-next-step`, `--done` e `--finish`.

Todo comando responde no mesmo formato, sempre delimitado por `=== STATUS ===` e `=== FIM ===`:
- `=== STATUS ===`: apenas `SUCESSO` ou `FALHA`.
- `=== RESULTADO ===`: o que o comando devolve, incluindo o motivo em caso de falha. Ausente apenas quando o comando não tem nada a devolver.
- `=== PRÓXIMAS AÇÕES ===`: **sempre presente** — o que fazer em seguida. Quando não há próxima ação (ex.: após `--finish` ou numa falha), a seção informa explicitamente que não há. **Siga sempre estas orientações** — elas refletem o estado real da execução.

1. **Início da execução** — na primeira iteração, chame o controlador com `--start`, **sempre da mesma forma** (o mesmo conjunto de parâmetros), passando em `--resume` o valor de `[resume]`. É o controlador que decide, a partir desse valor, entre iniciar uma nova execução ou retomar a anterior — você não faz essa distinção na chamada. Parâmetros:
      - `--resume`: o valor de `[resume]` recebido na chamada da Skill (`true` ou `false`; se não informado, `false`).
      - `--clean-dir`: **sempre `[SKILL_OUTPUT_DIR]`**. Numa execução nova, limpa todo o diretório de registros da execução. É ignorado apenas numa retomada **de fato** (`--resume true` com estado anterior); quando `--resume true` recai em nova execução por não haver estado, o `--clean-dir` é aplicado normalmente.
      - `--workflow-file`: Path definido em `[WORKFLOW_FILE]`.
      - `--execution-state-file`: Path definido em `[EXECUTION_STATE_FILE]`.
      - `--execution-report-file`: Path definido em `[EXECUTION_REPORT_FILE]`.
      - `--input-params`: Informar os parâmetros de entrada recebidos na chamada da Skill.
      - `--content`: o cabeçalho do relatório formatado conforme `## Template Relatório` → `**Cabeçalho**`
   Exemplo:
      ```bash
         python3 [SCRIPT_STEP_CONTROLLER] --start \
         --resume false \
         --clean-dir [SKILL_OUTPUT_DIR] \
         --workflow-file [WORKFLOW_FILE] \
         --execution-state-file [EXECUTION_STATE_FILE] \
         --execution-report-file [EXECUTION_REPORT_FILE] \
         --input-params '{"spring-boot-target-version": "3.5", "spring-framework-target-version": "", "project-dir": "/home/user-x/projeto-x"}' \
         --content {markdown formatado conforme `## Template Relatório` → `**Cabeçalho**`}
      ```
   Em seguida, **leia o `RESULTADO`** e anuncie ao usuário, em uma linha, se foi iniciada uma **nova execução** ou uma **retomada** (neste caso, repasse o resumo de progresso recebido). Se o `RESULTADO` trouxer a seção **`OBJETIVO DO WORKFLOW`**, assuma-a como contexto orientador da execução — ela ajuda a interpretar imprevistos, mas **não** autoriza antecipar, pular, reordenar ou combinar etapas.

2. **Loop — execução das etapas** — repita o ciclo abaixo até o `--get-next-step` devolver `SEM ETAPAS PENDENTES` ou `EXECUÇÃO INTERROMPIDA`.

   2.1. **Obter a próxima etapa** — chame o controlador com `--get-next-step`, passando os seguintes parâmetros:
      - `--workflow-file`: Path definido em `[WORKFLOW_FILE]`.
      - `--execution-state-file`: Path definido em `[EXECUTION_STATE_FILE]`.
   Exemplo:
      ```bash
         python3 [SCRIPT_STEP_CONTROLLER] --get-next-step \
         --workflow-file [WORKFLOW_FILE] \
         --execution-state-file [EXECUTION_STATE_FILE]
      ```

   2.2. **Anunciar a etapa** — **antes** de executar qualquer instrução, escreva ao usuário, em uma linha: `▶ [{SESSÃO}] Etapa {STEP_ID}: {TÍTULO}`, com os valores exatos do `RESULTADO`.

   2.3. **Executar a etapa** — execute **integralmente** o que está em `INSTRUÇÕES`, cumprindo o **Critério de conclusão**.

   2.4. **Registrar a etapa** — chame o controlador com `--done`, passando os seguintes parâmetros:
      - `--done`: o `STEP_ID` recebido em 2.1.
      - `--execution-state-file`: Path definido em `[EXECUTION_STATE_FILE]`.
      - `--execution-report-file`: Path definido em `[EXECUTION_REPORT_FILE]`.
      - `--content`: o bloco da etapa formatado conforme `## Template Relatório` → `**Etapas**`.
      - `--input-params`: objeto JSON com os **Parâmetros de saída** declarados na etapa — exatamente as chaves listadas nela — preenchidos com os valores produzidos. Omita quando a etapa declarar `Nenhum` parâmetro de saída.
   Exemplo:
      ```bash
         python3 [SCRIPT_STEP_CONTROLLER] --done {STEP_ID} \
         --execution-state-file [EXECUTION_STATE_FILE] \
         --execution-report-file [EXECUTION_REPORT_FILE] \
         --content {markdown formatado conforme `## Template Relatório` → `**Etapas**`} \
         [--input-params {objeto JSON com os parâmetros criados/alterados, se houver}]
      ```
   Volte ao passo 2.1.

3. **Finalização** — encerre a execução chamando o controlador com `--finish`, passando os seguintes parâmetros:
      - `--execution-state-file`: Path definido em `[EXECUTION_STATE_FILE]`.
      - `--execution-report-file`: Path definido em `[EXECUTION_REPORT_FILE]`.
      - `--content`: as Considerações Finais formatadas conforme `## Template Relatório` → `**Considerações finais**`.
   Exemplo:
      ```bash
         python3 [SCRIPT_STEP_CONTROLLER] --finish \
         --execution-state-file [EXECUTION_STATE_FILE] \
         --execution-report-file [EXECUTION_REPORT_FILE] \
         --content {markdown formatado conforme `## Template Relatório` → `**Considerações finais**`}
      ```
   Reporte ao usuário o `Status Final` e o caminho do relatório devolvidos no `RESULTADO`.

---

## Template Relatório

- **Cabeçalho**
   ```markdown
      # SPRING UPGRADE PROJECT
      - **Projeto:** {project-dir}
      - **Dados de Entrada**
          - **Versão alvo Spring Boot:** {spring-boot-target-version, ou "não informada"}
          - **Versão alvo Spring Framework:** {spring-framework-target-version, ou "não informada"}
   ```

- **Etapas**
   ```markdown
      ### {Sessão + ID + Título da Etapa. Ex: `[Preparação] P1: Validar e normalizar parâmetros de entrada`}
      #### Status: {✅ SUCESSO | ⚠️ WARNING | ❌ ERRO}
      #### Ações Realizadas
         - {Resumo das ações e chamadas de tools/prompts/skills/scripts realizadas. Cite scripts, prompts e skills pelo **nome real do arquivo** (ex.: `build-module-execution-plan.py`, `workflow-executor.prompt.md`) — **nunca** pelo token de referência entre colchetes (ex.: `[SCRIPT_BUILD_MODULE_EXECUTION_PLAN]`).}
      #### Dados Gerados
         - {Resumo dos dados gerados + valores das variáveis/parâmetros setados, se aplicável}
      #### Alterações
         - {Resumo das alterações/modificações realizadas, se aplicável}
      #### Justificativa
         - {Justificativa das alterações realizadas}
      #### Erros
         - {Descrição detalhada do erro, se aplicável}
   ```

- **Considerações finais**
   ```markdown
      - {Resumo do resultado final da execução}
      - {Resumo das ações que precisam ser realizadas manualmente, se aplicável}
   ```


