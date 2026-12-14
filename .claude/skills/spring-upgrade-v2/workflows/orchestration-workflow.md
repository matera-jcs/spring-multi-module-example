# Workflow — spring-upgrade-v2

**Este arquivo não deve ser lido diretamente pelo agente.**
As etapas são entregues uma a uma pelo script `orchestration-steps-controller.py`.

---

## Objetivo do Workflow

Este workflow **orquestra a atualização do projeto Maven inteiro** para as versões-alvo
do Spring Boot e/ou Spring Framework. É o processo de nível mais alto: ele prepara e valida
o terreno, atualiza os módulos **um a um, em ordem de dependência** (delegando a atualização
de cada módulo a um subprocesso) e é o dono da **verificação final do projeto como um todo**.

**Premissa de partida:** a atualização só pode começar a partir de um estado funcional — o
projeto precisa compilar e passar nos testes antes de qualquer alteração. Garantido esse
baseline, **qualquer quebra observada a partir daí é consequência da atualização do
Spring** — use isso para orientar o diagnóstico de problemas e imprevistos.

**Limites de atuação:** as modificações de código de cada módulo acontecem nos subprocessos
delegados; aqui só se corrige o necessário para o projeto inteiro compilar e passar nos
testes ao final, **sem alterar a lógica de negócio** e sem refatorações além do essencial.

A execução deve seguir **rigorosamente, uma etapa por vez, na ordem exata em que o
controlador as entregar**. Não antecipe, não pule, não reordene nem combine etapas, e não
execute nada que não tenha sido repassado na etapa atual. Este bloco é apenas contexto para
orientar decisões diante de imprevistos — **não** é um roteiro de execução.

---

# Sessão: Preparação

## [P1] Preparação: Validar e normalizar parâmetros de entrada

**Objetivo** (informativo, não executável) 
Garantir que as versões alvo informadas estejam normalizadas e prontas para serem usadas pelas etapas seguintes.

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Recupere os parâmetros de entrada recebidos.
2. Para **cada** versão informada, identifique a qual produto ela se refere e
   popule **somente** a variável correspondente, sem inferir a outra:
   - Se o texto indicar **Spring Boot** (ex.: `"Spring Boot 3.5"`), defina `[spring-boot-target-version]`.
   - Se o texto indicar **Spring Framework** (ex.: `"Spring Framework 6.2"`), defina `[spring-framework-target-version]`.
3. Normalize cada versão definida para o formato `Major.Minor`, descartando o
   `Patch` e qualquer sufixo (ex.: `"Spring Boot 3.5.2"` → `3.5`).
4. Defina `[project-dir]`:
   - Se informado, use o caminho fornecido.
   - Se não informado, use o caminho **absoluto** do diretório de trabalho atual (usar comando bash `pwd` ou equivalente).

**Critério de conclusão**
Ao menos uma das variáveis `[spring-boot-target-version]` ou `[spring-framework-target-version]` está populada com uma versão `Major.Minor`, e `[project-dir]` está definido com um caminho absoluto.

**Parâmetros de saída**
- `[spring-boot-target-version]`: versão normalizada do Spring Boot (`Major.Minor`), ou `""` se não informada.
- `[spring-framework-target-version]`: versão normalizada do Spring Framework (`Major.Minor`), ou `""` se não informada.
- `[project-dir]`: caminho absoluto do diretório do projeto.

## [P2] Preparação: Atualizar os arquivos de referências

**Objetivo** (informativo, não executável) 
Garantir que os arquivos de referência de compatibilidade do Spring contemplem as versões alvo informadas, atualizando-os quando a versão alvo do Spring Boot ou do Spring Framework ainda não estiver presente.

