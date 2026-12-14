---
name: java-upgrade-8-to-17
description: >
  Realiza a migração de projetos Java 8 para Java 17 de forma automática. Use esta skill sempre que o usuário pedir para migrar, atualizar ou fazer upgrade de um projeto Java 8 para Java 17, mencionar termos como "subir versão do Java", "migrar Java 8 para 17", "atualizar Java para 17" ou "upgrade Java 17".
user-invocable: true
disable-model-invocation: true
argument-hint: '(opcional) <project-dir> - caminho absoluto do projeto/módulo a ser migrado'
---

**IMPORTANTE — ANTES DE QUALQUER AÇÃO:**
1. Leia, compreenda e assuma como obrigatórias todas as instruções e regras das seções `## Propósito`, `## Parâmetros de entrada`, `## Parâmetros globais` e `## Regras Gerais Obrigatórias`. Elas definem o contexto, os valores de entrada, os caminhos e arquivos usados por todas as etapas, e os invariantes que valem durante toda a execução. Nenhuma etapa deve ser executada sem que essas seções tenham sido lidas e estejam sendo obedecidas.
2. Só depois disso, inicie a execução pela etapa `## Preparação` -> `### P1 - Definição workflow execução (#todowrite)`, que define a lista e a ordem das etapas a serem seguidas. Depois siga as etapas seguintes na ordem definida no Workflow.

# Skill: java-upgrade-8-to-17

## Propósito
Realizar a migração de projetos ou módulos Maven baseados em Java 8 para Java 17, aplicando apenas as alterações estritamente necessárias para que o projeto compile e os testes sejam executados com sucesso na nova versão.

A skill atua apenas no módulo ou projeto definido pelo diretório de trabalho do prompt, sem propagar para módulos filhos. Para projetos multi-módulos, a skill deve ser executada individualmente no POM Pai e em cada módulo relevante.

A migração é realizada em etapas bem definidas: primeiro aplica a receita automatizada do OpenRewrite, depois identifica e corrige manualmente os pontos não cobertos pela receita, e por fim valida compilação e testes. O foco é na automação máxima, intervindo manualmente apenas quando estritamente necessário.

A skill foi estruturada por etapas, cada uma com objetivos e passos bem definidos, e a sua assertividade depende do cumprimento integral de cada etapa, sem pular ou simplificar qualquer passo.

---

## Parâmetros de entrada
- `<project-dir>`: caminho completo do diretório do projeto/módulo no qual a skill deve atuar. Se não informado, usar o caminho absoluto do diretório de trabalho a partir do qual o agente ou CLI foi iniciado.

## Parâmetros globais
- `{SKILL_DIR}`: caminho completo do diretório da skill, onde estão localizados os arquivos de configuração e execução da skill.
- `{TMP_DIR}`: `<project-dir>/.tmp/skill-java-upgrade-8-to-17`. (Caminho do diretório temporário do projeto, onde devem ser armazenados arquivos temporários de execução da skill).
   - Limpar o diretório `{TMP_DIR}` antes de iniciar a execução da skill.

---

