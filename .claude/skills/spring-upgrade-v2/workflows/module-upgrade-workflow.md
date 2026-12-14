# Workflow — module-upgrade

**Este arquivo não deve ser lido diretamente pelo agente.**
As etapas são entregues uma a uma pelo script `orchestration-steps-controller.py`.

---

## Objetivo do Workflow

Este workflow atualiza **um único módulo Maven** para as versões-alvo do Spring Boot
e/ou Spring Framework. Ele roda como subprocesso do orquestrador, que processa os
módulos **um a um, em ordem de dependência**: quando este módulo é processado, aqueles
de que ele depende já foram atualizados e publicados localmente; ao final, este módulo
também é publicado localmente, para que os próximos o resolvam já atualizado.

**Premissa de partida:** antes de todo o processo, o projeto inteiro compilava e passava
nos testes (validado pelo orquestrador). Logo, **qualquer quebra observada aqui é
consequência da atualização do Spring** — use isso para orientar o diagnóstico de
problemas e imprevistos.

**Limites de atuação:** restrinja as alterações a este módulo (`[project-dir]`); a única
exceção é ajustar versões de bibliotecas no módulo pai. Corrija apenas o necessário para
compilar e passar nos testes, **sem alterar a lógica de negócio**.

A execução deve seguir **rigorosamente, uma etapa por vez, na ordem exata em que o
controlador as entregar**. Não antecipe, não pule, não reordene nem combine etapas, e
não execute nada que não tenha sido repassado na etapa atual. Este bloco é apenas
contexto para orientar decisões diante de imprevistos — **não** é um roteiro de execução.

---

# Sessão: Preparação

## [P1] Preparação: Criar lista com todas as versões do Spring a serem processadas

**Objetivo** (informativo, não executável)
Definir todas as versões do Spring Boot e do Spring Framework que precisam ser processadas entre a versão original (recebida nos parâmetros) e a versão alvo. Essa lista permite que as etapas seguintes analisem e apliquem alterações de **todas as versões intermediárias**, garantindo uma atualização incremental e segura, em vez de pular direto para a versão alvo.

**Fontes de referência**
- `[DOC_SPRING_COMPATIBILITY]`: `[SKILL_DIR]/references/spring-compatibility.md`

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Carregue os dados de compatibilidade do arquivo `[DOC_SPRING_COMPATIBILITY]` (colunas `Spring Boot Line` e `Spring Framework Line`).
2. Se o módulo usa **Spring Boot** (`[spring-boot-source-version]` diferente de vazio ou `N/A`), defina `[spring-boot-versions-to-upgrade]`:
   - Lista de **todas** as versões `Major.Minor` (descartando patches), a partir de `[spring-boot-source-version]` (exclusive) até `[spring-boot-target-version]` (inclusive), em **ordem crescente**, usando a coluna `Spring Boot Line` para identificar as versões válidas.
   - Exemplo: original `3.3` e alvo `4.0` → `3.4, 3.5, 4.0`.
   - Se não houver versões a processar, defina `N/A`.
3. Se o módulo usa **Spring Framework** (`[spring-framework-source-version]` diferente de vazio ou `N/A`), defina `[spring-framework-versions-to-upgrade]` de forma análoga, usando a coluna `Spring Framework Line`:
   - Exemplo: original `6.0` e alvo `6.2` → `6.1, 6.2`.
   - Se não houver versões a processar, defina `N/A`.
4. Se, em algum dos casos, a versão original do Spring (Boot ou Framework) for **maior** que a versão alvo, registre `#### Status: ❌ ERRO` informando que a versão alvo é menor que a original.

**Critério de conclusão**
`[spring-boot-versions-to-upgrade]` e `[spring-framework-versions-to-upgrade]` estão definidas — cada uma como uma lista crescente de versões `Major.Minor` ou como `N/A` — coerentes com as versões de entrada do módulo.

**Parâmetros de saída**
- `[spring-boot-versions-to-upgrade]`: lista das versões do Spring Boot a processar (`Major.Minor`, em ordem crescente, da original exclusive até a alvo inclusive), ou `N/A`.
- `[spring-framework-versions-to-upgrade]`: lista das versões do Spring Framework a processar (`Major.Minor`, em ordem crescente, da original exclusive até a alvo inclusive), ou `N/A`.