**Fontes de referência**
- `[DOC_SPRING_COMPATIBILITY]`: `[SKILL_DIR]/references/spring-compatibility.md`
- `[SCRIPT_UPDATE_SPRING_COMPATIBILITY]`: `[SKILL_DIR]/scripts/update-spring-compatibility.py`
- `[SCRIPT_UPDATE_SPRING_BOOT_REF]`: `[SKILL_DIR]/scripts/update-spring-boot-references.py`
- `[SCRIPT_UPDATE_SPRING_FRAMEWORK_REF]`: `[SKILL_DIR]/scripts/update-spring-framework-references.py`

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Carregue os dados de compatibilidade do arquivo `[DOC_SPRING_COMPATIBILITY]`.
2. Valide se as versões alvo informadas (`[spring-boot-target-version]` e/ou
   `[spring-framework-target-version]`) já estão contempladas no arquivo carregado.
   - Considere as colunas `Spring Boot Line` e `Spring Framework Line`.
   - Considere **somente** as versões efetivamente informadas nos parâmetros de
     entrada; ignore na validação a versão que não tiver sido informada.
3. Se **todas** as versões informadas já estiverem contempladas, não há nada a
   atualizar — avance direto para o **Critério de conclusão**.
4. Se **alguma** versão informada não estiver contemplada, atualize todos os
   arquivos de referência executando os scripts abaixo, **na ordem apresentada**:
   - `[SCRIPT_UPDATE_SPRING_COMPATIBILITY]` para atualizar o arquivo de compatibilidades do Spring.
     - Exemplo: `python3 [SKILL_DIR]/scripts/update-spring-compatibility.py`
   - `[SCRIPT_UPDATE_SPRING_BOOT_REF]` para atualizar o arquivo de referência do Spring Boot.
     - Exemplo: `python3 [SKILL_DIR]/scripts/update-spring-boot-references.py`
   - `[SCRIPT_UPDATE_SPRING_FRAMEWORK_REF]` para atualizar o arquivo de referência do Spring Framework.
     - Exemplo: `python3 [SKILL_DIR]/scripts/update-spring-framework-references.py`
5. Releia o arquivo `[DOC_SPRING_COMPATIBILITY]` e valide que agora ele contém as
   versões informadas do Spring Boot e/ou Spring Framework.
   - Se, após a atualização, alguma versão informada continuar ausente, registre
     `#### Status: ❌ ERRO` informando se houve falha na atualização do arquivo de
     referência ou se a versão alvo é desconhecida.

**Critério de conclusão**
O arquivo `[DOC_SPRING_COMPATIBILITY]` contém todas as versões informadas (`[spring-boot-target-version]` e/ou `[spring-framework-target-version]`), seja porque já estavam contempladas, seja porque foram adicionadas pela execução dos scripts.

**Parâmetros de saída**
- Nenhum.

## [P3] Preparação: Equalizar versões alvo do Spring Boot e Framework

**Objetivo** (informativo, não executável) 
Garantir que as versões alvo do Spring Boot e do Spring Framework estejam compatíveis entre si de acordo com a tabela de compatibilidade oficial do Spring e, quando apenas uma das versões tiver sido informada, derivar a outra a partir dessa tabela.

**Fontes de referência**
- `[DOC_SPRING_COMPATIBILITY]`: `[SKILL_DIR]/references/spring-compatibility.md`

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Carregue os dados de compatibilidade do arquivo `[DOC_SPRING_COMPATIBILITY]`.
   - Considere as colunas `Spring Boot Line` e `Spring Framework Line`.
2. Se **ambas** as versões alvo (`[spring-boot-target-version]` e
   `[spring-framework-target-version]`) tiverem sido informadas, valide que são
   compatíveis entre si de acordo com o arquivo carregado.
   - Em caso de incompatibilidade, registre `#### Status: ❌ ERRO` informando as
     versões incompatíveis.
3. Se **apenas uma** das versões alvo tiver sido informada, derive a versão
   ausente a partir da tabela de compatibilidade e popule a variável
   correspondente (`[spring-boot-target-version]` ou `[spring-framework-target-version]`).
   - Defina apenas a versão no formato `Major.Minor`.
   - Caso exista **mais de uma** versão compatível na tabela para a versão
     informada, selecione a **versão mais recente** entre as compatíveis.
   - Se não for possível derivar a versão ausente a partir da tabela, registre
     `#### Status: ❌ ERRO`.