## Regras Gerais Obrigatórias
- **Execução integral e ordenada**: execute todas as etapas e todos os passos internos, integralmente e na ordem predefinida. Não pule, simplifique, reordene ou combine etapas, salvo quando houver instrução explícita do próprio prompt.
- **Como executar cada etapa**: em cada etapa, o bloco **Objetivo** é uma descrição informativa, para compreensão humana, e **não é executável**. Toda e qualquer ação a executar está **exclusivamente** no bloco **Passos a serem seguidos**, que é a **única fonte de verdade** sobre o que e como fazer. Nunca execute, deduza ou infira ações a partir do **Objetivo**.
- **Separação de responsabilidades**: execute cada etapa de forma independente, sem misturar responsabilidades ou antecipar atividades de etapas posteriores.
- **Análise completa**: antes de concluir uma etapa ou tomar qualquer decisão, analise todos os itens, fatos, instruções e resultados disponíveis relacionados a ela. Nunca tome decisões com base em uma análise parcial.
- **Dados de ferramentas são obrigatórios**: qualquer dado retornado por tools, skills, prompts ou outros recursos deve ser analisado integralmente antes de prosseguir ou tomar decisões.
- **Sem suposições**: trabalhe somente com informações concretas disponíveis. Não invente, infira ou presuma informações ausentes. Quando não for possível determinar algo, registre WARNING ou ERROR conforme apropriado e prossiga.
- **Foco no essencial** - Aplicar apenas as alterações estritamente necessárias para que o projeto compile e os testes passem em Java 17. Não refatorar, não modernizar desnecessariamente, não aplicar boas práticas além do escopo de compatibilidade.
- **Execução autônoma e contínua**: execute a skill sem pausas, interrupções ou solicitações de intervenção manual. Nunca use a tool question. Não solicite aprovação ou confirmação durante a execução.
- **Aguarde operações demoradas**: operações como compilação, testes e execução de receitas OpenRewrite devem ser aguardadas até a conclusão real. Não interrompa uma operação por demora ou limite de tempo. Configure ferramentas com timeout explícito de pelo menos 3600000 ms (1 hora), em vez de usar o timeout padrão. Avalie o resultado somente após o término, considerando o código de saída e o log completo.
- **Prioridade à completude e precisão**: priorize completude, precisão e rastreabilidade em vez de velocidade.
- **Use `{TMP_DIR}` como diretório temporário do projeto** - Todos os arquivos temporários de execução da skill devem ser armazenados em `{TMP_DIR}`.
- **Escopo de atuação**: esse prompt deve atuar apenas no módulo especificado pelo parâmetro `<project-dir>`. Não altere outros módulos do projeto, mesmo que eles possuam dependências com o módulo em questão. A única exceção é a atualização das versões de bibliotecas, caso estas estejam definidas em um módulo pai. Nesse caso, a atualização das versões de bibliotecas deve ser realizada no módulo pai.

---

## Preparação

### P1 - Definição workflow execução (#todowrite)
- Use a tool `#todowrite` para criar o workflow de execução descrito abaixo e acompanhar cada etapa.
- Execute sequencialmente na ordem apresentada, sem pular ou reordenar.
- Só inicie o próximo passo quando o passo atual estiver concluído.
- Workflow de execução (TODOs):
   ```
      [ ] Preparação
      [ ] P1 - Definição workflow execução (#todowrite)
      [ ] P2 - Definir Escopo de Atuação
      [ ] Validação
      [ ] V1 - Validar se o projeto está compilando e passando nos testes
      [ ] Execução
      [ ] E1 - Executar Receita OpenRewrite para Java 17
      [ ] E2 - Sobrescrever Configurações Java Herdadas do POM Parent
      [ ] E3 - Identificar Alterações Adicionais Necessárias
      [ ] E4 - Aplicar Correções Adicionais Identificadas
      [ ] E5 - Garantir Compilação e Testes após Migração
      [ ] Relatório
   ```

### P2 - Definir Escopo de Atuação
**Objetivo**: Determinar as fronteiras estritas de execução desta skill. A atuação deve ser isolada em um único nível — seja no POM Pai ou em um módulo filho — definido exclusivamente pelo caminho `<project-dir>`. A skill não deve propagar comandos para módulos filhos, nem interagir lateralmente com outros módulos.

**Passos a serem seguidos**:

1. Criar o diretório `{TMP_DIR}` caso não exista, ou limpar seu conteúdo caso já exista.
2. Ler o arquivo `<project-dir>/pom.xml` e verificar se existe a seção `<modules>`.
3. Extrair, caso a seção exista, a lista de todos os módulos filhos declarados nas tags `<module>`.
4. Determinar o caminho absoluto para cada módulo filho encontrado.
   - O diretório do módulo será a resolução de `<project-dir>/{valor-da-tag-module}`. Utilizar sempre o caminho absoluto final, resolvendo eventuais caminhos relativos.
5. Definir e registrar as fronteiras de atuação utilizando a seguinte estrutura de listas:
   - `<sources-outside-scope>`: lista contendo os caminhos absolutos de todos os módulos filhos identificados (deixar vazia se não houver filhos).
   - `<sources-inside-scope>`: lista com os caminhos dos arquivos e subdiretórios pertencentes ao diretório de trabalho atual (`<project-dir>`), excluindo rigorosamente qualquer diretório listado em `<sources-outside-scope>`.