---

# Sessão: Execuções

## [E1] Execuções: Executar receita OpenRewrite do Spring Boot

**Objetivo** (informativo, não executável)
Executar a receita do OpenRewrite para uma atualização determinística do módulo. Esta etapa sempre deve ser executada usando a receita do **Spring Boot**, mesmo para módulos que utilizam apenas Spring Framework, pois a receita do Spring Boot contempla internamente as migrações do Spring Framework, do Spring Security e do Spring Cloud, evitando a necessidade de executar várias receitas manualmente. A única decisão desta etapa é se executa uma receita customizada Matera ou a receita oficial do OpenRewrite, sendo a receita customizada Matera prioritária.

**Fontes de referência**
- `[MATERA_SPRING_BOOT_CUSTOM_RECIPE]`: `[SKILL_DIR]/openrewrite/recipes/rewrite.spring-boot.from-{major-origem}.{minor-origem}-to-{major-alvo}.{minor-alvo}.yml`, onde `{major-origem}` e `{minor-origem}` correspondem à versão recebida no parâmetro `[spring-boot-source-version]` (nunca releia essa versão do `pom.xml`), e `{major-alvo}` e `{minor-alvo}` à versão alvo do Spring Boot (`[spring-boot-target-version]`). Não considere arquivos cujos nomes não sigam esse padrão.
- `[WORK_DIR]`: diretório onde os logs desta etapa devem ser gravados (definido nos `## Parâmetros globais` do executor).

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
- Execute esta etapa **somente** se `[spring-boot-source-version]` ou `[spring-framework-source-version]` for diferente de vazio ou `N/A`. Caso contrário, registre a etapa como `N/A` e conclua.
1. Determine a receita OpenRewrite a ser executada (Customizada Matera **ou** Oficial OpenRewrite). Para isso, verifique se existe o arquivo `[MATERA_SPRING_BOOT_CUSTOM_RECIPE]`.
   - Exemplo: `ls -la [MATERA_SPRING_BOOT_CUSTOM_RECIPE] 2>/dev/null || echo "FILE_NOT_FOUND"`
   - **Se existir**, defina a receita Customizada Matera e extraia:
     - `{full-path-to-recipe}`: caminho completo do arquivo da receita customizada.
     - `{recipe-name}`: nome da receita, encontrado nas primeiras linhas do arquivo, no atributo `name`.
   - **Se não existir**, utilize a receita oficial do OpenRewrite `org.openrewrite.java.spring.boot{major-alvo}.UpgradeSpringBoot_{major-alvo}_{minor-alvo}`, onde `{major-alvo}` e `{minor-alvo}` correspondem à versão alvo do `[spring-boot-target-version]`.
2. Execute a receita OpenRewrite no módulo via linha de comando.
   - Antes de executar, defina `timeout=5400000` (1h30), pois a execução da receita pode ultrapassar 60 minutos.
   - Informe ao usuário se está usando uma receita customizada ou oficial.
   - Redirecione **todo o output (stdout e stderr)** para `[WORK_DIR]/[name]-e1-openrewrite.log`, a partir da raiz do módulo (`[project-dir]`). **NUNCA use `tee`**.
   - Exemplo de comando para receita **customizada**:
     ```bash
      mvn --non-recursive -B -U org.openrewrite.maven:rewrite-maven-plugin:run \
        --define rewrite.recipeArtifactCoordinates=org.openrewrite.recipe:rewrite-spring:RELEASE \
        --define rewrite.configLocation={full-path-to-recipe} \
        --define rewrite.activeRecipes={recipe-name} \
        --define rewrite.exportDatatables=false \
        --define rewrite.exclusions=".*/**" \
        > [WORK_DIR]/[name]-e1-openrewrite.log 2>&1; echo "EXIT_CODE=$?"
     ```
   - Exemplo de comando para receita **oficial**:
     ```bash
      mvn --non-recursive -B -U org.openrewrite.maven:rewrite-maven-plugin:run \
        --define rewrite.recipeArtifactCoordinates=org.openrewrite.recipe:rewrite-spring:RELEASE \
        --define rewrite.activeRecipes=org.openrewrite.java.spring.boot3.UpgradeSpringBoot_3_5 \
        --define rewrite.exportDatatables=false \
        --define rewrite.exclusions=".*/**" \
        > [WORK_DIR]/[name]-e1-openrewrite.log 2>&1; echo "EXIT_CODE=$?"
     ```
   - **Aguarde o término natural do comando antes de prosseguir**:
     - A execução da receita OpenRewrite pode levar vários minutos (mais de 60min).
     - O comando é bloqueante; o modelo será NOTIFICADO automaticamente quando terminar.
     - **NUNCA** execute comandos de verificação, monitoramento ou acompanhamento do estado — aguarde o término natural do comando.