**Critério de conclusão**
As variáveis `[spring-boot-target-version]` e `[spring-framework-target-version]` estão ambas populadas no formato `Major.Minor` e são compatíveis entre si de acordo com o arquivo `[DOC_SPRING_COMPATIBILITY]`.

**Parâmetros de saída**
- `[spring-boot-target-version]`: versão alvo do Spring Boot (`Major.Minor`), equalizada com o Spring Framework.
- `[spring-framework-target-version]`: versão alvo do Spring Framework (`Major.Minor`), equalizada com o Spring Boot.

## [P4] Preparação: Escanear árvore de dependências dos módulos e montar ordem de execução

**Objetivo** (informativo, não executável) 
Mapear toda a árvore de módulos do projeto e montar a ordem de execução dos módulos a partir do grafo de precedência entre eles, de modo que cada módulo só seja atualizado depois dos módulos de que depende localmente. O resultado dos scripts é a única fonte de verdade — não infira nem altere o que eles produzem.

**Fontes de referência**
- `[SCRIPT_DISCOVER_MODULE_HIERARCHY_GRAPH]`: `[SKILL_DIR]/scripts/discover-module-hierarchy-graph.py`
- `[SCRIPT_BUILD_MODULE_EXECUTION_PLAN]`: `[SKILL_DIR]/scripts/build-module-execution-plan.py`
- `[OUTPUT_MODULE_HIERARCHY_GRAPH]`: `[CONTROL_DIR]/module-hierarchy-graph.json`
- `[OUTPUT_MODULE_EXECUTION_PLAN]`: `[CONTROL_DIR]/module-execution-plan.json`

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Execute o script `[SCRIPT_DISCOVER_MODULE_HIERARCHY_GRAPH]`, que gera o grafo
   de dependências dos módulos e as versões de Spring e Java usadas em cada um.
   - Passe como argumentos o POM principal (`[project-dir]/pom.xml`) e o caminho
     de saída `[OUTPUT_MODULE_HIERARCHY_GRAPH]`.
   - Exemplo: `python3 [SKILL_DIR]/scripts/discover-module-hierarchy-graph.py [project-dir]/pom.xml [CONTROL_DIR]/module-hierarchy-graph.json`
2. Leia o arquivo `[OUTPUT_MODULE_HIERARCHY_GRAPH]` gerado e valide:
   - Se `modules` estiver vazio, registre `#### Status: ❌ ERRO` (não foi possível detectar os módulos).
   - Se `cycles` não estiver vazio, registre `#### Status: ❌ ERRO` (ciclo entre módulos impede calcular a ordem).
   - Se `errors` não estiver vazio, registre `#### Status: ⚠️ WARNING` listando os POMs não processados, mas prossiga — **desde que** o POM raiz (`[project-dir]/pom.xml`) tenha sido processado. Se o POM raiz falhou, registre `#### Status: ❌ ERRO`.
3. Execute o script `[SCRIPT_BUILD_MODULE_EXECUTION_PLAN]`, que monta o plano
   (ordem) de execução dos módulos.
   - Passe como argumentos o grafo (`[OUTPUT_MODULE_HIERARCHY_GRAPH]`) e o caminho
     de saída `[OUTPUT_MODULE_EXECUTION_PLAN]`.
   - Exemplo: `python3 [SKILL_DIR]/scripts/build-module-execution-plan.py [CONTROL_DIR]/module-hierarchy-graph.json [CONTROL_DIR]/module-execution-plan.json`