6. Identificar a versão atual do Java configurada no projeto, verificando em ordem de prioridade:
   - Propriedades `<java.version>`, `<maven.compiler.source>` ou `<maven.compiler.target>` no `pom.xml`.
   - Plugin `maven-compiler-plugin` com configurações `<source>` e `<target>`.
   - Armazenar em `<java-source-version>`. Se não encontrada, registrar como `WARNING` e assumir Java 8.
7. Aplicar as seguintes restrições como regras absolutas para todas as etapas e ações subsequentes desta skill:
   - **Comandos Maven**: sempre adicionar a flag `--non-recursive` (ou `-N`) para impedir a propagação do build para os módulos filhos.
   - **Escopo de análises e ações**: sempre restringir toda leitura, alteração ou criação de arquivos ao escopo definido em `<sources-inside-scope>`.
   - **Bloqueio de atuação**: nunca acessar, modificar ou criar arquivos dentro dos diretórios listados em `<sources-outside-scope>`.

---

## Validação

### V1 - Validar se o projeto está compilando e passando nos testes
**Objetivo**: Antes de qualquer modificação, validar se o projeto compila e se os testes passam. Isso garante que a skill vai atuar em um projeto que está em um estado funcional. 

**Passos a serem seguidos**:
1. Executar `mvn --non-recursive clean compile test`, redirecionando **todo o output (stdout e stderr) para um arquivo de log** em `{TMP_DIR}/v2-mvn-clean-compile-test.log`.
   - **NUNCA usar `tee`** ou qualquer mecanismo que escreva no stdout. O objetivo é manter o contexto limpo.
   - Exemplo: `mvn --non-recursive -B clean compile test > {TMP_DIR}/v2-mvn-clean-compile-test.log 2>&1; echo "EXIT_CODE=$?"`
2. Após a execução, ler o arquivo de log e extrair apenas o status final usando `grep`:
   - Buscar por `BUILD SUCCESS`, `BUILD FAILURE` e o código de retorno.
   - Exemplo: `grep -E 'BUILD SUCCESS|BUILD FAILURE' {TMP_DIR}/v2-mvn-clean-compile-test.log`
3. Interpretar o resultado:
   - Se `BUILD SUCCESS` e `EXIT_CODE=0` → etapa concluída com sucesso.
   - Se `BUILD FAILURE` ou `EXIT_CODE!=0` → extrair as linhas de erro real (ignorar warnings de código depreciado). Emitir `ERROR` informando que o projeto possui erros de compilação ou testes quebrados, e que precisa ser corrigido antes de prosseguir. Interromper a execução.
- **Não tente corrigir** os erros de compilação ou testes nesta etapa.

---

## Execução

### E1 - Executar Receita OpenRewrite para Java 17

**Objetivo**: Aplicar automaticamente a receita oficial do OpenRewrite para migrar o projeto de Java 8 para Java 17, cobrindo o maior número possível de alterações de forma automatizada.

**Passos a serem seguidos**:

1. Executar a receita OpenRewrite no projeto via linha de comando.
   - Antes de executar, defina timeout=5400000 (1:30 horas). 
   - Redirecione a saída para `{TMP_DIR}/openrewrite-execucao.log` a partir da raiz do projeto.
   - Exemplo de comando para receita oficial:
     ```bash
      mvn --non-recursive -B -U org.openrewrite.maven:rewrite-maven-plugin:run \
       --define rewrite.recipeArtifactCoordinates=org.openrewrite.recipe:rewrite-migrate-java:RELEASE \
       --define rewrite.activeRecipes=org.openrewrite.java.migrate.UpgradeToJava17 \
       --define rewrite.exportDatatables=false \
       > {TMP_DIR}/openrewrite-execucao.log 2>&1; echo "EXIT_CODE=$?"
     ```
   - **Aguardar o término da execução do comando, antes de prosseguir para o próximo passo**
      - **Sempre** aguarde a finalização natural do comando antes de executar qualquer outra ação.
      - A execução da receita OpenRewrite pode levar vários minutos.
      - O comando é bloqueante, o modelo será NOTIFICADO automaticamente quando terminar.
      - **NUNCA** execute comandos de verificação, monitoramento ou acompanhamento do estado, aguarde o término natural do comando.