3. Valide se a execução foi bem-sucedida usando **exclusivamente o código de retorno** do comando.
   - Código de retorno `0` → sucesso; diferente de `0` → erro.
   - **Em caso de sucesso**, conclua a etapa.
   - **Em caso de erro**, verifique se é contornável:
     - Se o erro estiver relacionado à falta de definição da propriedade `${swt.classifier}`, adicione o parâmetro `-Dswt.classifier=win32.win32.x86_64` ao comando e reexecute a receita. (Contorno para uma biblioteca muito antiga, com `pom.xml` corrompido, presente em alguns projetos legados.)
     - Se o erro foi porque a receita oficial da versão alvo não existe (ex.: `Recipe(s) not found`), descubra a receita oficial mais próxima do alvo dentro do mesmo Major (maior minor ≤ alvo) e reexecute com ela. Se não houver nenhuma receita dentro do mesmo Major, retorne erro.
     - Se for contornável por outro motivo, aplique o ajuste necessário e reexecute a receita.
     - Se **não** for contornável, registre `#### Status: ❌ ERRO` com o detalhamento do erro.
   - **Não tente compilar o projeto nesta etapa.**

**Critério de conclusão**
A receita OpenRewrite do Spring Boot foi executada com código de retorno `0`; ou a etapa foi registrada como `N/A` por o módulo não utilizar Spring (`[spring-boot-source-version]` e `[spring-framework-source-version]` ambos vazios ou `N/A`).

**Parâmetros de saída**
- Nenhum.

## [E2] Execuções: Padronizar versões de dependências via BOM do Spring Boot

**Objetivo** (informativo, não executável)
Garantir que o módulo tenha o gerenciamento de versões centralizado pelo BOM do Spring Boot. Módulos baseados apenas em Spring Framework passam a declarar o BOM do Spring Boot no `<dependencyManagement>` (apenas para gerenciar versões, sem incluir efetivamente as dependências do Spring Boot). A padronização em si é delegada ao sub-processo `bom-standardize`, executado pelo `workflow-executor`.

**Fontes de referência**
- `[PROMPT_WORKFLOW_EXECUTOR]`: `[SKILL_DIR]/prompts/workflow-executor.prompt.md`
- `[BOM_STANDARDIZE_WORKFLOW]`: `[SKILL_DIR]/workflows/bom-standardize-workflow.md`

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Verifique se esta etapa se aplica ao módulo usando as versões de origem recebidas nos parâmetros (`[spring-framework-source-version]` e `[spring-boot-source-version]`) — não releia o `pom.xml`.
   - **Se `[spring-framework-source-version]` for `N/A`** (módulo sem Spring Framework, incluindo agregadores `pom`): registre `#### Status: ◻️ N/A` e conclua, sem delegar.
   - **Se `[spring-boot-source-version]` for diferente de `N/A`** (módulo já baseado em Spring Boot): registre `#### Status: ◻️ N/A` e conclua, sem delegar.
   - **Caso contrário** (módulo Spring Framework puro): prossiga. Se o BOM já estiver presente por herança de um parent, o próprio `bom-standardize` o detecta e apenas padroniza as versões.