4. Leia o arquivo `[OUTPUT_MODULE_EXECUTION_PLAN]` gerado e valide o campo `status`:
   - Se `status = "ERROR"`, registre `#### Status: ❌ ERRO`.
   - Se `status = "OK"` e `execution_order` estiver vazio, registre `#### Status: ❌ ERRO`.
   - Se `status = "OK"` e `execution_order` tiver um ou mais elementos, prossiga.

**Critério de conclusão**
Os arquivos `[OUTPUT_MODULE_HIERARCHY_GRAPH]` e `[OUTPUT_MODULE_EXECUTION_PLAN]` foram gerados com sucesso, sem ciclos, e o plano tem `status = "OK"` com `execution_order` contendo ao menos um módulo.

**Parâmetros de saída**
- Nenhum.

## [P5] Preparação: Injetar etapas de atualização dos módulos

**Objetivo** (informativo, não executável) 
Expandir, no controle de execução, a etapa-modelo `[E1]` em uma etapa concreta por módulo, preservando a ordem definida no plano de execução, imediatamente antes da etapa `[E2]`. É o que permite rastrear quais módulos já foram processados e retomar os faltantes após uma interrupção.

**Fontes de referência**
- `[OUTPUT_MODULE_EXECUTION_PLAN]`: `[CONTROL_DIR]/module-execution-plan.json`
- `[SCRIPT_STEP_CONTROLLER]`: `[SKILL_DIR]/scripts/orchestration-steps-controller.py`

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Carregue a ordem de execução dos módulos do arquivo `[OUTPUT_MODULE_EXECUTION_PLAN]`, campo `execution_order`.
2. Monte um array JSON com **uma entrada por módulo**, preservando a ordem do
   `execution_order`. Para o `n`-ésimo módulo (começando em `1`), com nome
   `{module-name}`:
   - `{ "id": "E1.{n}", "title": "Atualizar Spring no módulo {module-name}", "template": "E1" }`
3. Injete as etapas chamando o `[SCRIPT_STEP_CONTROLLER]` com `--add-steps`,
   posicionando-as antes da etapa `E2`:
   ```bash
      python3 [SCRIPT_STEP_CONTROLLER] --add-steps '{array-json-do-passo-2}' \
      --before E2 \
      --workflow-file [WORKFLOW_FILE] \
      --execution-state-file [EXECUTION_STATE_FILE]
   ```
4. Valide que o `=== STATUS ===` retornou `SUCESSO`. Em caso de `FALHA`, registre
   `#### Status: ❌ ERRO` com o motivo devolvido pelo controlador.

**Critério de conclusão**
O controlador confirmou a injeção, e o controle de execução passou a conter uma etapa `E1.{n}` (baseada no template `E1`) para cada módulo de `execution_order`, na ordem do plano, imediatamente antes da etapa `E2`.

**Parâmetros de saída**
- Nenhum.

---

# Sessão: Validações

## [V1] Validações: Validar compatibilidade da versão alvo do Spring com a versão do Java

**Objetivo** (informativo, não executável) 
Antes de qualquer modificação, validar que a versão do Java configurada em cada módulo é compatível com a versão alvo do Spring (Boot ou Framework) para a qual se deseja atualizar.

**Fontes de referência**
- `[DOC_SPRING_COMPATIBILITY]`: `[SKILL_DIR]/references/spring-compatibility.md`
- `[OUTPUT_MODULE_EXECUTION_PLAN]`: `[CONTROL_DIR]/module-execution-plan.json`
- `[OUTPUT_MODULE_HIERARCHY_GRAPH]`: `[CONTROL_DIR]/module-hierarchy-graph.json`

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Para cada módulo a ser migrado (lista `execution_order` do arquivo
   `[OUTPUT_MODULE_EXECUTION_PLAN]`), identifique a versão do Java configurada no
   módulo a partir do `[OUTPUT_MODULE_HIERARCHY_GRAPH]`.
2. Valide se a versão do Java de cada módulo é compatível com as versões alvo do
   Spring (`[spring-boot-target-version]` e `[spring-framework-target-version]`),
   usando a coluna `Spring Boot Line` do `[DOC_SPRING_COMPATIBILITY]`.