2. Validar se a execução foi bem-sucedida, verificando o código de retorno do comando.
   - Utilize exclusivamente o código de retorno do comando como critério para determinar sucesso ou falha da execução.
   - Se o código de retorno for igual a `0`, representa sucesso; se for diferente de `0`, indica erro.
   - Em caso de sucesso, continuar com a execução.
   - Em caso de erro, verifique se o erro está relacionado à falta de definição da propriedade `${swt.classifier}`. Se sim, adicione o parâmetro `-Dswt.classifier=win32.win32.x86_64` ao comando de execução da receita do OpenRewrite. Esse é um contorno, devido ao uso de uma biblioteca muito antiga em alguns projetos, que possui o pom.xml corrompido e não tem versão mais atualizada.
   - Em qualquer outro caso de erro, emitir um `ERROR` informando que a execução da receita OpenRewrite falhou e interromper a execução.
   - Não tente compilar o projeto nesta etapa.

---

### E2 - Sobrescrever Configurações Java Herdadas do POM Parent

**Objetivo**: Garantir que o pom.xml do módulo declare explicitamente todas as configurações relacionadas à versão do Java como 17, sobrescrevendo qualquer valor herdado do parent ou de BOMs que ainda aponte para Java 8 ou versão incompatível.

**Passos a serem seguidos**:

1. Executar `mvn --non-recursive help:effective-pom` e salvar a saída em `{TMP_DIR}/effective-pom.xml`.
2. Analisar o effective-pom.xml e identificar todas as declarações, propriedades, configurações de plugin, regras de enforcer, toolchains ou qualquer outro elemento que fixe ou restrinja versão do Java para 8, 1.8 ou qualquer valor incompatível com Java 17.
3. Para cada item identificado, determinar se ele já está declarado no próprio `pom.xml` do módulo ou se é herdado do parent ou de BOM.
   - Itens já no módulo: atualizar diretamente.
   - Itens herdados: declarar explicitamente no módulo filho com valor 17 para sobrescrever a herança.
4. Regra geral: Qualquer configuração herdada que aponte para Java 8 ou versão incompatível com Java 17 deve ser sobrescrita no módulo filho. O módulo filho tem autoridade para sobrescrever o parent — não existem exceções que justifiquem interdição.
5. Registrar as alterações feitas para serem incluídas no relatório final.

---

### E3 - Identificar Alterações Adicionais Necessárias

**Objetivo**: Após a execução da receita OpenRewrite e das sobrescritas do effective-pom, realizar uma varredura criteriosa no projeto para identificar pontos que ainda precisam de ajuste para garantir compatibilidade com Java 17. O foco é apenas no que for essencial para compilação e execução.

**Passos a serem seguidos**:

1. Varrer todos os arquivos dentro de `<sources-inside-scope>` (código-fonte `.java`, arquivos de configuração como `.xml`, `.properties`, `.yml`, `.yaml`, e descritores como `MANIFEST.MF`).
2. Para cada arquivo varrido, identificar ocorrências dos itens da lista de verificação abaixo.
3. Para cada ocorrência identificada, criar um item na lista `<additional-fixes>`, contendo:
   - `arquivo`: caminho relativo do arquivo.
   - `linha`: número da linha afetada (quando aplicável).
   - `categoria`: categoria do problema (conforme lista de verificação abaixo).
   - `descricao`: descrição objetiva do problema encontrado.
   - `acao`: ação corretiva necessária.
4. Salvar a lista `<additional-fixes>` em `{TMP_DIR}/additional-fixes.json`.
5. Se nenhum item for encontrado, registrar explicitamente que a receita cobriu todas as alterações necessárias.

**Lista de verificação — categorias e critérios**:

#### CAT-01: APIs Removidas ou Modificadas no Java 9–17
- Uso de `sun.*` ou `com.sun.*` APIs internas (ex.: `sun.misc.BASE64Encoder`, `sun.misc.Unsafe` via reflexão não-parametrizada).
- Uso de `javax.*` que foi movido para `jakarta.*` (apenas se o projeto não usar Jakarta EE — nesse caso já seria coberto por outra skill).
- Chamadas a métodos removidos (ex.: `Thread.stop()`, `Thread.destroy()`, `Runtime.exec(String)` sem tratamento adequado).
- Uso de `SecurityManager` (removido no Java 17).
- Uso de `Applet` ou `AppletContext` (removidos).
- Uso de `RMISecurityManager`.