2. Delegue a um subagente anônimo, via tool `#task`, a execução do sub-processo `bom-standardize` pelo `[PROMPT_WORKFLOW_EXECUTOR]`:
   - No campo `prompt`, instrua: `"Leia e execute o prompt [PROMPT_WORKFLOW_EXECUTOR] com os seguintes parâmetros: workflow-file: [BOM_STANDARDIZE_WORKFLOW], output-dir: [OUTPUT_DIR], name: spring-boot-bom-standardize-deps, resume: [resume], params: {\"spring-boot-target-version\": \"[spring-boot-target-version]\", \"project-dir\": \"[project-dir]\"}. Carregue APENAS este prompt; não abra o SKILL.md nem outros *.prompt.md."` — substituindo cada placeholder pelo valor concreto (inclusive os caminhos reais de `[PROMPT_WORKFLOW_EXECUTOR]`, `[BOM_STANDARDIZE_WORKFLOW]` e `[OUTPUT_DIR]`). A derivação da versão completa (patch) do Spring Boot é feita **dentro** do sub-processo BOM; aqui passa-se apenas `[spring-boot-target-version]` (`Major.Minor`).
   - No campo `description`, use `BOM standardize {module-name}`.
3. Aguarde o retorno (`task_result`) — único critério de avaliação — e execute **uma** destas ações:
   - **Contém `Status Final: SUCESSO`** → conclua a etapa com sucesso.
   - **Contém `Status Final: WARNING`** → registre `#### Status: ⚠️ WARNING` e prossiga.
   - **Contém `Status Final: ERRO`** → registre `#### Status: ❌ ERRO`.
   - **Não contém `Status Final: {SUCESSO|WARNING|ERRO}`** → reexecute (máximo 3 tentativas), alterando o parametro `resume` para `true`, para que a reexecução continue de onde parou. Após 3 tentativas sem sucesso, registre `#### Status: ❌ ERRO` com o retorno exato recebido.
- **Não tente compilar o projeto nesta etapa.**

**Critério de conclusão**
O módulo já era baseado em Spring Boot (etapa `N/A`); ou o sub-processo `bom-standardize` retornou `Status Final: SUCESSO` (ou `WARNING`) e o módulo passou a ter o BOM do Spring Boot gerenciando as versões.

**Parâmetros de saída**
- Nenhum.

## [E3] Execuções: Atualizar dependências (internas e externas) vinculadas ao Spring

**Objetivo** (informativo, não executável)
Atualizar as dependências do módulo que ainda apontam para versões do Spring incompatíveis com o alvo — e que não foram migradas pela receita do OpenRewrite —, separando-as em internas (Matera) e externas (terceiros), cada uma com seu fluxo. A execução é delegada ao sub-processo `update-dependencies`, rodado pelo `workflow-executor`. **Não compile o projeto** nesta etapa.

**Fontes de referência**
- `[PROMPT_WORKFLOW_EXECUTOR]`: `[SKILL_DIR]/prompts/workflow-executor.prompt.md`
- `[UPDATE_DEPENDENCIES_WORKFLOW]`: `[SKILL_DIR]/workflows/update-dependencies-workflow.md`

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Delegue a um subagente anônimo, via tool `#task`, a execução do sub-processo `update-dependencies` pelo `[PROMPT_WORKFLOW_EXECUTOR]`:
   - No campo `prompt`, instrua: `"Leia e execute o prompt [PROMPT_WORKFLOW_EXECUTOR] com os seguintes parâmetros: workflow-file: [UPDATE_DEPENDENCIES_WORKFLOW], output-dir: [OUTPUT_DIR], name: update-dependencies, resume: [resume], params: {\"spring-boot-target-version\": \"[spring-boot-target-version]\", \"spring-framework-target-version\": \"[spring-framework-target-version]\", \"project-dir\": \"[project-dir]\"}. Carregue APENAS este prompt; não abra o SKILL.md nem outros *.prompt.md."` — substituindo cada placeholder pelo valor concreto (inclusive os caminhos reais de `[PROMPT_WORKFLOW_EXECUTOR]`, `[UPDATE_DEPENDENCIES_WORKFLOW]` e `[OUTPUT_DIR]`).
   - No campo `description`, use `Update dependencies {module-name}`.
2. Aguarde o retorno (`task_result`) — único critério de avaliação — e execute **uma** destas ações:
   - **Contém `Status Final: SUCESSO`** → conclua a etapa com sucesso.
   - **Contém `Status Final: WARNING`** → registre `#### Status: ⚠️ WARNING` e prossiga.
   - **Contém `Status Final: ERRO`** → registre `#### Status: ❌ ERRO`.
   - **Não contém `Status Final: {SUCESSO|WARNING|ERRO}`** → reexecute (máximo 3 tentativas), alterando o parametro `resume` para `true`, para que a reexecução continue de onde parou. Após 3 tentativas sem sucesso, registre `#### Status: ❌ ERRO` com o retorno exato recebido.