3. Se algum módulo usar uma versão do Java incompatível, registre
   `#### Status: ❌ ERRO` identificando o módulo e as versões envolvidas.

**Critério de conclusão**
Todos os módulos de `execution_order` usam uma versão do Java compatível com as versões alvo do Spring.

**Parâmetros de saída**
- Nenhum.

## [V2] Validações: Validar se o projeto está compilando e passando nos testes

**Objetivo** (informativo, não executável) 
Antes de qualquer modificação, garantir que o projeto compila e que os testes passam, assegurando que a atualização partirá de um estado funcional.

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Execute `mvn clean install` redirecionando **todo o output (stdout e stderr)
   para um arquivo de log** em `[WORK_DIR]/v2-mvn-clean-install.log`.
   - **NUNCA use `tee`** nem qualquer mecanismo que escreva no stdout — o objetivo é manter o contexto limpo.
   - Exemplo: `mvn -B clean install > [WORK_DIR]/v2-mvn-clean-install.log 2>&1; echo "EXIT_CODE=$?"`
2. Leia o arquivo de log e extraia **apenas** o status final com `grep`:
   - Exemplo: `grep -E 'BUILD SUCCESS|BUILD FAILURE' [WORK_DIR]/v2-mvn-clean-install.log`
3. Interprete o resultado:
   - `BUILD SUCCESS` e `EXIT_CODE=0` → etapa concluída com sucesso.
   - `BUILD FAILURE` ou `EXIT_CODE!=0` → extraia as linhas de erro real (ignore warnings de código depreciado) e registre `#### Status: ❌ ERRO` informando que o projeto possui erros de compilação ou testes quebrados que precisam ser corrigidos antes de prosseguir.
   - **Não tente corrigir** os erros nesta etapa.

**Critério de conclusão**
`mvn clean install` terminou com `BUILD SUCCESS` e `EXIT_CODE=0`.

**Parâmetros de saída**
- Nenhum.

---

# Sessão: Execuções

## [E1] Execuções: Atualizar Spring no módulo

**Tipo:** template

**Objetivo** (informativo, não executável)
Atualizar o Spring Boot e o Spring Framework do módulo indicado por esta etapa, delegando a execução ao `workflow-executor`, que roda o `module-upgrade-workflow` como um subprocesso autossuficiente (executor genérico + controlador + workflow). Esta é uma etapa-modelo: ela não é executada diretamente — o controlador a expande (via `[P5]`) em uma instância por módulo, e cada instância chega com o módulo-alvo identificado no título da etapa.

**Fontes de referência**
- `[PROMPT_WORKFLOW_EXECUTOR]`: `[SKILL_DIR]/prompts/workflow-executor.prompt.md`
- `[MODULE_UPGRADE_WORKFLOW]`: `[SKILL_DIR]/workflows/module-upgrade-workflow.md`
- `[OUTPUT_MODULE_HIERARCHY_GRAPH]`: `[CONTROL_DIR]/module-hierarchy-graph.json`
- `[MODULE_OUTPUT_DIR]`: `[SKILL_OUTPUT_DIR]/module-upgrade/{module-artifact-id}`. Subpasta de saída **deste** módulo (com seus `control/` e `work/`), concentrada na raiz do projeto e nomeada pelo `{module-artifact-id}` — **nunca** dentro do diretório do módulo.

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Identifique qual módulo do projeto será processado: ele está indicado no título desta etapa (`Atualizar Spring no módulo {module-name}`).
2. Carregue os dados desse módulo a partir do `[OUTPUT_MODULE_HIERARCHY_GRAPH]` e extraia:
   - `{module-project-dir}`: caminho completo do diretório do módulo.
   - `{module-artifact-id}`: o `artifact_id` do módulo (campo `artifact_id` do nó no grafo). É ele que nomeia a subpasta de saída do módulo sob `[SKILL_OUTPUT_DIR]/module-upgrade` (ver `[MODULE_OUTPUT_DIR]`) — nunca use o caminho do módulo para isso. **Os logs ficam na raiz do projeto, não dentro do módulo.**
   - `{spring-boot-source-version}`: versão ORIGINAL do Spring Boot configurada no módulo, conforme o grafo. Considere apenas `Major.Minor` (descarte o patch). Use `N/A` se o módulo não usar Spring Boot.
   - `{spring-framework-source-version}`: versão ORIGINAL do Spring Framework configurada no módulo, conforme o grafo. Considere apenas `Major.Minor` (descarte o patch). Use `N/A` se o módulo não usar Spring Framework.
   - **Importante:** a "versão original" vem exclusivamente do grafo (capturado antes de qualquer atualização); nunca releia essa informação do `pom.xml`, pois o módulo pai já pode ter sido atualizado.