#### CAT-02: Reflexão Ilegal (Strong Encapsulation)
- Chamadas a `Field.setAccessible(true)`, `Method.setAccessible(true)` ou `Constructor.setAccessible(true)` em classes de pacotes internos do JDK (`java.lang`, `java.util`, módulos `java.*` não exportados).
- Uso de bibliotecas conhecidas que usam reflexão profunda (ex.: versões antigas de Lombok, Mockito, Objenesis, CGLIB, Javassist) — verificar apenas se a versão utilizada é incompatível com Java 17.
- Argumentos JVM `-illegal-access=permit` em scripts, arquivos de configuração ou variáveis de ambiente do projeto (ex.: `Makefile`, `Dockerfile`, `application.properties`, `JAVA_OPTS`).

#### CAT-03: Configuração do Compilador e Build
- Versão do compilador ainda configurada como `8`, `1.8` ou `"8"` em qualquer forma (propriedades, plugin, parent POM) que não tenha sido corrigida pela receita.
- Uso de `--add-opens` ou `--add-exports` no `pom.xml` (argumento do Surefire/Failsafe) que foram adicionados como workaround para Java 8 e que podem ser revisados.
- Presença de `<release>` com valor diferente de `17` no `maven-compiler-plugin`.
- Toolchains configuradas apontando para Java 8.
- Uso de `maven-compiler-plugin` com versão inferior a `3.8.0` (incompatível com a flag `--release`).

#### CAT-04: Dependências Incompatíveis com Java 17
- Dependências com versões conhecidamente incompatíveis com Java 17 (ex.: `tools.jar`, `rt.jar`, referências a `$JAVA_HOME/lib/`).
- Bibliotecas de bytecode manipulation em versões antigas (ex.: ASM < 7.0, CGLIB < 3.3, Javassist < 3.27).
- Uso de `com.sun.xml.bind:jaxb-impl` ou `javax.xml.bind:jaxb-api` sem o substituto correto (JAXB foi removido do JDK na versão 9).
- Uso de `javax.annotation:javax.annotation-api` sem a alternativa correta.
- Uso de `javax.activation:activation` sem a alternativa.

#### CAT-05: Sintaxe e Construções Obsoletas
- Uso de `_` (underscore) como identificador de variável isolado (ilegal no Java 9+).
- Uso de `@SuppressWarnings("deprecation")` em torno de APIs que foram efetivamente removidas (não apenas deprecadas) — indicar a necessidade de remoção da API.
- Declaração de variáveis com tipo `var` colidindo com nomes de classes existentes (edge case raro, mas verificar).

#### CAT-06: Arquivos de Configuração e Infraestrutura
- Dockerfiles ou scripts de CI/CD que apontam explicitamente para `java:8`, `openjdk:8`, `adoptopenjdk:8` ou equivalentes (registrar como `WARNING` pois estão fora do escopo do Maven, mas são importantes).
- Arquivos `.mvn/jvm.config` com flags incompatíveis com Java 17.
- Arquivos `.mvn/maven.config` com configurações de versão Java.

---

### E4 - Aplicar Correções Adicionais Identificadas

**Objetivo**: Para cada item da lista `<additional-fixes>` gerada na etapa E3, aplicar a correção necessária diretamente no código, de forma autônoma.

**Passos a serem seguidos**:

1. Carregar a lista `<additional-fixes>` do arquivo `{TMP_DIR}/additional-fixes.json`.
2. Se a lista estiver vazia, registrar que não há correções adicionais e prosseguir para a etapa E5.
3. Para cada item da lista, processar na seguinte ordem de prioridade: CAT-03 → CAT-04 → CAT-01 → CAT-02 → CAT-05 → CAT-06.
4. Para cada item, aplicar a correção conforme as **Regras de Correção** abaixo.
5. Após aplicar cada correção, atualizar o status do item na lista com `CORRIGIDO`, `WARNING` ou `ERROR`.
6. Ao final, salvar o resultado consolidado em `{TMP_DIR}/additional-fixes-result.json`.

**Regras de Correção**:

- **CAT-01 (APIs Removidas)**:
  - Substituir APIs removidas pelas alternativas padrão do Java 17 (ex.: `sun.misc.BASE64Encoder` → `java.util.Base64`; JAXB via dependência Maven; `SecurityManager` → remoção ou logging de aviso).
  - Se não houver alternativa direta identificável com certeza, registrar como `WARNING` descrevendo o problema e a ação manual necessária.

- **CAT-02 (Reflexão Ilegal)**:
  - Adicionar `--add-opens` necessários como argumentos do `maven-surefire-plugin` e `maven-failsafe-plugin` no `pom.xml`, somente para módulos do JDK efetivamente acessados.
  - Remover flags `-illegal-access=permit` de quaisquer arquivos de configuração do projeto, pois essa flag não existe no Java 17.
  - Se o uso de reflexão ilegal estiver em código da aplicação (não em biblioteca), substituir pelo equivalente público ou pelo mecanismo de exportação de módulo adequado.

- **CAT-03 (Compilador e Build)**:
  - Atualizar todas as propriedades (`<java.version>`, `<maven.compiler.source>`, `<maven.compiler.target>`, `<maven.compiler.release>`) para `17`.
  - Atualizar `maven-compiler-plugin` para versão `3.11.0` ou superior se estiver abaixo de `3.8.0`.
  - Remover ou atualizar configurações de toolchain que apontem para Java 8.
  - **Não remover** `--add-opens` que forem claramente necessários para testes com bibliotecas de terceiros.

- **CAT-04 (Dependências Incompatíveis)**:
  - Adicionar as dependências ausentes (`jakarta.xml.bind:jakarta.xml.bind-api`, `com.sun.xml.bind:jaxb-impl`, `jakarta.annotation:jakarta.annotation-api`, `jakarta.activation:jakarta.activation-api`) com versões compatíveis com Java 17.
  - Atualizar versões de ASM, CGLIB, Javassist e similares para versões compatíveis com Java 17 (ASM ≥ 9.0, CGLIB ≥ 3.3.0, Javassist ≥ 3.28.0).
  - Remover referências a `tools.jar` e `rt.jar`.

- **CAT-05 (Sintaxe Obsoleta)**:
  - Renomear variáveis cujo identificador seja `_` (underscore isolado).
  - Para demais casos, aplicar a substituição mais conservadora possível.

- **CAT-06 (Infraestrutura)**:
  - Registrar como `WARNING` no relatório, indicando que arquivos de infraestrutura (Dockerfiles, CI/CD) precisam ser atualizados manualmente para referenciar Java 17.
  - **Não alterar** Dockerfiles ou scripts de CI/CD automaticamente, pois podem ter implicações além do escopo desta skill.
  - Remover ou atualizar flags incompatíveis em `.mvn/jvm.config` e `.mvn/maven.config`.

- **Regra geral**: Corrigir apenas o mínimo necessário. Não realizar refatorações de código, não aplicar features do Java 17 (records, sealed classes, etc.), não modernizar além do necessário para compilação e execução.

---

### E5 - Garantir Compilação e Testes após Migração

**Objetivo**: Confirmar que o projeto compila e os testes passam com Java 17 após todas as alterações realizadas nas etapas anteriores. Em caso de falha, identificar a causa, corrigir e repetir o ciclo.

**Passos a serem seguidos**:

1. Executar `mvn --non-recursive clean compile`, redirecionando **todo o output (stdout e stderr) para um arquivo de log** em `{TMP_DIR}/e5-mvn-clean-compile.log`.
   - **NUNCA usar `tee`** ou qualquer mecanismo que escreva no stdout. O objetivo é manter o contexto limpo.
   - Exemplo: `mvn --non-recursive -B clean compile > {TMP_DIR}/e5-mvn-clean-compile.log 2>&1; echo "EXIT_CODE=$?"`
2. Após a execução, ler o arquivo de log e extrair o status final (`BUILD SUCCESS`, `BUILD FAILURE`).
3. Se a compilação falhar (`BUILD FAILURE`):
   1. Analisar o erro de compilação.
   2. Identificar a causa: API removida, import inválido, incompatibilidade de tipo etc.
   3. Aplicar a correção no código afetado obedecendo as regras definidas no passo `**Regras de Correção**`.
   4. Repetir o ciclo a partir da compilação (`Passo 1`), obedecendo as regras definidas no passo `**Limite de ciclos**`.