- **Não tente compilar o projeto nesta etapa.**

**Critério de conclusão**
O sub-processo `update-dependencies` retornou `Status Final: SUCESSO` (ou `WARNING`), tendo processado as dependências internas e externas incompatíveis do módulo.

**Parâmetros de saída**
- Nenhum.

## [E4] Execuções: Revisar guias oficiais do Spring Boot (Migration Guide e Release Notes)

**Objetivo** (informativo, não executável)
Aplicar no módulo as mudanças descritas nos documentos oficiais do Spring Boot (Migration Guide e Release Notes) de cada versão a processar, cobrindo ajustes que a receita do OpenRewrite não contempla. A execução é delegada ao sub-processo `review-spring-boot-guides`, rodado pelo `workflow-executor`. **Não compile o projeto** nesta etapa.

**Fontes de referência**
- `[PROMPT_WORKFLOW_EXECUTOR]`: `[SKILL_DIR]/prompts/workflow-executor.prompt.md`
- `[REVIEW_SPRING_BOOT_GUIDES_WORKFLOW]`: `[SKILL_DIR]/workflows/review-spring-boot-guides-workflow.md`

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Avalie a aplicabilidade desta etapa ao módulo:
   - Se `[spring-boot-versions-to-upgrade]` for `N/A`, **ou** se o `<packaging>` do `[project-dir]/pom.xml` for `pom` → a etapa não se aplica: registre `#### Status: ◻️ N/A` e conclua, sem delegar.
   - Caso contrário → prossiga para o passo 2.
2. Delegue a um subagente anônimo, via tool `#task`, a execução do sub-processo `review-spring-boot-guides` pelo `[PROMPT_WORKFLOW_EXECUTOR]`:
   - No campo `prompt`, instrua: `"Leia e execute o prompt [PROMPT_WORKFLOW_EXECUTOR] com os seguintes parâmetros: workflow-file: [REVIEW_SPRING_BOOT_GUIDES_WORKFLOW], output-dir: [OUTPUT_DIR], name: review-spring-boot-guides, resume: [resume], params: {\"spring-boot-versions-to-upgrade\": \"[spring-boot-versions-to-upgrade]\", \"project-dir\": \"[project-dir]\"}. Carregue APENAS este prompt; não abra o SKILL.md nem outros *.prompt.md."` — substituindo cada placeholder pelo valor concreto (inclusive os caminhos reais de `[PROMPT_WORKFLOW_EXECUTOR]`, `[REVIEW_SPRING_BOOT_GUIDES_WORKFLOW]` e `[OUTPUT_DIR]`).
   - No campo `description`, use `Review Spring Boot guides {module-name}`.
3. Aguarde o retorno (`task_result`) — único critério de avaliação — e execute **uma** destas ações:
   - **Contém `Status Final: SUCESSO`** → conclua a etapa com sucesso.
   - **Contém `Status Final: WARNING`** → registre `#### Status: ⚠️ WARNING` e prossiga.
   - **Contém `Status Final: ERRO`** → registre `#### Status: ❌ ERRO`.
   - **Não contém `Status Final: {SUCESSO|WARNING|ERRO}`** → reexecute (máximo 3 tentativas), alterando o parametro `resume` para `true`, para que a reexecução continue de onde parou. Após 3 tentativas sem sucesso, registre `#### Status: ❌ ERRO` com o retorno exato recebido.
- **Não tente compilar o projeto nesta etapa.**

**Critério de conclusão**
O módulo não se aplica (etapa `N/A`); ou o sub-processo `review-spring-boot-guides` retornou `Status Final: SUCESSO` (ou `WARNING`), tendo aplicado as mudanças dos guias oficiais do Spring Boot das versões a processar.

**Parâmetros de saída**
- Nenhum.

## [E5] Execuções: Revisar guias oficiais do Spring Framework (Upgrading Guide e Release Notes)