3. Delegue a um subagente anônimo, usando a tool `#task`, a execução do `module-upgrade-workflow` pelo `[PROMPT_WORKFLOW_EXECUTOR]` para atualizar o Spring neste módulo:
   - No campo `prompt`, instrua: `"Leia e execute o prompt [PROMPT_WORKFLOW_EXECUTOR] com os seguintes parâmetros: workflow-file: [MODULE_UPGRADE_WORKFLOW], output-dir: [MODULE_OUTPUT_DIR], name: module-upgrade, resume: [resume], params: {\"spring-boot-source-version\": \"{spring-boot-source-version}\", \"spring-framework-source-version\": \"{spring-framework-source-version}\", \"spring-boot-target-version\": \"[spring-boot-target-version]\", \"spring-framework-target-version\": \"[spring-framework-target-version]\", \"project-dir\": \"{module-project-dir}\"}. Carregue APENAS este prompt; não abra o SKILL.md nem outros *.prompt.md."` — substituindo cada placeholder pelo valor concreto (inclusive os caminhos reais de `[PROMPT_WORKFLOW_EXECUTOR]` e `[MODULE_UPGRADE_WORKFLOW]`, e o `{module-artifact-id}` que compõe o `[MODULE_OUTPUT_DIR]`). O `output-dir` deve apontar para a subpasta do módulo **na raiz do projeto** (`[MODULE_OUTPUT_DIR]`), nunca para dentro do diretório do módulo.
   - No campo `description`, use `Spring Upgrade {module-name}`.
4. Aguarde o retorno (`task_result`) — o `task_result` é o único critério de avaliação — e execute **uma** destas ações:
   - **Contém `Status Final: SUCESSO`** → conclua a etapa com sucesso.
   - **Contém `Status Final: WARNING`** → registre `#### Status: ⚠️ WARNING` e prossiga.
   - **Contém `Status Final: ERRO`** → registre `#### Status: ❌ ERRO`.
   - **Não contém `Status Final: {SUCESSO|WARNING|ERRO}`** → reexecute (máximo 3 tentativas), alterando o parametro `resume` para `true`, para que a reexecução continue de onde parou. Após 3 tentativas sem sucesso, registre `#### Status: ❌ ERRO` com o retorno exato recebido.

**Critério de conclusão**
O `[PROMPT_WORKFLOW_EXECUTOR]` retornou `Status Final: SUCESSO` (ou `WARNING`) para o módulo desta etapa.

**Parâmetros de saída**
- Nenhum.

## [E2] Execuções: Garantir compilação, testes e publicação local

**Objetivo** (informativo, não executável) 
Garantir que o projeto inteiro compila, que os testes passam e que os artefatos são publicados localmente com as novas versões do Spring Boot e do Spring Framework.

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Execute `mvn clean install` redirecionando **todo o output (stdout e stderr)
   para um arquivo de log** em `[WORK_DIR]/e2-mvn-clean-install.log`.
   - **NUNCA use `tee`** nem qualquer mecanismo que escreva no stdout — o objetivo é manter o contexto limpo.
   - Exemplo: `mvn -B clean install > [WORK_DIR]/e2-mvn-clean-install.log 2>&1; echo "EXIT_CODE=$?"`