4. Executar `mvn --non-recursive test` para executar os testes do projeto.
5. Se algum teste falhar:
   1. Analisar o stack trace do teste.
   2. Identificar se a falha é no código da funcionalidade do produto ou no próprio teste.
      - Seja muito criterioso nesta análise, só considere que a falha é no teste se tiver absoluta certeza que o código da funcionalidade do produto está correto.
   3. Aplicar a correção no código afetado obedecendo as regras definidas no passo `**Regras de Correção**`. 
   4. Repetir o ciclo a partir da compilação (`Passo 1`), obedecendo as regras definidas no passo `**Limite de ciclos**`.
- **Regras de Correção**:
   1. Corrigir apenas o que for necessário para que o projeto compile e os testes passem em Java 17.
   2. Não refatorar, não modernizar, não aplicar boas práticas além do estritamente necessário.
   3. Nunca tente atualizar uma dependência que já foi identificada e tratada nas etapas anteriores sem uma razão nova e concreta — isso pode gerar loops de atualização.
- **Limite de ciclos**: Para cada um dos casos (`compile` e `test`), executar no máximo **10 ciclos** de análise e correção. Se após 10 ciclos o projeto ainda não compilar ou os testes não passarem, interromper a execução e emitir `ERROR` com um relatório detalhado dos erros encontrados e das tentativas realizadas.

---

## Relatório

- Após a execução de todos os passos, montar um relatório final com os dados da execução.
- O relatório deve ser salvo em `{TMP_DIR}/java-upgrade-8-to-17-report.md` e também exibido no prompt.
- O relatório deve ser composto por:

   - Cabeçalho, seguindo o modelo:
      ```markdown
         # JAVA UPGRADE 8 TO 17 REPORT
         - **Projeto:** {project_path}
         - **Data de Execução:** {data_execucao formato `YYYY-MM-DD HH:mm:ss` (ex.: 2026-08-06 14:32:15)}
         - **Versão Java de Origem:** {java-source-version}
         - **Versão Java Alvo:** 17
         - **Ciclos de correção (compile):** {n}
         - **Ciclos de correção (test):** {n}
         - **Status Final:** {SUCESSO|ERRO|WARNING}
      ```
   - Para cada sessão (`Preparação`, `Validação`, `Execução`), exibir o título da sessão, seguindo o modelo:
      ```markdown
         ## Sessão: {Preparação | Validação | Execução}
      ```
   - Para cada etapa dentro de cada sessão, detalhar a sua execução, seguindo o modelo abaixo. Só inserir informações e dados que foram gerados naquela etapa. Não misture dados de etapas diferentes.
      ```markdown
         ### {Título da Etapa}
         #### Status: {✅ | ⚠️ | ❌}
         #### Ações Realizadas
            - {Resumo das ações e chamadas de tools/scripts realizadas}
         #### Dados Gerados
            - {Resumo dos dados gerados + valores das variáveis/parâmetros definidos, se aplicável}
         #### Alterações
            - {Resumo das alterações/modificações realizadas nos arquivos, se aplicável}
         #### Justificativa
            - {Justificativa das alterações realizadas}
         #### Erros
            - {Descrição detalhada do erro, se aplicável}

         ---

      ```
   - Ao final de todas as etapas, exibir as Considerações Finais, seguindo o modelo:
      ```markdown
        ## Considerações Finais
        - {Resumo do resultado final da execução}
        - {Lista de itens CAT-06 (infraestrutura) que precisam ser atualizados manualmente, se aplicável}
        - {Outras ações que precisam ser realizadas manualmente, se aplicável}
      ```

- Considere:
   - ✅ SUCESSO: todas as etapas foram concluídas com sucesso e não houve erros ou warnings registrados.
   - ⚠️ WARNING: todas as etapas foram concluídas, mas houve `WARNING` registrado em alguma das etapas (ex.: arquivos de infraestrutura que precisam de ajuste manual, testes pré-existentes que falhavam antes da migração).
   - ❌ ERRO: processo foi interrompido antes da conclusão completa de todas as etapas.