**Objetivo** (informativo, não executável)
Aplicar no módulo as mudanças descritas nos documentos oficiais do Spring Framework (Upgrading Guide e Release Notes) de cada versão a processar, cobrindo ajustes que a receita do OpenRewrite não contempla. A execução é delegada ao sub-processo `review-spring-framework-guides`, rodado pelo `workflow-executor`. **Não compile o projeto** nesta etapa.

**Fontes de referência**
- `[PROMPT_WORKFLOW_EXECUTOR]`: `[SKILL_DIR]/prompts/workflow-executor.prompt.md`
- `[REVIEW_SPRING_FRAMEWORK_GUIDES_WORKFLOW]`: `[SKILL_DIR]/workflows/review-spring-framework-guides-workflow.md`

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Avalie a aplicabilidade desta etapa ao módulo:
   - Se `[spring-framework-versions-to-upgrade]` for `N/A`, **ou** se o `<packaging>` do `[project-dir]/pom.xml` for `pom` → a etapa não se aplica: registre `#### Status: ◻️ N/A` e conclua, sem delegar.
   - Caso contrário → prossiga para o passo 2.
2. Delegue a um subagente anônimo, via tool `#task`, a execução do sub-processo `review-spring-framework-guides` pelo `[PROMPT_WORKFLOW_EXECUTOR]`:
   - No campo `prompt`, instrua: `"Leia e execute o prompt [PROMPT_WORKFLOW_EXECUTOR] com os seguintes parâmetros: workflow-file: [REVIEW_SPRING_FRAMEWORK_GUIDES_WORKFLOW], output-dir: [OUTPUT_DIR], name: review-spring-framework-guides, resume: [resume], params: {\"spring-framework-versions-to-upgrade\": \"[spring-framework-versions-to-upgrade]\", \"project-dir\": \"[project-dir]\"}. Carregue APENAS este prompt; não abra o SKILL.md nem outros *.prompt.md."` — substituindo cada placeholder pelo valor concreto (inclusive os caminhos reais de `[PROMPT_WORKFLOW_EXECUTOR]`, `[REVIEW_SPRING_FRAMEWORK_GUIDES_WORKFLOW]` e `[OUTPUT_DIR]`).
   - No campo `description`, use `Review Spring Framework guides {module-name}`.
3. Aguarde o retorno (`task_result`) — único critério de avaliação — e execute **uma** destas ações:
   - **Contém `Status Final: SUCESSO`** → conclua a etapa com sucesso.
   - **Contém `Status Final: WARNING`** → registre `#### Status: ⚠️ WARNING` e prossiga.
   - **Contém `Status Final: ERRO`** → registre `#### Status: ❌ ERRO`.
   - **Não contém `Status Final: {SUCESSO|WARNING|ERRO}`** → reexecute (máximo 3 tentativas), alterando o parametro `resume` para `true`, para que a reexecução continue de onde parou. Após 3 tentativas sem sucesso, registre `#### Status: ❌ ERRO` com o retorno exato recebido.
- **Não tente compilar o projeto nesta etapa.**

**Critério de conclusão**
O módulo não se aplica (etapa `N/A`); ou o sub-processo `review-spring-framework-guides` retornou `Status Final: SUCESSO` (ou `WARNING`), tendo aplicado as mudanças dos guias oficiais do Spring Framework das versões a processar.

**Parâmetros de saída**
- Nenhum.

## [E6] Execuções: Garantir compilação, testes e publicação local do módulo

**Objetivo** (informativo, não executável)
Garantir que o módulo compila, que seus testes passam e que o artefato atualizado é publicado no repositório local — para que os módulos seguintes, que dependem deste, resolvam já a versão atualizada. Esta é a etapa que **efetivamente compila** o módulo (as etapas anteriores deferem a compilação para cá); o `clean install` project-wide, como verificação final, é responsabilidade do processo dono (o orquestrador), após todos os módulos.

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Execute `mvn --non-recursive clean install` a partir de `[project-dir]`, redirecionando **todo o output (stdout e stderr) para um arquivo de log** em `[WORK_DIR]/[name]-e6-mvn-clean-install.log`.
   - **NUNCA use `tee`** nem qualquer mecanismo que escreva no stdout — o objetivo é manter o contexto limpo.
   - Exemplo: `mvn --non-recursive -B clean install > [WORK_DIR]/[name]-e6-mvn-clean-install.log 2>&1; echo "EXIT_CODE=$?"`