2. Leia o log e extraia o status final (`BUILD SUCCESS` / `BUILD FAILURE`).
3. Se `BUILD SUCCESS` → a etapa está concluída (compilou, os testes passaram e
   os artefatos já foram publicados localmente). Encerre com sucesso.
4. Se `BUILD FAILURE` → **classifique a natureza da falha pelo log** e aplique o
   diagnóstico correspondente. Como o build é *fail-fast*, os dois tipos nunca
   ocorrem juntos: ou quebra na compilação (e os testes nem chegam a rodar), ou
   compilou e quebrou em um teste.
   - **Falha de COMPILAÇÃO** (log contém `COMPILATION ERROR`, aponta
     `arquivo.java:[linha,coluna]`):
     1. Analise o erro de compilação.
     2. Identifique a causa (API removida, import inválido, incompatibilidade de tipo etc.).
   - **Falha de TESTE** (log contém o bloco `Tests run: ... Failures: ... Errors: ...`
     e/ou a seção `Failed tests:` com stack trace):
     1. Analise o stack trace do teste.
     2. Identifique se a falha é no código da funcionalidade do produto ou no próprio teste.
        - Seja muito criterioso: só considere que a falha é no teste se tiver absoluta certeza de que o código do produto está correto.
5. Aplique a correção obedecendo as **Regras de correção** e repita o ciclo a
   partir do `Passo 1`, obedecendo o **Limite de ciclos**.

**Regras de correção**
1. Parta da premissa de que, antes da atualização, o projeto compilava e os testes passavam — validado pelo `mvn clean install` da etapa de validação, antes de qualquer alteração. Logo, se está quebrando agora, o problema provavelmente está relacionado à atualização do Spring Boot ou do Spring Framework.
2. Sempre tente corrigir os erros de compilação e as falhas de teste antes de considerar que o problema não pode ser resolvido no escopo da skill.
3. Só refatore código se for necessário para o projeto compilar e os testes passarem.
4. Foque no essencial para compilar e passar nos testes, sem alterar a lógica de negócio.
5. Verifique se o erro se relaciona a alguma biblioteca removida no upgrade (se necessário, execute um `git diff`). Se tiver relação, readicione a biblioteca e reexecute a compilação e os testes. Se a readição causar conflitos de versão, teste com exclusões seletivas nas dependências transitivas.
   - Alguns projetos legados ainda dependem de que a biblioteca `spring-security-oauth2` esteja presente, mesmo após o upgrade. Nesses casos, readicione a dependência mesmo sendo incompatível com a nova versão do Spring Boot, e lide com os conflitos de versão conforme necessário.
6. Evite alterar a versão ou as coordenadas de dependências que já foram ajustadas em etapas anteriores do upgrade (o `git diff` mostra quais foram modificadas). Dê preferência a **ajustar o código** para não depender mais do Spring antigo. Não repita a mesma alteração de versão entre ciclos; se não for viável resolver pelo código, registre `#### Status: ❌ ERRO` em vez de ficar oscilando a versão. (Exceção: readicionar libs legadas da regra 5, como `spring-security-oauth2`.)
7. Se não for possível corrigir dentro do escopo da skill, registre `#### Status: ❌ ERRO` detalhando o problema.

**Limite de ciclos**
Execute no máximo 10 ciclos de análise e correção no total (contador único, independente de a falha ser de compilação ou de teste). Se após 10 ciclos o `mvn clean install` ainda não atingir `BUILD SUCCESS`, registre `#### Status: ❌ ERRO` com um relatório detalhado dos erros.

**Critério de conclusão**
O `mvn clean install` terminou com `BUILD SUCCESS`: o projeto compila, os testes passam e os artefatos foram publicados localmente.

**Parâmetros de saída**
- Nenhum.
