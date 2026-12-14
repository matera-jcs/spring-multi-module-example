# Workflow — bom-standardize (Padronização de dependências via BOM do Spring Boot)

**Este arquivo não deve ser lido diretamente pelo agente.**
As etapas são entregues uma a uma pelo script `orchestration-steps-controller.py`, dirigido pelo `workflow-executor`.

## Objetivo do Workflow

Este sub-processo padroniza o gerenciamento de versões de dependências de **um módulo** pelo
**BOM do Spring Boot** (`spring-boot-dependencies`), tornando o BOM a fonte única das versões
do ecossistema Spring. Em módulos baseados apenas em Spring Framework, a inclusão do BOM no
`<dependencyManagement>` serve **exclusivamente para gerenciar versões** — **não** significa
incluir efetivamente as dependências do Spring Boot.

**Limites de atuação:** atue apenas sobre o módulo em `[project-dir]`. **Não compile o projeto
em nenhuma etapa** — a compilação é responsabilidade do processo dono (o módulo), após todas as
atualizações; aqui a validação se dá apenas via resolução de dependências.

A execução deve seguir **rigorosamente, uma etapa por vez, na ordem exata em que o controlador
as entregar**. Não antecipe, não pule, não reordene nem combine etapas, e não execute nada que
não tenha sido repassado na etapa atual. Este bloco é apenas contexto para orientar decisões
diante de imprevistos — **não** é um roteiro de execução.

---

# Sessão: Preparação

## [P1] Preparação: Derivar a versão completa (patch) do Spring Boot

**Objetivo** (informativo, não executável)
Obter a versão completa (com patch) do Spring Boot alvo a partir da versão `Major.Minor` recebida. Essa versão completa é necessária para declarar a propriedade `<spring.boot.version>` e para consultar o BOM nas etapas seguintes.

**Fontes de referência**
- `[DOC_SPRING_COMPATIBILITY]`: `[SKILL_DIR]/references/spring-compatibility.md`

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. No arquivo `[DOC_SPRING_COMPATIBILITY]`, localize a linha correspondente a `[spring-boot-target-version]` (coluna `Spring Boot Line`, ex.: `3.5.x` para `3.5`) e defina `[spring-boot-target-last-version]` com o valor da coluna `SB Last Patch` (ex.: `3.5` → `3.5.16`).
2. Se não for possível derivar a versão completa (linha não encontrada na referência), registre `#### Status: ❌ ERRO`.

**Critério de conclusão**
`[spring-boot-target-last-version]` está definida com a versão completa (`Major.Minor.Patch`) do Spring Boot alvo.

**Parâmetros de saída**
- `[spring-boot-target-last-version]`: versão completa (com patch) do Spring Boot alvo, derivada da coluna `SB Last Patch` da referência de compatibilidade.

---

# Sessão: Execuções

## [E1] Execuções: Incluir o BOM do Spring Boot no projeto

**Objetivo** (informativo, não executável)
Adicionar o BOM do Spring Boot (`spring-boot-dependencies`) no `<dependencyManagement>` do módulo, para que as versões das dependências do ecossistema Spring passem a ser gerenciadas de forma centralizada.

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Analise o POM efetivo do módulo e verifique se já existe o BOM do Spring Boot.
   - Execute `mvn --non-recursive help:effective-pom` a partir de `[project-dir]`, redirecionando a saída para `[WORK_DIR]/bom-e1-effective-pom.xml`.
   - Verifique, em `<dependencyManagement>`, se existe um `<dependency>` com `<artifactId>spring-boot-dependencies</artifactId>`.
2. **Se não existir**, insira o BOM no `pom.xml` do módulo:
   ```xml
      <dependencyManagement>
         <dependencies>
            <dependency>
               <groupId>org.springframework.boot</groupId>
               <artifactId>spring-boot-dependencies</artifactId>
               <version>${spring.boot.version}</version>
               <type>pom</type>
               <scope>import</scope>
            </dependency>
         </dependencies>
      </dependencyManagement>
   ```
   - Adicione a propriedade `<spring.boot.version>` em `<properties>`, com o valor de `[spring-boot-target-last-version]`.
3. **Se já existir**, não altere nada e prossiga.

**Critério de conclusão**
O módulo possui o BOM `spring-boot-dependencies` declarado em `<dependencyManagement>` (seja porque já existia, seja porque foi inserido), com a propriedade `<spring.boot.version>` definida quando aplicável.

**Parâmetros de saída**
- Nenhum.

## [E2] Execuções: Identificar as dependências gerenciadas pelo BOM do Spring Boot

**Objetivo** (informativo, não executável)
Obter a lista completa das dependências (e versões resolvidas) que o BOM do Spring Boot gerencia, para que as etapas seguintes possam remover do `pom.xml` as versões/declarações redundantes.

**Fontes de referência**
- `[SCRIPT_EXTRACT_SPRING_BOM]`: `[SKILL_DIR]/scripts/extract-effective-spring-bom-deps.py`

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Execute o script `[SCRIPT_EXTRACT_SPRING_BOM]` passando `[spring-boot-target-last-version]` como único argumento, redirecionando o stdout para um arquivo em `[WORK_DIR]`.
   - Exemplo: `python3 [SKILL_DIR]/scripts/extract-effective-spring-bom-deps.py [spring-boot-target-last-version] > [WORK_DIR]/bom-e2-managed-deps.json`
   - O script baixa o `spring-boot-dependencies` da versão informada, roda `help:effective-pom` sobre ele e extrai as dependências gerenciadas, com as versões já resolvidas.