2. Leia o log e extraia o status final (`BUILD SUCCESS` / `BUILD FAILURE`).
   - Exemplo: `grep -E 'BUILD SUCCESS|BUILD FAILURE' [WORK_DIR]/[name]-e6-mvn-clean-install.log`
3. Se `BUILD SUCCESS` e `EXIT_CODE=0` → a etapa está concluída (o módulo compilou, os testes passaram e o artefato foi publicado localmente). Encerre com sucesso.
4. Se `BUILD FAILURE` ou `EXIT_CODE!=0` → **classifique a natureza da falha pelo log** e aplique o diagnóstico correspondente. Como o build é *fail-fast*, os dois tipos nunca ocorrem juntos: ou quebra na compilação (e os testes nem chegam a rodar), ou compilou e quebrou em um teste.
   - **Falha de COMPILAÇÃO** (log contém `COMPILATION ERROR`, aponta `arquivo.java:[linha,coluna]`):
     1. Analise o erro de compilação.
     2. Identifique a causa (API removida, import inválido, incompatibilidade de tipo etc.).
   - **Falha de TESTE** (log contém o bloco `Tests run: ... Failures: ... Errors: ...` e/ou a seção `Failed tests:` com stack trace):
     1. Analise o stack trace do teste.
     2. Identifique se a falha é no código da funcionalidade do produto ou no próprio teste. Seja muito criterioso: só considere que a falha é no teste se tiver absoluta certeza de que o código do produto está correto.
5. Aplique a correção obedecendo as **Regras de correção** e repita o ciclo a partir do `Passo 1`, obedecendo o **Limite de ciclos**.

**Regras de correção**
1. Parta da premissa de que, antes da atualização, o módulo compilava e os testes passavam — validado por um `mvn clean install` completo do projeto, executado em sessão anterior pelo processo que te delegou, antes de qualquer alteração (dado confiável; não precisa revalidar). Logo, se está quebrando agora, o problema provavelmente está relacionado à atualização do Spring Boot ou do Spring Framework.
2. Sempre tente corrigir os erros de compilação e as falhas de teste antes de considerar que o problema não pode ser resolvido no escopo da skill.
3. Só refatore código se for necessário para o módulo compilar e os testes passarem; foque no essencial, sem alterar a lógica de negócio.
4. Restrinja as correções ao módulo (`[project-dir]`); não altere outros módulos. A única exceção é a atualização de versões de bibliotecas definidas em um módulo pai, que deve ser feita no módulo pai.
5. Verifique se o erro se relaciona a alguma biblioteca removida no upgrade (se necessário, execute um `git diff`). Se tiver relação, readicione a biblioteca e reexecute. Se a readição causar conflitos de versão, teste com exclusões seletivas nas dependências transitivas.
   - Alguns projetos legados ainda dependem de que a biblioteca `spring-security-oauth2` esteja presente mesmo após o upgrade. Nesses casos, readicione a dependência mesmo incompatível com a nova versão do Spring Boot, e lide com os conflitos de versão conforme necessário.
6. Evite alterar a versão ou as coordenadas de dependências que já foram ajustadas em etapas anteriores do upgrade (o `git diff` mostra quais foram modificadas). Dê preferência a **ajustar o código** para não depender mais do Spring antigo. Não repita a mesma alteração de versão entre ciclos; se não for viável resolver pelo código, registre `#### Status: ❌ ERRO` em vez de ficar oscilando a versão. (Exceção: readicionar libs legadas da regra 5, como `spring-security-oauth2`.)
7. Se não for possível corrigir dentro do escopo da skill, registre `#### Status: ❌ ERRO` detalhando o problema.

**Limite de ciclos**
Execute no máximo 10 ciclos de análise e correção no total (contador único, independente de a falha ser de compilação ou de teste). Se após 10 ciclos o `mvn --non-recursive clean install` ainda não atingir `BUILD SUCCESS`, registre `#### Status: ❌ ERRO` com um relatório detalhado dos erros.

**Critério de conclusão**
O `mvn --non-recursive clean install` do módulo terminou com `BUILD SUCCESS` e `EXIT_CODE=0`: o módulo compila, os testes passam e o artefato atualizado foi publicado no repositório local.

**Parâmetros de saída**
- Nenhum.
