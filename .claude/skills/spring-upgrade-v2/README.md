# spring-upgrade-v2

Skill para atualização coordenada de versão do **Spring Boot** e/ou **Spring Framework** em projetos Maven.

Ela utiliza o [OpenRewrite](https://docs.openrewrite.org/) como base e complementa o processo com análise e atualização de dependências, revisão dos guias oficiais do Spring, validação de compatibilidade do Java e validação de compilação e testes.

A forma de execução é **sempre a mesma**, independentemente do tamanho do projeto: a skill parte do diretório base informado, identifica a hierarquia e as dependências locais dos módulos sob ele, monta um grafo de precedência e atualiza os módulos sequencialmente, seguindo uma ordem topológica. Um projeto de módulo único é apenas o caso em que o grafo tem um só nó.

Você pode apontá-la para um projeto simples (um único `pom.xml`), para um projeto multi-módulo completo ou para um único módulo de um sistema maior — em todos os casos ela atua a partir do diretório base e de seus submódulos.

```markdown
**OBS:** A abordagem baseada em módulos, na qual cada módulo é processado integralmente antes do início do processamento do próximo, foi escolhida em vez de uma abordagem baseada em fases, na qual cada fase seria executada sobre todos os módulos.

Essa decisão é necessária porque muitos projetos possuem dependências entre seus módulos. Para que um módulo possa ser atualizado e validado corretamente, os módulos dos quais ele depende precisam estar previamente atualizados e, quando necessário, ter suas novas versões publicadas localmente. Dessa forma, o processamento segue a ordem de dependência entre os módulos, garantindo que cada módulo tenha acesso às versões já atualizadas de seus pré-requisitos.
```

---

## Pré-requisitos

### MCPs necessários

A skill utiliza os seguintes MCPs durante a análise e atualização de dependências:

| MCP | Para que é usado |
|-----|------------------|
| **Nexus MCP** (`mcp-sonatype_nexus`) | Consultar versões disponíveis de dependências no Nexus e classificar dependências internas da Matera e externas de terceiros. |
| **Context7 MCP** (`mcp_context7`) | Consultar documentação atualizada de bibliotecas externas e avaliar compatibilidade de versões. |

Esses MCPs devem estar configurados e disponíveis no ambiente de execução para que as dependências possam ser analisadas corretamente.

### Skills dependentes

Durante a atualização de dependências internas (Matera), o sub-workflow `update-dependencies` delega a atualização de cada biblioteca à skill **`maven-nexus-dependency-update`**, que precisa estar disponível no ambiente.

### Configuração dos MCPs no OpenCode

Adicione a configuração abaixo ao arquivo de configuração do OpenCode, normalmente em `opencode.json` ou no arquivo equivalente utilizado pelo ambiente:

```json
{
    "mcp": {
        "context7": {
            "type": "remote",
            "url": "https://mcp.context7.com/mcp",
            "enabled": true,
            "headers": {
                "CONTEXT7_API_KEY": "<CONTEXT7_API_KEY>"
            }
        },
        "nexus": {
            "type": "local",
            "enabled": true,
            "command": [
                "npx",
                "-y",
                "@brianveltman/sonatype-mcp",
                "--nexus-url",
                "https://awslnxnxs01.matera.com:8443",
                "--nexus-username",
                "svc-mcp-reader",
                "--nexus-password",
                "<NEXUS_PASSWORD>"
            ]
        }
    },
    "permission": {
        "task": "allow"
    },
    "subagent_depth": 4
}
```

#### Context7

1. Acesse o site do [Context7](https://context7.com/).
2. Gere uma API Key.
3. Substitua `<CONTEXT7_API_KEY>` pela chave gerada.

#### Nexus

A configuração do Nexus pode ser copiada conforme o exemplo acima. Substitua `<NEXUS_PASSWORD>` pela credencial disponibilizada para o ambiente.

### Configurações adicionais OpenCode

Além dos MCPs, a skill precisa das seguintes configurações no OpenCode:

| Configuração | Finalidade |
|--------------|------------|
| `permission.task: "allow"` | Permite que a skill e os subagentes utilizem a tool `#task` para delegar a atualização de cada módulo e cada sub-workflow a subagentes anônimos. |
| `subagent_depth: 4` | Define o limite de níveis de delegação em que um subagente pode disparar outro subagente.  |

Por padrão, o subagente pode não ter acesso a essas ferramentas. Sem task e subagent_depth, ele não consegue delegar as etapas internas necessárias para a atualização.

### Requisitos do projeto

- Projeto Maven com um `pom.xml` inicial.
- Versão alvo do Spring Boot ou do Spring Framework informada na invocação.
- Java compatível com a versão alvo do Spring.
- Projeto compilando e com os testes passando antes do início da atualização.

---

## Como invocar

A skill pode ser invocada informando uma versão alvo do Spring Boot ou do Spring Framework.

**Com versão do Spring Boot:**

```
/spring-upgrade-v2 Spring Boot 3.5
```

**Com versão do Spring Framework:**

```
/spring-upgrade-v2 Spring Framework 6.2
```

Também é possível informar o diretório base a partir do qual a skill deve atuar (o projeto inteiro, ou apenas um módulo de um sistema maior):

```
/spring-upgrade-v2 Spring Boot 3.5 /home/usuario/meu-projeto
```

Quando apenas uma versão é informada, a versão compatível do outro framework é obtida automaticamente a partir da tabela de compatibilidade do Spring.

Para retomar uma execução anterior interrompida, informe `resume: true`. Nesse caso os demais parametros de entrada são ignorados, pois são recuperados os valores da execução interrompida, que ficam armazenadas dentro do arquivo de controle de execução:

```
/spring-upgrade-v2 resume: true
```

Veja mais detalhes em [Retomando uma execução interrompida](#retomando-uma-execução-interrompida).

### Parâmetros de entrada

| Parâmetro | Obrigatório | Descrição |
|-----------|-------------|-----------|
| `[spring-boot-target-version]` | Sim, se a versão do Framework não for informada e `[resume]` for `false` | Versão alvo do Spring Boot, por exemplo, `Spring Boot 3.5`. |
| `[spring-framework-target-version]` | Sim, se a versão do Boot não for informada e `[resume]` for `false` | Versão alvo do Spring Framework, por exemplo, `Spring Framework 6.2`. |
| `[project-dir]` | Não | Caminho absoluto do diretório base a partir do qual a skill atua (a raiz do projeto ou um módulo específico). A skill descobre os módulos sob esse diretório. Se não informado, usa o diretório de trabalho atual (`pwd`). |
| `[resume]` | Não | Booleano (`true` ou `false`), padrão `false`. Retoma uma execução anterior interrompida a partir do arquivo de controle de execução, pulando as etapas já concluídas. Veja [Retomando uma execução interrompida](#retomando-uma-execução-interrompida). |

Se nenhuma versão alvo for informada e `[resume]` for `false`, a execução é interrompida com `ERROR`.

---

## Execução

A skill deve ser invocada **uma única vez**, a partir do diretório base que se deseja atualizar — ela descobre automaticamente todos os módulos sob esse diretório e não exige invocação manual por módulo.

O diretório base pode ser:

- um projeto simples, com um único `pom.xml`;
- um projeto multi-módulo completo, a partir do seu POM pai inicial;
- um único módulo de um sistema maior (o `pom.xml` desse módulo, mesmo que o parent seja externo).

Em qualquer um desses casos, a skill atua a partir do diretório base e de seus submódulos, lidando com estruturas de projeto variadas sem exigir preparação prévia. Entre os casos suportados:

- **parent interno ou externo** — o POM pai pode ser um módulo do próprio projeto ou externo (ex.: `spring-boot-starter-parent`);
- **múltiplos níveis de aninhamento** — módulos dentro de agregadores, em qualquer profundidade;
- **dependências entre módulos-irmãos** — respeitadas na ordem de atualização;
- **módulos sem Spring** — não interrompem a execução;
- **versões de Spring e Java distintas entre módulos** — cada módulo parte da sua própria versão.

Exemplo de estrutura multi-módulo:

```
meu-projeto/
├── pom.xml                          # POM pai inicial
├── modulo-a/
│   └── pom.xml                      # Módulo independente
├── modulo-b/
│   └── pom.xml                      # Depende do módulo A
└── grupo/
    ├── pom.xml                      # Módulo agregador intermediário
    └── modulo-c/
        └── pom.xml                  # Módulo em segundo nível
```

A execução segue **sempre** esta sequência:

1. Descobre a hierarquia e as dependências locais a partir do diretório base.
2. Gera o grafo de precedência dos módulos.
3. Calcula a ordem topológica de atualização.
4. Injeta no controle de execução uma etapa de atualização por módulo, na ordem calculada.
5. Valida Java, compilação e testes antes de modificar o projeto.
6. Atualiza os módulos sequencialmente, delegando cada um a um subagente.
7. Marca cada módulo como processado no estado da execução.
8. Compila o projeto inteiro, corrige o necessário e publica os artefatos localmente.

Um módulo só é atualizado depois que todos os módulos locais dos quais ele depende tiverem sido processados. Num projeto de módulo único, o plano contém apenas esse módulo.

---

## Retomando uma execução interrompida

A skill é capaz de retomar uma execução anterior que foi interrompida (por exemplo, por um erro ou por interrupção manual), sem repetir etapas já concluídas.

### Como funciona

Ao final de cada etapa, a skill grava um checkpoint no arquivo de controle de execução, marcando a etapa como concluída, e acrescenta o resultado ao relatório correspondente. Esses arquivos ficam no diretório temporário da skill (veja [O que a skill produz](#o-que-a-skill-produz)) e permitem reconstruir, a qualquer momento, o que já foi feito.

Ao informar `resume: true` em uma nova chamada, a skill:

1. Carrega o arquivo de controle da execução anterior, incluindo os parâmetros de entrada já registrados nele (versões alvo e diretório do projeto). A execução prossegue com esses parâmetros originais — quaisquer parâmetros informados novamente na chamada de retomada são ignorados.
2. Reaproveita os arquivos já gerados (relatório, grafo de hierarquia e plano de execução dos módulos) para reconstruir o contexto da execução anterior, sem recalcular o que já estava pronto.
3. Pula as etapas já concluídas e continua a execução a partir da primeira etapa ainda pendente.

Se a execução anterior tiver parado por causa de um erro, a etapa que falhou é reaberta e reprocessada na retomada — um marcador de retomada é adicionado ao relatório para separar a nova tentativa da anterior.

Esse controle existe de forma **independente em cada nível de execução**, cada um com o seu próprio arquivo de controle:

- **Orquestração**: controla a retomada das etapas de preparação, validação e coordenação do projeto, incluindo qual módulo estava sendo processado no momento da interrupção.
- **Atualização de cada módulo e seus sub-workflows**: ao delegar a atualização de um módulo — e cada sub-workflow dentro dele —, a skill repassa o mesmo valor de `resume`. Assim, se a execução for interrompida no meio da atualização de um módulo específico, a retomada não reinicia esse módulo do zero: ela continua o módulo (e o sub-workflow) de onde parou.

Se `resume: true` for informado mas não houver nenhuma execução anterior para retomar, a skill simplesmente inicia uma nova execução, sem gerar erro.

### Como invocar

```
/spring-upgrade-v2 resume: true
```

### Regras

- `[resume]` é opcional e o valor padrão é `false`.
- Em uma retomada, demais parâmetros informados na chamada da skill são ignorados.

---

## Receitas OpenRewrite customizadas

Por padrão, a skill executa a receita oficial do OpenRewrite para a versão alvo. É possível criar uma receita customizada da Matera para controlar as migrações aplicadas.

### Convenção de nomenclatura

A receita customizada deve ficar em `openrewrite/recipes/` e seguir o padrão:

```
rewrite.spring-boot.from-{CURRENT_MAJOR}.{CURRENT_MINOR}-to-{TARGET_MAJOR}.{TARGET_MINOR}.yml
```

Exemplos existentes:

```
rewrite.spring-boot.from-3.3-to-3.4.yml
rewrite.spring-boot.from-3.4-to-3.5.yml
rewrite.spring-boot.from-3.5-to-4.0.yml
```

A receita customizada somente é selecionada quando o nome corresponde à versão **de origem do módulo** (`[spring-boot-source-version]`) e à versão alvo. Caso não exista uma receita correspondente, a receita oficial do OpenRewrite é utilizada.

> A receita customizada substitui a receita oficial para aquela transição. Garanta que ela contenha todas as migrações necessárias.
>
> A etapa de OpenRewrite executa **sempre a receita do Spring Boot**, mesmo em módulos que usam apenas Spring Framework, pois a receita do Spring Boot já contempla internamente as migrações do Spring Framework, Spring Security e Spring Cloud.

### Estrutura de uma receita

O arquivo segue o formato padrão do OpenRewrite:

```yaml
type: specs.openrewrite.org/v1beta/recipe
name: matera.openrewrite.recipes.spring.boot.UpgradeSpringBoot_3_5
displayName: Migrate to Spring Boot 3.5
recipeList:
  - org.openrewrite.java.spring.boot3.SpringBootProperties_3_5
  - org.openrewrite.java.dependencies.UpgradeDependencyVersion:
      groupId: org.springframework.boot
      artifactId: "*"
      newVersion: 3.5.x
```

---

## O que a skill produz

### Alterações no código

- Atualização da versão do Spring Boot e/ou Spring Framework nos POMs.
- Atualização de dependências internas da Matera vinculadas ao Spring.
- Atualização de dependências externas de terceiros compatíveis com a versão alvo.
- Aplicação das migrações de código do OpenRewrite.
- Ajustes indicados pelos Migration Guides e Release Notes oficiais.
- Inclusão do BOM do Spring Boot no `dependencyManagement` quando necessário para módulos baseados apenas em Spring Framework.
- Correções de compilação e testes identificadas após a migração.

### Diretório temporário

Todo o conteúdo gerado pela skill é armazenado, **concentrado na raiz do projeto**, em:

```
{PROJECT_DIR}/.tmp/skill-spring-upgrade-v2/
```

Esse diretório funciona como repositório de auditoria da execução. **Todo o controle e os logs — inclusive os de cada módulo — ficam na raiz do projeto**, organizados em duas subpastas irmãs:

- **`orchestration/`** — controle e logs da orquestração do projeto inteiro (nível 1);
- **`module-upgrade/`** — um subdiretório por módulo, com o controle e os logs da atualização daquele módulo e dos seus sub-workflows (níveis 2 e 3).

Dentro de cada uma, o conteúdo é separado em `control/` (arquivos de controle: estado, relatório e artefatos da execução) e `work/` (logs e saídas de comando, para diagnóstico):

```
{PROJECT_DIR}/.tmp/skill-spring-upgrade-v2/
│
├── orchestration/                       # Nível 1 — orquestração do projeto inteiro
│   ├── control/                          # Estado, relatório e artefatos de controle da orquestração
│   │   ├── execution-state-orchestration.json   # Estado da orquestração (datas, parâmetros, etapas)
│   │   ├── report-orchestration.md              # Relatório da orquestração
│   │   ├── module-hierarchy-graph.json          # Hierarquia e versões dos módulos
│   │   └── module-execution-plan.json           # Ordem topológica (plano) dos módulos
│   └── work/                             # Logs e saídas de comando (ex.: builds mvn, logs dos scripts)
│
└── module-upgrade/                      # Níveis 2 e 3 — um subdiretório por módulo
    └── {artifact-id}/                    # Um por módulo, nomeado pelo seu artifactId
        ├── control/                      # Estado e relatório do módulo e de cada sub-workflow dele
        │   ├── execution-state-{name}.json   # Um par de arquivos por workflow de execução. {name} =
        │   └── report-{name}.md              #   module-upgrade, update-dependencies,
        │                                     #   review-spring-boot-guides, review-spring-framework-guides,
        │                                     #   spring-boot-bom-standardize-deps
        └── work/                         # Logs e saídas de comando do módulo, prefixados por {name}
```

Pontos importantes dessa estrutura:

- Um **workflow de execução** é uma rodada de um workflow (o arquivo de definição em `workflows/`) pelo executor + controlador — a orquestração, cada módulo e cada sub-workflow são, cada um, um workflow de execução.
- Cada **workflow de execução tem seu próprio par de arquivos de controle**: `execution-state-{name}.json` (estado: datas, parâmetros de entrada e status de cada etapa) e `report-{name}.md` (relatório detalhado). O `{name}` identifica o workflow de execução (`orchestration`, `module-upgrade`, `update-dependencies`, etc.), evitando colisão quando vários compartilham o mesmo `control/`.
- Os arquivos de `work/` são **logs e saídas de comando** (prefixados pelo `{name}` do workflow de execução que os gerou). Servem para diagnóstico; não são lidos proativamente durante a execução normal.
- O subdiretório de cada módulo é nomeado pelo seu **`artifact-id`** — **nunca** fica dentro do diretório do módulo no projeto.
- O diretório inteiro é removido e recriado do zero apenas em **novas execuções** (`resume: false`). Em retomadas (`resume: true`), tudo é preservado e reaproveitado.

### Arquivos de controle principais

Cada workflow de execução gera, no seu `control/`, um arquivo de estado (`execution-state-*.json`) e um relatório (`report-*.md`). O arquivo de estado registra os parâmetros de entrada e o status de cada etapa — é o que permite retomar de onde parou; o relatório é a versão legível do que foi executado, apensada etapa a etapa. Ambos são escritos exclusivamente pelo `orchestration-steps-controller.py`.

#### `orchestration/control/`

Existe um único, na raiz do projeto, para a orquestração do projeto inteiro.

- **execution-state-orchestration.json** — Arquivo de controle de execução do orquestrador principal. Registra os parâmetros de entrada e o andamento de cada etapa, e é quem coordena a atualização de todos os módulos, na ordem de dependência.
- **report-orchestration.md** — Relatório da orquestração do projeto inteiro: o passo a passo legível de cada etapa, com as ações realizadas, os dados gerados, as alterações e os erros.
- **module-hierarchy-graph.json** — Mapa dos módulos do projeto: a hierarquia entre eles, as dependências locais e as versões de Spring e Java de cada módulo, capturadas antes de qualquer alteração.
- **module-execution-plan.json** — Plano de atualização dos módulos: a ordem em que serão processados, calculada a partir das dependências entre eles (ordem topológica), para que cada módulo só seja atualizado depois dos que ele depende.

#### `module-upgrade/{artifact-id}/control/`

Existe um conjunto por módulo (um subdiretório por `artifact-id`), com o estado e o relatório do módulo e de cada sub-workflow executado nele.

- **execution-state-module-upgrade.json** — Arquivo de controle de execução da atualização do Spring do módulo em questão. Registra os parâmetros e o andamento de cada etapa da atualização daquele módulo.
- **report-module-upgrade.md** — Relatório da atualização do módulo: da receita OpenRewrite até a publicação local do artefato atualizado.
- **execution-state-spring-boot-bom-standardize-deps.json** — Arquivo de controle de execução da padronização das dependências pelo BOM do Spring Boot. Gerado apenas para módulos que usam somente Spring Framework.
- **report-spring-boot-bom-standardize-deps.md** — Relatório da padronização das dependências via BOM do Spring Boot.
- **execution-state-update-dependencies.json** — Arquivo de controle de execução da atualização das dependências do módulo vinculadas ao Spring, tanto internas (Matera) quanto externas (terceiros).
- **report-update-dependencies.md** — Relatório da atualização das dependências internas e externas.
- **execution-state-review-spring-boot-guides.json** — Arquivo de controle de execução da revisão dos guias oficiais do Spring Boot (Migration Guide e Release Notes) aplicada ao módulo.
- **report-review-spring-boot-guides.md** — Relatório da revisão dos guias oficiais do Spring Boot.
- **execution-state-review-spring-framework-guides.json** — Arquivo de controle de execução da revisão dos guias oficiais do Spring Framework (Upgrading Guide e Release Notes) aplicada ao módulo.
- **report-review-spring-framework-guides.md** — Relatório da revisão dos guias oficiais do Spring Framework.

#### Arquivos de trabalho (em `work/`)

Além dos arquivos de controle, cada `work/` guarda logs e saídas de comando, úteis para diagnóstico. Por exemplo:

- **{name}-e1-openrewrite.log** — saída completa da execução da receita OpenRewrite do módulo;
- **module-upgrade-e2-effective-pom.xml** — POM efetivo usado na padronização via BOM;
- **v2-mvn-clean-install.log** / **e2-mvn-clean-install.log** — logs dos builds de validação inicial e final do projeto;
- **{name}-...-scan.log** — logs intermediários de busca de dependências e varredura de guias.

---

## Como a skill funciona

> A partir daqui, o documento descreve o **funcionamento interno** da skill — voltado a quem vai mantê-la ou evoluí-la. Para apenas usá-la, as seções anteriores são suficientes.

A skill é construída sobre três papéis que se repetem em todos os níveis de execução:

- **Executor** — só executa a atividade que lhe é entregue; não decide a ordem nem conhece as etapas de antemão. Pede a próxima etapa, executa-a integralmente e registra o resultado. São executores o `SKILL.md` (nível 1) e o `workflow-executor` (genérico, reutilizado nos níveis 2 e 3).
- **Orquestrador / controlador** (`orchestration-steps-controller.py`) — controla a sequência: entrega uma etapa por vez, mantém o estado e o relatório da execução, expande etapas-modelo e decide retomada vs. nova execução. O executor nunca lê o workflow nem o estado diretamente.
- **Workflows** (`workflows/*.md`) — definem as atividades: cada etapa, seus passos, o critério de conclusão e os parâmetros de saída. São declarativos e consumidos apenas pelo controlador.

Esse trio se repete em **vários níveis** (orquestração → módulo → sub-workflows): cada nível é um executor dirigindo um controlador sobre o seu workflow. Algumas etapas rodam **no mesmo contexto** (ex.: preparação e validação da orquestração); outras são **delegadas a subagentes** via `#task` (a atualização de cada módulo e cada sub-workflow), o que isola o contexto e permite retomada independente.

---

## Etapas de execução

O diagrama abaixo mostra como os três níveis se encadeiam; em seguida, cada workflow é descrito etapa a etapa.

### Visão geral do fluxo
<pre> 
<b>SKILL.md</b>
    ▼ <b>orchestration-workflow</b>  
    │
    ├ Preparação
    │   P1 - Validar e normalizar parâmetros de entrada
    │   P2 - Atualizar os arquivos de referências
    │   P3 - Equalizar versões alvo do Spring Boot e Framework
    │   P4 - Escanear árvore de dependências dos módulos e montar ordem de execução
    │   P5 - Injetar etapas de atualização dos módulos 
    │
    ├ Validações
    │   V1 - Validar compatibilidade da versão alvo do Spring com a versão do Java
    │   V2 - Validar se o projeto está compilando e passando nos testes
    │
    └ Execuções
        E1.n  Atualizar Spring no módulo
        │
        │        ▼ <b>module-upgrade-workflow</b> - (subagente por módulo)
        │          │
        │          ├ Preparação
        │          │   P1 - Criar lista com todas as versões do Spring a serem processadas
        │          │
        │          └ Execuções
        │              E1 - Executar receita OpenRewrite do Spring Boot
        │              E2 - Padronizar versões de dependências via BOM do Spring Boot
        │              │
        │              │        ▼ <b>bom-standardize-workflow</b> - (subagente)
        │              │          ├ Preparação
        │              │          │   P1 - Derivar a versão completa (patch) do Spring Boot
        │              │          └ Execuções
        │              │              E1 - Incluir o BOM do Spring Boot no projeto
        │              │              E2 - Identificar as dependências gerenciadas pelo BOM do Spring Boot
        │              │              E3 - Ajustar as declarações de <dependencyManagement>
        │              │              E4 - Ajustar as declarações de <dependencies>
        │              │              E5 - Validar as alterações
        │              │
        │              E3 - Atualizar dependências (internas e externas) vinculadas ao Spring 
        │              │
        │              │        ▼ <b>update-dependencies-workflow</b> - (subagente)
        │              │          └ Execuções
        │              │              E1 - Identificar e classificar as dependências vinculadas ao Spring
        │              │              E2 - Atualizar dependências internas (Matera) 
        │              │              │     └─▶ skill /maven-nexus-dependency-update - (subagente por dependência)
        │              │              E3 - Atualizar dependências externas (terceiros) 
        │              │                    └─▶ «template deps externas»  -(subagente por dependência)
        │              │
        │              E4 - Revisar guias oficiais do Spring Boot (Migration Guide e Release Notes)
        │              │
        │              │        ▼ <b>review-spring-boot-guides-workflow</b> - (subagente)
        │              │          ├ Preparação
        │              │          │   P1 - Preparar e injetar as revisões de guias por versão 
        │              │          └ Execuções
        │              │              E1 - Revisão do Migration Guide do Spring Boot (por versão)
        │              │              E2 - Revisão do Release Notes do Spring Boot (por versão)
        │              │              E3 - Concluir a revisão de guias
        │              │
        │              E5 - Revisar guias oficiais do Spring Framework (Upgrading Guide e Release Notes)
        │              │
        │              │        ▼ <b>review-spring-framework-guides-workflow</b> - (subagente)
        │              │          ├ Preparação
        │              │          │   P1 - Preparar e injetar as revisões de guias por versão 
        │              │          └ Execuções
        │              │              E1 - Revisão do guia oficial do Spring Framework (por versão) 
        │              │              E2 - Concluir a revisão de guias
        │              │
        │              E6 - Garantir compilação, testes e publicação local do módulo
        │
        E2 - Garantir compilação, testes e publicação local
</pre>

### Descrição dos workflows e etapas

#### `orchestration-workflow` — Nível 1 (orquestração do projeto)

Prepara e valida o terreno, coordena a atualização dos módulos em ordem de dependência e faz a verificação final do projeto inteiro.

**Preparação**
- **P1 — Validar e normalizar parâmetros de entrada**: identifica a qual produto cada versão informada se refere, normaliza para `Major.Minor` e define o diretório base do projeto.
- **P2 — Atualizar os arquivos de referências**: garante que a tabela de compatibilidade e os guias oficiais contemplem as versões alvo; se alguma estiver ausente, executa os scripts que atualizam as referências.
- **P3 — Equalizar versões alvo do Spring Boot e Framework**: valida se as versões alvo são compatíveis entre si e, quando apenas uma foi informada, deriva a outra pela tabela de compatibilidade.
- **P4 — Escanear árvore de dependências dos módulos e montar ordem de execução**: executa os scripts que descobrem a hierarquia/grafo dos módulos e calculam a ordem topológica de atualização.
- **P5 — Injetar etapas de atualização dos módulos**: expande a etapa-modelo `E1` em uma etapa concreta `E1.n` por módulo, na ordem do plano.

**Validações**
- **V1 — Validar compatibilidade da versão alvo do Spring com a versão do Java**: confere se o Java configurado em cada módulo suporta a versão alvo do Spring.
- **V2 — Validar se o projeto está compilando e passando nos testes**: roda `mvn clean install` antes de qualquer alteração, estabelecendo o baseline funcional; interrompe a execução se falhar.

**Execuções**
- **E1.n — Atualizar Spring no módulo**: para cada módulo, delega a um subagente a atualização completa (via `module-upgrade-workflow`), respeitando a ordem de dependência.
- **E2 — Garantir compilação, testes e publicação local**: compila o projeto inteiro, corrige o necessário para compilar e passar nos testes, e publica os artefatos localmente.

#### `module-upgrade-workflow` — Nível 2 (atualização de um módulo)

Atualiza um único módulo Maven, orquestrando a receita OpenRewrite e os sub-workflows especializados, e publica o módulo atualizado no repositório local.

**Preparação**
- **P1 — Criar lista com todas as versões do Spring a serem processadas**: monta as listas incrementais de versões (Boot e/ou Framework) entre a versão original do módulo e a alvo, para uma atualização versão a versão.

**Execuções**
- **E1 — Executar receita OpenRewrite do Spring Boot**: roda a receita (customizada Matera ou oficial) para a migração determinística do código e das configurações.
- **E2 — Padronizar versões de dependências via BOM do Spring Boot**: delega ao sub-workflow `bom-standardize` (aplica-se apenas a módulos Spring Framework puro).
- **E3 — Atualizar dependências (internas e externas) vinculadas ao Spring**: delega ao sub-workflow `update-dependencies` as dependências que a receita não migrou.
- **E4 — Revisar guias oficiais do Spring Boot (Migration Guide e Release Notes)**: delega ao sub-workflow `review-spring-boot-guides`.
- **E5 — Revisar guias oficiais do Spring Framework (Upgrading Guide e Release Notes)**: delega ao sub-workflow `review-spring-framework-guides`.
- **E6 — Garantir compilação, testes e publicação local do módulo**: compila o módulo (`--non-recursive`), corrige o necessário e publica o artefato atualizado localmente, para que os próximos módulos o resolvam já atualizado.

#### `bom-standardize-workflow` — Nível 3 (padronização via BOM)

Centraliza o gerenciamento de versões de dependências pelo BOM do Spring Boot. Delegado por `E2` do módulo, apenas para módulos Spring Framework puro.

**Preparação**
- **P1 — Derivar a versão completa (patch) do Spring Boot**: obtém a versão completa (`Major.Minor.Patch`) do Spring Boot alvo a partir da tabela de compatibilidade.

**Execuções**
- **E1 — Incluir o BOM do Spring Boot no projeto**: declara o `spring-boot-dependencies` no `<dependencyManagement>` (apenas para gerenciar versões, sem incluir as dependências do Spring Boot).
- **E2 — Identificar as dependências gerenciadas pelo BOM do Spring Boot**: extrai, do BOM, quais dependências passam a ter versão gerenciada.
- **E3 — Ajustar as declarações de `<dependencyManagement>`**: alinha/remove as versões que agora são controladas pelo BOM.
- **E4 — Ajustar as declarações de `<dependencies>`**: remove as versões explícitas das dependências que o BOM passou a gerenciar.
- **E5 — Validar as alterações**: confere a resolução de dependências após os ajustes (sem compilar o projeto).

#### `update-dependencies-workflow` — Nível 3 (dependências internas e externas)

Atualiza as dependências do módulo que ainda apontam para versões do Spring incompatíveis com o alvo e que a receita não migrou. Delegado por `E3` do módulo.

**Execuções**
- **E1 — Identificar e classificar as dependências vinculadas ao Spring**: lista as dependências do Spring incompatíveis e as separa em internas (Matera) e externas (terceiros).
- **E2 — Atualizar dependências internas (Matera)**: para cada dependência interna, delega a atualização à skill `/maven-nexus-dependency-update` (um subagente por dependência).
- **E3 — Atualizar dependências externas (terceiros)**: para cada dependência externa, delega a avaliação de compatibilidade e a atualização/substituição a um template (um subagente por dependência).

#### `review-spring-boot-guides-workflow` — Nível 3 (guias do Spring Boot)

Aplica no módulo as mudanças dos documentos oficiais do Spring Boot de cada versão a processar, cobrindo o que a receita não contempla. Delegado por `E4` do módulo.

**Preparação**
- **P1 — Preparar e injetar as revisões de guias por versão**: expande as revisões em etapas concretas por versão (Migration Guide para versões `Major.0`; Release Notes para todas), na ordem crescente.

**Execuções**
- **E1 — Revisão do Migration Guide do Spring Boot (por versão)**: aplica as mudanças do Migration Guide da versão que impactam o módulo.
- **E2 — Revisão do Release Notes do Spring Boot (por versão)**: aplica as mudanças do Release Notes da versão (breaking changes, deprecations, removals, etc.) que impactam o módulo.
- **E3 — Concluir a revisão de guias**: etapa-âncora que encerra o sub-workflow após todas as revisões por versão.

#### `review-spring-framework-guides-workflow` — Nível 3 (guias do Spring Framework)

Aplica no módulo as mudanças dos documentos oficiais do Spring Framework de cada versão a processar. Delegado por `E5` do módulo.

**Preparação**
- **P1 — Preparar e injetar as revisões de guias por versão**: expande as revisões em uma etapa por versão do Framework, na ordem crescente.

**Execuções**
- **E1 — Revisão do guia oficial do Spring Framework (por versão)**: aplica o documento aplicável à versão — Upgrading Guide para versões `< 5.0`; Release Notes para versões `>= 5.0` — nas partes que impactam o módulo.
- **E2 — Concluir a revisão de guias**: etapa-âncora que encerra o sub-workflow após todas as revisões por versão.

---

## Estrutura de arquivos da skill

```
spring-upgrade-v2/
├── SKILL.md                              # Executor de topo (nível 1): dirige o loop da orquestração
├── README.md                             # Este documento
│
├── prompts/
│   └── workflow-executor.prompt.md       # Executor genérico, reutilizado nos níveis 2 e 3
│
├── workflows/                            # Definição declarativa das etapas (um por workflow de execução)
│   ├── orchestration-workflow.md         # Nível 1 — orquestração do projeto
│   ├── module-upgrade-workflow.md        # Nível 2 — atualização de um módulo
│   ├── bom-standardize-workflow.md       # Nível 3 — padronização via BOM
│   ├── update-dependencies-workflow.md   # Nível 3 — dependências internas e externas
│   ├── review-spring-boot-guides-workflow.md        # Nível 3 — guias do Spring Boot
│   └── review-spring-framework-guides-workflow.md   # Nível 3 — guias do Spring Framework
│
├── openrewrite/
│   └── recipes/                          # Receitas OpenRewrite customizadas
│       ├── README.md
│       ├── rewrite.spring-boot.from-3.3-to-3.4.yml
│       ├── rewrite.spring-boot.from-3.4-to-3.5.yml
│       └── rewrite.spring-boot.from-3.5-to-4.0.yml
│
├── scripts/                              # Controlador e scripts auxiliares
│   ├── orchestration-steps-controller.py # Controlador de etapas (estado + relatório + sequência)
│   ├── discover-module-hierarchy-graph.py
│   ├── build-module-execution-plan.py
│   ├── extract-effective-spring-bom-deps.py
│   ├── nexus-classify-deps.py
│   ├── nexus-get-dep-versions.py
│   ├── search-libs-spring-deps.py
│   ├── update-spring-compatibility.py
│   ├── update-spring-boot-references.py
│   └── update-spring-framework-references.py
│
└── references/                           # Base de conhecimento do Spring
    ├── spring-compatibility.md           # Compatibilidade Boot × Framework × Java
    ├── springboot/                       # Release Notes e Migration Guides do Boot
    └── springframework/                  # Release Notes e Upgrading Guides do Framework
```

### Detalhamento do executor e dos workflows

| Arquivo | Responsabilidade |
|---------|-----------------|
| `SKILL.md` | Ponto de entrada da skill. Atua como executor de topo: dirige o loop do controlador sobre o `orchestration-workflow.md`. |
| `prompts/workflow-executor.prompt.md` | Executor **genérico e autossuficiente**. Recebe qual workflow rodar, o diretório de saída, um nome distintivo e os parâmetros; dirige o loop do controlador e devolve o resultado. Reutilizado por todos os sub-workflows (níveis 2 e 3). |
| `workflows/orchestration-workflow.md` | Etapas de preparação, validação e coordenação do projeto inteiro. |
| `workflows/module-upgrade-workflow.md` | Etapas de atualização completa de um único módulo. |
| `workflows/bom-standardize-workflow.md` | Etapas de inclusão/padronização do BOM do Spring Boot. |
| `workflows/update-dependencies-workflow.md` | Etapas de identificação e atualização de dependências internas e externas. |
| `workflows/review-spring-boot-guides-workflow.md` | Etapas de revisão e aplicação dos guias oficiais do Spring Boot. |
| `workflows/review-spring-framework-guides-workflow.md` | Etapas de revisão e aplicação dos guias oficiais do Spring Framework. |

### Detalhamento dos scripts

| Arquivo | Responsabilidade |
|---------|-----------------|
| `orchestration-steps-controller.py` | **Controlador de etapas** da skill (`--start`, `--get-next-step`, `--add-steps`, `--done`, `--finish`). É a autoridade de sequência: entrega uma etapa por vez, gerencia o `execution-state-{name}.json` e o `report-{name}.md`, expande etapas-modelo e decide retomada vs. nova execução. É a **única** forma permitida de atualizar os arquivos de controle. |
| `discover-module-hierarchy-graph.py` | Analisa os POMs a partir do POM inicial e gera a hierarquia, as dependências locais e as versões relevantes. |
| `build-module-execution-plan.py` | Calcula a ordem topológica de atualização e detecta ciclos no grafo. |
| `update-spring-compatibility.py` | Atualiza a tabela de compatibilidade entre Spring Boot, Spring Framework e Java. |
| `update-spring-boot-references.py` | Baixa e atualiza os Release Notes e Migration Guides do Spring Boot. |
| `update-spring-framework-references.py` | Baixa e atualiza os Release Notes e Upgrading Guides do Spring Framework. |
| `search-libs-spring-deps.py` | Identifica dependências do POM relacionadas ao ecossistema Spring. |
| `nexus-classify-deps.py` | Classifica dependências como internas da Matera ou externas de terceiros. |
| `nexus-get-dep-versions.py` | Consulta versões disponíveis de uma dependência no Nexus. |
| `extract-effective-spring-bom-deps.py` | Extrai dependências gerenciadas pelo BOM do Spring Boot. |

### Detalhamento das referências

| Diretório / Arquivo | Conteúdo |
|---------------------|----------|
| `references/spring-compatibility.md` | Tabela de compatibilidade entre versões do Spring Boot, Spring Framework e Java. |
| `references/springboot/` | Release Notes e Migration Guides oficiais do Spring Boot. |
| `references/springframework/` | Release Notes e Upgrading Guides oficiais do Spring Framework. |
| `openrewrite/recipes/` | Receitas customizadas da Matera para transições específicas do Spring Boot. |

---

## Convenções de escrita da skill

Esta seção documenta os padrões adotados na escrita dos workflows e do `SKILL.md`. Conhecê-los é pré-requisito para editar ou criar etapas sem quebrar o mecanismo de execução.

### Delimitadores e placeholders

O delimitador de um token indica a **categoria** do parâmetro — global, de entrada/saída ou interno — e, com ela, onde o token é declarado e como é resolvido:

| Delimitador | Categoria | Onde se declara e como é resolvido | Exemplos |
|-------------|-----------|------------------------------------|----------|
| `[MAIÚSCULA_SNAKE]` | **Parâmetro global** | Declarado na seção **Parâmetros globais** do `SKILL.md` e do `workflow-executor`. São caminhos e arquivos fixos; o agente os resolve por essa seção. Nunca fluem pelo `input_params`. | `[SKILL_DIR]`, `[WORKFLOW_FILE]`, `[CONTROL_DIR]`, `[SKILL_OUTPUT_DIR]` |
| `[minúscula-kebab]` | **Parâmetro de entrada / saída** (dado) | Os parâmetros de entrada (seção **Parâmetros de entrada** da skill, prompt ou workflow) e os produzidos por etapas (**Parâmetros de saída**). Fluem entre etapas: persistidos no `input_params` (sem colchetes) e substituídos no texto da etapa pelo controlador. | `[spring-boot-target-version]`, `[project-dir]`, `[output-dir]`, `[resume]` |
| `{ }` | **Variável interna** | Valor que o agente calcula ou deduz na hora da execução, dentro de uma etapa. Não é declarado como parâmetro nem persistido no controle. | `{module-artifact-id}`, `{major-alvo}`, `{versão}`, `{nome}` |
| `< >` | **Literal de código** (XML/Maven) | Não é token da skill — fica como está no texto. | `<dependency>`, `<version>` |

Na prática, para declarar:

- um **parâmetro global** — adicione-o à seção *Parâmetros globais* do `SKILL.md` ou do `workflow-executor` e refira-o no texto como `[NOME_EM_MAIÚSCULA_SNAKE]`;
- um **parâmetro de entrada ou de saída** — declare-o em *Parâmetros de entrada* (da skill, prompt ou workflow) ou em *Parâmetros de saída* da etapa que o produz, e use-o como `[nome-em-minúscula-kebab]` nas etapas seguintes;
- uma **variável interna** — não precisa declarar: basta usar `{nome}` no ponto do texto onde o valor é calculado ou deduzido.

**Regra de armazenamento:** no `input_params` (dentro do arquivo de estado), as chaves ficam **sem colchetes** — o JSON já delimita a chave, e `[]` em JSON significa lista. Ex.: `{"spring-boot-target-version": "3.5"}`.

**Substituição dos dados antes da entrega:** o controlador (`orchestration-steps-controller.py`), ao entregar uma etapa via `--get-next-step`, substitui no texto dela os dados `[minúscula-kebab]` já registrados no `input_params`. Assim, o executor recebe a etapa com esses valores **já resolvidos**, sem precisar buscá-los. Os demais delimitadores permanecem para o agente resolver em seguida: os globais `[MAIÚSCULA]` pelos Parâmetros globais, e os `{ }` pelo cálculo/dedução no momento da execução.

### Estilo de escrita das etapas

As etapas dos workflows seguem uma estrutura e um tom padronizados:

- **Estrutura fixa por etapa:** cada etapa traz, nesta ordem, **Objetivo** (contexto, informativo, não executável), **Fontes de referência** (quando houver), **Passos a serem seguidos** (a única fonte de verdade), **Critério de conclusão** e **Parâmetros de saída**.
- **Objetivo ≠ execução:** o Objetivo só contextualiza; nunca contém instruções a executar. O que o agente deve de fato fazer vive exclusivamente nos **Passos a serem seguidos**.
- **Imperativo e direto:** os passos são numerados, na ordem de execução, com verbos de ação no imperativo (*Execute*, *Carregue*, *Valide*, *Defina*, *Delegue*) — primeiro **o que fazer**, depois os detalhes e exemplos.
- **Exemplos inline:** comandos concretos acompanham o passo, prefixados por `Exemplo:`, para não deixar margem de interpretação.
- **Decisão por fatos:** as instruções mandam decidir a partir de retornos concretos de scripts, tools e referências — nunca inferir ou presumir versões, compatibilidades ou uso de recursos.
- **Tratamento explícito de desvios:** cada passo diz o que registrar quando algo foge do esperado, usando os status padronizados `✅ SUCESSO`, `⚠️ WARNING`, `❌ ERRO` e `◻️ N/A` — a etapa nunca para sem registrar.
- **Escopo delimitado:** as etapas declaram o que carregar e o que **não** carregar, e restringem a atuação ao diretório do workflow de execução (ex.: o `project-dir` do módulo).
- **Critério de conclusão objetivo:** cada etapa termina com uma condição verificável que define quando ela pode ser dada por concluída.