2. Valide o arquivo gerado e carregue o campo `managed_dependencies` (formato `{"groupId:artifactId": "version"}`). Defina `[spring-boot-bom-managed-deps-file]` com o caminho completo desse arquivo.
3. Em caso de erro na execução do script (código de retorno diferente de `0` ou arquivo vazio), registre `#### Status: ❌ ERRO`.

**Critério de conclusão**
O arquivo com as dependências gerenciadas pelo BOM foi gerado em `[WORK_DIR]` e `[spring-boot-bom-managed-deps-file]` aponta para ele.

**Parâmetros de saída**
- `[spring-boot-bom-managed-deps-file]`: caminho completo do arquivo JSON (em `[WORK_DIR]`) com as dependências gerenciadas pelo BOM do Spring Boot.

## [E3] Execuções: Ajustar as declarações de `<dependencyManagement>`

**Objetivo** (informativo, não executável)
Remover do `<dependencyManagement>` do módulo as declarações que já são gerenciadas pelo BOM do Spring Boot, evitando duplicidade e conflito de versões.

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Carregue as dependências gerenciadas pelo BOM a partir do arquivo `[spring-boot-bom-managed-deps-file]`.
2. Identifique todas as declarações de `<dependency>` dentro de `<dependencyManagement>` do `pom.xml` do módulo.
3. Marque para remoção as que já estão definidas nas dependências gerenciadas pelo BOM (comparando por `groupId:artifactId`).
4. Remova do `pom.xml` as declarações marcadas.
5. Para cada versão removida que referenciava uma propriedade `${...}`, verifique se essa propriedade ainda é usada em outro lugar do `pom.xml`. Se não for, remova-a de `<properties>`.
6. Valide que nenhuma declaração remanescente em `<dependencyManagement>` está presente nas dependências gerenciadas pelo BOM.

**Critério de conclusão**
Nenhuma declaração de `<dependency>` em `<dependencyManagement>` do módulo colide com as dependências gerenciadas pelo BOM, e as propriedades órfãs correspondentes foram removidas.

**Parâmetros de saída**
- Nenhum.

## [E4] Execuções: Ajustar as declarações de `<dependencies>`

**Objetivo** (informativo, não executável)
Remover as versões explícitas das `<dependencies>` do módulo que já são gerenciadas pelo BOM do Spring Boot, deixando o BOM ditar a versão.

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Carregue as dependências gerenciadas pelo BOM a partir do arquivo `[spring-boot-bom-managed-deps-file]`.
2. Identifique as declarações de `<dependency>` **com versão explícita** dentro de `<dependencies>` da raiz do `pom.xml` ou dentro de `<profile>`.
   - **Não** considere blocos dentro de `<dependencyManagement>` nem de `<plugin>`.
3. Marque para ajuste as que já estão definidas nas dependências gerenciadas pelo BOM (comparando por `groupId:artifactId`).
4. Remova apenas a **versão explícita** (`<version>`) dessas dependências marcadas, mantendo o restante da declaração.
5. Para cada versão removida que referenciava uma propriedade `${...}`, verifique se essa propriedade ainda é usada em outro lugar do `pom.xml`. Se não for, remova-a de `<properties>`.
6. Valide que nenhuma `<dependency>` com versão explícita (fora de `<dependencyManagement>`/`<plugin>`) permanece colidindo com as dependências gerenciadas pelo BOM.

**Critério de conclusão**
Nenhuma `<dependency>` em `<dependencies>` (raiz ou `<profile>`) mantém versão explícita para artefatos gerenciados pelo BOM, e as propriedades órfãs correspondentes foram removidas.

**Parâmetros de saída**
- Nenhum.

## [E5] Execuções: Validar as alterações

**Objetivo** (informativo, não executável)
Validar que as alterações nas declarações de dependências e propriedades foram aplicadas corretamente, sem introduzir erros de resolução ou conflitos de versão.

**Passos a serem seguidos** (única fonte de verdade — execute todos, na ordem)
1. Execute `mvn --non-recursive dependency:tree` a partir de `[project-dir]`, redirecionando **todo o output (stdout e stderr)** para um arquivo em `[WORK_DIR]` (ex.: `[WORK_DIR]/bom-e5-dependency-tree.log`). **Nunca use `tee`.**
2. Analise o resultado e verifique que **não** há erros de resolução nem conflitos de versão não resolvidos.
3. Se houver divergências, analise e corrija, tendo sempre em mente que o objetivo é **padronizar** as versões das dependências com as definidas no BOM do Spring Boot.
   - Se não for possível resolver dentro do escopo deste sub-processo, registre `#### Status: ❌ ERRO` detalhando o problema.
4. **Não compile o projeto** nesta etapa — a validação se dá apenas via `dependency:tree`.

**Critério de conclusão**
`mvn --non-recursive dependency:tree` executa sem erros de resolução nem conflitos de versão não resolvidos.

**Parâmetros de saída**
- Nenhum.
