#!/usr/bin/env python3
"""
orchestration-steps-controller.py — Controlador de etapas da skill spring-upgrade-v2.

O arquivo de workflow (--workflow-file) é a única fonte da verdade das etapas e das sessões. O agente
não decide a ordem nem quando a execução acabou: quem responde isso é o
--get-next-step.

O Markdown do relatório é escrito pelo agente (templates em `## Template
Relatório` no SKILL.md) e chega inteiro em --content. O script não valida nem
reescreve esse conteúdo: apenas o apensa ao arquivo de relatório da execução na
ordem em que os comandos são chamados (o --start inicia o arquivo; --done e
--finish acrescentam blocos ao final).

O arquivo de estado da execução é um arquivo de controle — guarda datas, os
parâmetros de entrada e a lista de etapas (id, título, sessão, status
PENDING/DONE/ERROR e completed_at). Não armazena o conteúdo do relatório. Ao
apensar uma etapa, o --done insere o cabeçalho `## Sessão: {nome}` apenas quando
essa sessão ainda não existe no relatório.

Todo comando responde no formato descrito na seção `envelope`, mais abaixo, e
encerra com exit 0 em caso de sucesso ou exit 1 em caso de falha.


COMANDOS
========

--start --resume <true|false>
    Decide, a partir do par (--resume, existência do arquivo de estado), entre
    iniciar uma NOVA execução ou RETOMAR a anterior. Nunca entrega etapa. O agente
    chama sempre da mesma forma (mesmo conjunto de argumentos); o ramo é escolhido
    aqui. Em qualquer ramo, o valor de --resume recebido é gravado como string em
    input_params["resume"], para que os sub-processos possam herdá-lo.

    NOVA execução — quando --resume false, OU quando --resume true mas NÃO há
        arquivo de estado (retomada pedida sem nada para continuar; trata-se como
        início limpo, de forma leniente). Se --clean-dir é informado, limpa
        (rm -rf) o diretório passado; se omitido, não limpa. Em ambos os casos,
        recria o estado (todas as etapas em PENDING) e inicia o relatório com o
        cabeçalho. Exige --workflow-file e --input-params.
    RETOMADA — somente quando --resume true E há um arquivo de estado válido. Não
        limpa nem sobrescreve nada: carrega o estado, grava
        input_params["resume"]="true" e devolve, no RESULTADO, os input_params
        ORIGINAIS carregados e um resumo de progresso, para continuar de onde parou
        via --get-next-step. Quaisquer parâmetros informados nesta chamada de
        retomada (--input-params) são IGNORADOS — a execução segue com os valores
        originais. Se a execução anterior parou por erro, as etapas em ERROR voltam
        a PENDING para serem reprocessadas e um marcador `## 🔄 Retomada` é apensado
        ao relatório, separando-o da tentativa anterior (e de suas Considerações
        Finais). O comportamento de interromper ao encontrar um ERROR durante a
        execução viva não muda: só a retomada, por ser o momento que sabe que o
        erro é da execução passada, reabre.

    Em ambos os casos o RESULTADO menciona o propósito dos diretórios control/ e
    work/ e orienta a NÃO ler esses arquivos proativamente. Numa retomada de fato
    (há estado), --input-params e --content são ignorados; o
    --execution-report-file continua necessário, pois a retomada pode apensar o
    marcador ao relatório, e o --workflow-file é lido para extrair o bloco opcional
    `## Objetivo do Workflow` (e, caso o --resume true recaia no ramo de NOVA
    execução por não haver estado, para montar as etapas).

    Quando o workflow declara o bloco OPCIONAL `## Objetivo do Workflow`, seu
    conteúdo é devolvido no RESULTADO como a seção OBJETIVO DO WORKFLOW (com os
    dados `[minúscula-kebab]` resolvidos pelos input_params), para dar ao agente o
    contexto do workflow como um todo antes do loop. Na ausência do bloco, o
    --start responde exatamente como antes — é um recurso aditivo, nunca uma
    quebra.

    --resume <true|false>           Obrigatório. true tenta retomar (recai em nova
                                    execução se não houver estado); false inicia
                                    sempre uma nova execução.
    --clean-dir <path>              (nova execução) se informado, limpa (rm -rf) o
                                    diretório passado; se omitido, não limpa.
                                    Aplica-se também quando --resume true recai em
                                    nova execução; ignorado numa retomada de fato.
    --workflow-file <path>          Caminho do arquivo de workflow, de onde saem a
                                    lista de etapas (nova execução) e o bloco
                                    opcional `## Objetivo do Workflow`.
    --execution-state-file <path>   Caminho do arquivo de estado da execução
                                    (criado na nova execução; lido na retomada).
    --execution-report-file <path>  Caminho do arquivo de relatório da execução.
                                    Na nova execução é criado (cabeçalho); na
                                    retomada é apensado o marcador quando há
                                    etapa reaberta para reprocessamento.
    --input-params <json>           (nova execução) Objeto JSON com os parâmetros
                                    de entrada, com as chaves PELADAS (ex.:
                                    '{"spring-boot-target-version": "3.5"}'). Gravado
                                    em "input_params"; se a chave vier com delimitador
                                    (`[...]` ou `<...>`), ele é removido.
    --content <markdown>            (nova execução) Cabeçalho do relatório,
                                    conforme o template de `**Cabeçalho**`.

--get-next-step
    Entrega a próxima etapa em PENDING, buscando o corpo (INSTRUÇÕES) no workflow.
    É idempotente e somente-leitura: enquanto a etapa não for registrada com
    --done, reemite a mesma PENDING — é assim que uma execução interrompida é
    retomada. Quando não há mais PENDING, devolve SEM ETAPAS PENDENTES. Se alguma
    etapa foi registrada com ERROR, devolve no lugar EXECUÇÃO INTERROMPIDA e não
    entrega mais nenhuma etapa. Não escreve no estado nem no relatório.

    --workflow-file <path>          Caminho do arquivo de workflow, de onde sai o
                                    corpo (INSTRUÇÕES) da etapa entregue.
    --execution-state-file <path>   Caminho do arquivo de estado da execução
                                    criado pelo --start.

--add-steps <json>
    Injeta etapas-instância no estado, imediatamente antes do step --before,
    preservando a ordem recebida. Usado para expandir, em tempo de execução, uma
    etapa-modelo (`**Tipo:** template` no workflow) em N instâncias concretas —
    p.ex. um step de atualização por módulo. Cada item requer `id`, `title` e
    `template` (id do step-modelo); a sessão é herdada do template e o status
    entra como PENDING. Idempotente por `id`: ids já presentes são mantidos como
    estão, então reinjetar numa retomada não duplica nem reabre o que já rodou.
    Só mexe no estado — não toca no relatório.

    <json>                          Array JSON de etapas, ex.:
                                    '[{"id":"E1.1","title":"Atualizar Spring no
                                    módulo core","template":"E1"}]'.
    --before <id>                   Step âncora: as etapas entram logo antes dele.
    --workflow-file <path>          Caminho do arquivo de workflow, de onde saem os
                                    templates e a sessão herdada.
    --execution-state-file <path>   Caminho do arquivo de estado da execução
                                    criado pelo --start.

--done <id>
    Registra a etapa <id>, grava seu completed_at e apensa o conteúdo enviado ao
    relatório. O status fica ERROR quando o bloco traz `#### Status: ❌ ERRO`,
    senão DONE. Não entrega a próxima. Não precisa do workflow: trabalha só com
    o estado já gravado.

    <id>                            STEP_ID da etapa, como veio no
                                    --get-next-step.
    --execution-state-file <path>   Caminho do arquivo de estado da execução
                                    criado pelo --start.
    --execution-report-file <path>  Caminho do arquivo de relatório da execução
                                    criado pelo --start.
    --content <markdown>            Bloco da etapa, conforme o template de
                                    `**Etapas**`.
    --input-params <json>           (opcional) Objeto JSON com parâmetros
                                    criados ou alterados durante a etapa, chaves
                                    peladas. É mesclado em "input_params" (chaves
                                    novas entram, existentes são sobrescritas); um
                                    delimitador na chave (`[...]`/`<...>`) é removido.

--finish
    Apensa as Considerações Finais ao relatório e devolve o Status Final. NÃO
    altera o arquivo de estado. Não precisa do workflow: trabalha só com o
    estado já gravado.

    --execution-state-file <path>   Caminho do arquivo de estado da execução
                                    criado pelo --start.
    --execution-report-file <path>  Caminho do arquivo de relatório da execução
                                    criado pelo --start.
    --content <markdown>            Considerações Finais, conforme o template de
                                    `**Considerações finais**`.
"""

import argparse
import json
import os
import re
import shutil
import stat
import sys
import tempfile
from datetime import datetime

STEP_RE = re.compile(r'^##\s+\[([A-Za-z0-9._\-]+)\]\s+(.+?)\s*$')
SESSION_RE = re.compile(r'^#\s+Sessão:\s*(.+?)\s*$')
OVERVIEW_RE = re.compile(r'^##\s+Objetivo\s+do\s+Workflow\s*$', re.IGNORECASE)
STATUS_RE = re.compile(r'^\s*#{1,6}\s*Status:\s*(.+?)\s*$', re.MULTILINE)
TYPE_RE = re.compile(r'^\s*\*\*Tipo:\*\*\s*(.+?)\s*$', re.MULTILINE)
PLACEHOLDER_RE = re.compile(r'\[([a-z][a-z0-9-]*)\]')

TS_FMT = "%Y-%m-%d %H:%M:%S"
SEM_SESSAO = "Sem sessão"

STATUS_PENDING = "PENDING"
STATUS_DONE = "DONE"
STATUS_ERROR = "ERROR"


def now():
    return datetime.now().strftime(TS_FMT)


def die(message):
    """Responde FALHA no formato padrão e encerra com exit 1."""
    envelope(FALHA, descricao=message)
    sys.exit(1)


def normalize_newlines(text):
    """Converte sequências `\\r\\n` e `\\n` literais (barra + n) em quebras reais.

    Rede de segurança para quando o --content chega com as quebras de linha
    escapadas em vez de quebras reais.
    """
    return (text or "").replace("\\r\\n", "\n").replace("\\n", "\n")


def atomic_write_text(path, content):
    """Grava o arquivo de forma atômica: escreve num temporário no mesmo
    diretório, força a persistência (fsync) e o troca com os.replace. Assim o
    arquivo nunca fica pela metade/corrompido se o processo morrer no meio.

    Preserva o modo (permissões) do arquivo original quando ele já existe.
    """
    abspath = os.path.abspath(path)
    directory = os.path.dirname(abspath)
    os.makedirs(directory, exist_ok=True)
    mode = stat.S_IMODE(os.stat(abspath).st_mode) if os.path.exists(abspath) else 0o644

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=directory,
                prefix=f".{os.path.basename(abspath)}.", suffix=".tmp",
                delete=False) as tmp:
            tmp_path = tmp.name
            tmp.write(content)
            tmp.flush()
            os.fsync(tmp.fileno())

        os.chmod(tmp_path, mode)
        os.replace(tmp_path, abspath)

        # Persiste a troca da entrada de diretório onde o SO suporta fsync em
        # diretório, sem impedir a operação onde não suporta.
        try:
            dir_fd = os.open(directory, os.O_RDONLY)
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
        except OSError:
            pass
    except OSError as exc:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
        die(f"não foi possível gravar o arquivo '{path}': {exc}")


# ------------------------------- workflow -----------------------------------

def parse_workflow(path):
    """Extrai sessões e etapas do arquivo de workflow.

    Um cabeçalho `# Sessão: {nome}` abre uma sessão; todas as etapas seguintes
    pertencem a ela até a próxima sessão. Uma etapa começa com
    `## [<id>] <título>` e seu corpo vai até o próximo cabeçalho de etapa ou
    sessão. Retorna [{id, title, session, body, is_template}] na ordem do
    arquivo. Uma etapa cujo corpo traz a linha `**Tipo:** template` é marcada
    com is_template=True: ela não vira etapa executável (não entra no estado),
    servindo apenas como corpo-modelo para as instâncias injetadas via
    --add-steps que a referenciam pelo campo "template".
    """
    if not os.path.isfile(path):
        die(f"workflow não encontrado: {path}")

    with open(path, "r", encoding="utf-8") as fh:
        lines = fh.read().splitlines()

    steps = []
    current = None
    session = SEM_SESSAO

    for line in lines:
        session_match = SESSION_RE.match(line)
        if session_match:
            if current is not None:
                steps.append(current)
                current = None
            session = session_match.group(1).strip()
            continue

        step_match = STEP_RE.match(line)
        if step_match:
            if current is not None:
                steps.append(current)
            current = {"id": step_match.group(1).strip(),
                       "title": step_match.group(2).strip(),
                       "session": session,
                       "body": []}
            continue

        if current is not None:
            current["body"].append(line)

    if current is not None:
        steps.append(current)

    for step in steps:
        body = "\n".join(step["body"]).strip("\n")
        tipo = TYPE_RE.search(body)
        step["is_template"] = bool(tipo and tipo.group(1).strip().lower() == "template")
        # A linha `**Tipo:** ...` é metadado de controle, não instrução: remove-a
        # do corpo para não vazar nas INSTRUÇÕES entregues ao agente.
        step["body"] = TYPE_RE.sub("", body).strip("\n")

    return steps


def parse_overview(path):
    """Extrai o bloco OPCIONAL `## Objetivo do Workflow`, se existir.

    O bloco vai do cabeçalho `## Objetivo do Workflow` até o próximo cabeçalho de
    sessão (`# Sessão:`) ou de etapa (`## [id]`), ou o fim do arquivo. É um texto
    informativo (contexto/enquadramento do workflow como um todo), nunca uma etapa
    executável, e serve para o --start devolvê-lo ao agente antes do loop.

    É totalmente opcional: se o arquivo não existir ou não declarar o bloco,
    retorna "" e o processamento segue normalmente, sem qualquer quebra. Linhas em
    branco e divisórias `---` residuais nas pontas do bloco são descartadas.
    """
    if not path or not os.path.isfile(path):
        return ""

    with open(path, "r", encoding="utf-8") as fh:
        lines = fh.read().splitlines()

    collecting = False
    body = []
    for line in lines:
        if OVERVIEW_RE.match(line):
            collecting = True
            continue
        if collecting and (SESSION_RE.match(line) or STEP_RE.match(line)):
            break
        if collecting:
            body.append(line)

    # Descarta linhas em branco e divisórias (`---`) residuais nas pontas.
    def _lixo(linha):
        s = linha.strip()
        return not s or set(s) == {"-"}

    while body and _lixo(body[0]):
        body.pop(0)
    while body and _lixo(body[-1]):
        body.pop()

    return "\n".join(body)


# -------------------------------- estado ------------------------------------

def load_state(state_path, verbo):
    if not os.path.isfile(state_path):
        die(f"arquivo de estado não encontrado: {state_path}. "
            f"Inicie a execução com --start antes de usar {verbo}.")
    try:
        with open(state_path, "r", encoding="utf-8") as fh:
            state = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        die(f"não foi possível ler o arquivo de estado {state_path}: {exc}")
    if not isinstance(state, dict):
        die("o conteúdo do arquivo de estado deve ser um objeto JSON.")
    if not isinstance(state.get("steps"), list):
        die("o arquivo de estado não contém um array 'steps' válido.")
    return state


def find_step(state, step_id):
    """Localiza a etapa pelo id, recusando ausência e duplicidade."""
    matches = [s for s in state["steps"]
               if isinstance(s, dict) and s.get("id") == step_id]
    if not matches:
        die(f"step '{step_id}' não existe no estado: não há onde registrar o "
            "conteúdo enviado.")
    if len(matches) > 1:
        die(f"step '{step_id}' aparece mais de uma vez no estado.")
    return matches[0]


def save_state(path, state):
    """Grava o arquivo de estado inteiro, atualizando o updated_at. O relatório é
    escrito à parte, pelos comandos que de fato acrescentam conteúdo a ele."""
    state["updated_at"] = now()
    atomic_write_text(path, json.dumps(state, ensure_ascii=False, indent=2) + "\n")


def strip_placeholder_brackets(key):
    """Remove um delimitador inicial (`[` ou `<`) e/ou final (`]` ou `>`), se existirem.

    Os dados são referenciados na skill com a notação `[nome]` (e, em material
    legado, `<nome>`); a chave gravada em input_params deve ficar **pelada**, sem
    delimitador, para não poluir o estado/relatório — ainda mais sendo o estado um
    JSON, onde `[]` já denota lista. Normalizar aqui faz --start e --done
    convergirem na mesma chave, venha ela com `[]`, com `<>` ou pelada.
    """
    if not isinstance(key, str):
        return key
    if key and key[0] in "[<":
        key = key[1:]
    if key and key[-1] in "]>":
        key = key[:-1]
    return key


def parse_input_params(raw):
    """Valida o --input-params como objeto JSON e o devolve como dict,
    normalizando as chaves (remove o delimitador `[...]`/`<...>`, deixando-as peladas)."""
    try:
        value = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        die(f"--input-params não é um JSON válido: {exc}")
    if not isinstance(value, dict):
        die("--input-params deve ser um objeto JSON "
            "(ex.: '{\"spring-boot-target-version\": \"3.5\"}').")
    return {strip_placeholder_brackets(k): v for k, v in value.items()}


def new_state(workflow_steps, args):
    ts = now()
    return {
        "started_at": ts,
        "updated_at": ts,
        "input_params": parse_input_params(args.input_params),
        "steps": [
            {"id": s["id"], "title": s["title"], "session": s["session"],
             "status": STATUS_PENDING, "completed_at": None}
            for s in workflow_steps if not s.get("is_template")
        ],
    }


def step_pendente(state):
    """Primeira etapa ainda em PENDING, se houver."""
    for s in state["steps"]:
        if isinstance(s, dict) and s.get("status") == STATUS_PENDING:
            return s
    return None


def step_com_erro(state):
    """Primeira etapa registrada com ERROR, se houver."""
    for s in state["steps"]:
        if isinstance(s, dict) and s.get("status") == STATUS_ERROR:
            return s
    return None


def reset_error_steps(state):
    """Reabre, para reprocessamento, as etapas que ficaram em ERROR.

    Exclusivo da retomada (--start --resume true): numa retomada, uma etapa em
    ERROR é da execução anterior; volta a PENDING (e zera o completed_at) para
    ser reexecutada. Fora daqui o ERROR continua barrando o fluxo normalmente —
    o --get-next-step segue interrompendo a execução viva ao encontrá-lo.
    Retorna a lista de ids reabertos (vazia quando não havia erro)."""
    reabertas = []
    for s in state["steps"]:
        if isinstance(s, dict) and s.get("status") == STATUS_ERROR:
            s["status"] = STATUS_PENDING
            s["completed_at"] = None
            reabertas.append(s["id"])
    return reabertas


def content_indica_erro(content):
    """True se o bloco Markdown traz uma linha `#### Status:` de ERRO.

    Best-effort sobre o template de `**Etapas**`: a linha `#### Status: ❌ ERRO`
    marca a etapa como ERROR; qualquer outro status (SUCESSO/WARNING) é DONE.
    """
    for raw in STATUS_RE.findall(content or ""):
        text = raw.strip().upper()
        if "ERRO" in text or "ERROR" in text or "❌" in text:
            return True
    return False


# --------------------------- status e relatório ------------------------------

def final_status(state):
    """Status do run no encerramento, a partir da situação das etapas.

    ❌ ERRO    — alguma etapa registrou ERROR, ou o run foi selado sem cobrir
                 todas as etapas (alguma continua PENDING).
    ✅ SUCESSO — todas as etapas estão DONE.
    """
    steps = state["steps"]
    if any(s["status"] == STATUS_ERROR for s in steps):
        return "❌ ERRO"
    if any(s["status"] != STATUS_DONE for s in steps):
        return "❌ ERRO (execução não concluída)"
    return "✅ SUCESSO"


def init_report(path, content):
    """Inicia o relatório com o cabeçalho enviado no --start, sobrescrevendo
    o conteúdo anterior do arquivo."""
    atomic_write_text(path, normalize_newlines(content).strip("\n") + "\n\n---\n")


def _read_report(path):
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read()
    return ""


def append_report(path, content, header=None):
    """Apensa um bloco ao final do relatório, separado por uma linha em branco e
    fechado por uma divisória `---`. Normaliza `\\n` escapados no --content e
    grava o arquivo inteiro de forma atômica."""
    bloco = normalize_newlines(content).strip("\n")
    if header:
        bloco = f"{header}\n\n{bloco}" if bloco else header
    if not bloco:
        return

    report = _read_report(path)
    if report and not report.endswith("\n"):
        report += "\n"
    if report and not report.endswith("\n\n"):
        report += "\n"
    report += bloco
    if not report.endswith("\n"):
        report += "\n"
    report += "\n---\n"
    atomic_write_text(path, report)


def session_header(session):
    return f"## Sessão: {session}"


def report_tem_sessao(path, session):
    """True se o relatório já contém o cabeçalho `## Sessão: <session>`."""
    if not os.path.isfile(path):
        return False
    alvo = session_header(session)
    with open(path, "r", encoding="utf-8") as fh:
        return any(line.strip() == alvo for line in fh)


def append_step_report(path, content, session):
    """Apensa o bloco da etapa ao relatório, inserindo o cabeçalho da sessão
    `## Sessão: <session>` apenas quando ele ainda não existe no arquivo."""
    novo = None if report_tem_sessao(path, session) else session_header(session)
    append_report(path, content, header=novo)


# ------------------------------- envelope -----------------------------------
#
# Todo comando responde no mesmo formato, em três seções:
#
#   STATUS           SUCESSO ou FALHA; na falha, com a descrição do motivo.
#   RESULTADO        o que o comando devolve (ausente quando não há nada).
#   PRÓXIMAS AÇÕES   o que fazer em seguida, de forma resumida: o comando a
#                    chamar e o que enviar nele, sem o comando montado.

SUCESSO = "SUCESSO"
FALHA = "FALHA"


def envelope(status, descricao=None, resultado=None, acoes=None):
    """Imprime a resposta do comando no formato padrão.

    Contrato: STATUS traz apenas SUCESSO/FALHA; qualquer texto descritivo
    (inclusive o motivo de uma falha) vai para RESULTADO; PRÓXIMAS AÇÕES está
    sempre presente — quando não há ação a executar, informa isso explicitamente.
    A resposta é sempre delimitada por `=== STATUS ===` e `=== FIM ===`.
    """
    partes = ["=== STATUS ===", status]

    corpo = [t for t in (descricao, resultado.rstrip("\n") if resultado else None) if t]
    if corpo:
        partes.extend(["", "=== RESULTADO ===", "\n\n".join(corpo)])

    partes.extend(["", "=== PRÓXIMAS AÇÕES ==="])
    partes.extend(f"- {a}" for a in (acoes or ["Nenhuma ação adicional a executar."]))

    partes.append("=== FIM ===")
    print("\n".join(partes))


def render_placeholders(text, params):
    """Substitui, no corpo entregue pelo --get-next-step, os **dados**
    `[minúscula-kebab]` pelos valores de `params` (input_params do estado).

    O `PLACEHOLDER_RE` casa apenas tokens em caixa baixa entre colchetes
    (ex.: `[spring-boot-target-version]`, `[project-dir]`) — que é a notação dos
    dados que fluem entre etapas. Por construção, tudo o mais passa incólume:
    - os globais `[MAIÚSCULA]` (ex.: `[SKILL_DIR]`, `[OUTPUT_DIR]`) não casam a
      regex e seguem para o agente resolver pelas `## Parâmetros globais`;
    - os `{...}` (preenchidos/derivados pelo agente) e o XML `<...>` nem são
      tocados.
    Um dado sem correspondência em `params` é mantido literal.
    """
    if not text:
        return text

    def _repl(m):
        chave = m.group(1)
        return str(params[chave]) if chave in params else m.group(0)

    return PLACEHOLDER_RE.sub(_repl, text)


def emit_step(workflow_steps, step, input_params):
    """Entrega a etapa. Para uma instância (step com campo "template"), o corpo
    vem do step-modelo referenciado e o título vem do próprio step do estado
    (que carrega, p.ex., o nome do módulo); para uma etapa normal, ambos vêm do
    workflow. O corpo é renderizado substituindo os dados `[minúscula-kebab]`
    pelos valores do input_params.
    """
    by_id = {w["id"]: w for w in workflow_steps}
    template_id = step.get("template")
    if template_id:
        w = by_id.get(template_id)
        session = step.get("session") or (w["session"] if w else SEM_SESSAO)
        title = step.get("title") or step["id"]
        body = w["body"] if w else ""
    else:
        w = by_id.get(step["id"])
        session = w["session"] if w else step.get("session", SEM_SESSAO)
        title = w["title"] if w else step["title"]
        body = w["body"] if w else ""

    body = render_placeholders(body, input_params or {})
    campos = [
        f"SESSÃO: {session}",
        f"STEP_ID: {step['id']}",
        f"TÍTULO: {title}",
        "INSTRUÇÕES:",
        body if body else "(sem corpo definido no workflow)",
    ]
    envelope(SUCESSO, resultado="\n".join(campos), acoes=[
        "Execute integralmente a etapa acima.",
        f"Registre-a chamando o comando --done {step['id']}, enviando em "
        "--content o bloco Markdown da etapa conforme o template de "
        "'**Etapas**'.",
    ])


def emit_interrompida(step):
    envelope(SUCESSO,
             resultado=f"EXECUÇÃO INTERROMPIDA: a etapa {step['id']} "
                       f"({step['title']}) registrou ERROR. Não é possível "
                       "prosseguir; nenhuma etapa adicional será entregue. O "
                       "detalhamento do erro está no relatório, no bloco desta "
                       "etapa.",
             acoes=["Encerre a execução chamando o comando --finish, enviando "
                    "em --content as Considerações Finais."])


def emit_sem_pendencias():
    envelope(SUCESSO,
             resultado="SEM ETAPAS PENDENTES: todas as etapas do workflow já "
                       "foram registradas.",
             acoes=["Encerre a execução chamando o comando --finish, enviando "
                    "em --content as Considerações Finais."])


def emit_done(step):
    envelope(SUCESSO,
             descricao=f"Etapa {step['id']} registrada no relatório.",
             acoes=["Obtenha a próxima etapa a executar chamando o comando "
                    "--get-next-step."])


def emit_finish(state, report_path):
    envelope(SUCESSO,
             resultado="Execução encerrada e relatório fechado.\n"
                       f"Status Final: {final_status(state)}\n"
                       f"Relatório: {os.path.abspath(report_path)}",
             acoes=["A execução foi encerrada; não há próxima ação."])


# -------------------------------- comandos ------------------------------------

def derive_scope_dirs(state_file):
    """Deriva CONTROL_DIR e WORK_DIR a partir do caminho do arquivo de estado,
    seguindo a estrutura <OUTPUT_DIR>/control/<state.json> e <OUTPUT_DIR>/work."""
    control_dir = os.path.dirname(os.path.abspath(state_file))
    output_dir = os.path.dirname(control_dir)
    work_dir = os.path.join(output_dir, "work")
    return control_dir, work_dir


def clean_dir(target_dir):
    """Apaga o diretório informado em --clean-dir, após validá-lo: precisa conter um
    segmento `.tmp` (nunca o próprio `.tmp`) e não pode ser a raiz do filesystem —
    para que a remoção jamais recaia sobre um caminho inesperado."""
    target = os.path.abspath(target_dir)
    parts = target.split(os.sep)
    tmp_is_last = parts and parts[-1] == ".tmp"
    if (target in ("", os.sep) or ".tmp" not in parts or tmp_is_last):
        die("caminho de limpeza em formato inesperado, abortando por segurança. "
            "Esperado um diretório sob um .tmp/ (nunca o próprio .tmp nem a raiz); "
            f"obtido '{target}' em --clean-dir.")
    if os.path.exists(target):
        if not os.path.isdir(target):
            die(f"o alvo de limpeza existe mas não é um diretório: {target}")
        shutil.rmtree(target)
    return target


def _bloco_diretorios(control_dir, work_dir, *, previos):
    """Bloco (comum às duas respostas do --start) descrevendo o propósito dos
    diretórios control/ e work/ e o disclaimer de não leitura proativa."""
    if previos:
        detalhe = "da execução anterior"
        aviso = ("NÃO leia esses arquivos proativamente; consulte um deles "
                 "apenas se o passo em execução exigir, e nunca carregue os logs "
                 "de trabalho no contexto sem motivo concreto.")
    else:
        detalhe = "desta execução"
        aviso = "NÃO leia esses arquivos proativamente."
    return (
        f"- CONTROL_DIR ({control_dir}): arquivos internos de controle da skill "
        "(estado, relatório e demais artefatos de controle da execução).\n"
        f"- WORK_DIR ({work_dir}): saídas de comandos e logs de trabalho "
        f"{detalhe}.\n"
        f"{aviso}"
    )


def resultado_nova_execucao(control_dir, work_dir, cleaned):
    if cleaned:
        abertura = ("NOVA EXECUÇÃO iniciada. O diretório de saída da execução "
                    "anterior foi limpo por completo e os diretórios abaixo foram "
                    "recriados com os arquivos iniciais:\n")
    else:
        abertura = ("NOVA EXECUÇÃO iniciada (sem limpeza do diretório "
                    "de saída). Os arquivos de controle desta execução foram "
                    "(re)criados nos diretórios abaixo, compartilhados com o "
                    "processo dono do diretório:\n")
    return abertura + _bloco_diretorios(control_dir, work_dir, previos=False)


def resultado_retomada(state, control_dir, work_dir, reprocessadas=None):
    steps = state.get("steps") or []
    total = len(steps)
    done = sum(1 for s in steps if isinstance(s, dict) and s.get("status") == STATUS_DONE)
    pend = sum(1 for s in steps if isinstance(s, dict) and s.get("status") == STATUS_PENDING)
    err = sum(1 for s in steps if isinstance(s, dict) and s.get("status") == STATUS_ERROR)

    params = state.get("input_params") or {}
    if params:
        linhas_params = "\n".join(f"  - {k}: {v}" for k, v in params.items())
    else:
        linhas_params = "  (nenhum registrado)"

    proxima = step_pendente(state)
    if reprocessadas:
        reinicio = (f" Reiniciando em {proxima['id']} — {proxima.get('title', '')}."
                    if proxima is not None else "")
        linha_prox = ("Etapa(s) reaberta(s) para reprocessamento (haviam falhado "
                      f"na execução anterior): {', '.join(reprocessadas)}.{reinicio}")
    elif proxima is not None:
        linha_prox = (f"Próxima etapa pendente: {proxima['id']} "
                      f"— {proxima.get('title', '')}.")
    else:
        linha_prox = "Não há etapas pendentes; prossiga para o encerramento."

    return (
        "CONTINUAÇÃO de execução anterior; nada foi limpo ou sobrescrito.\n\n"
        "Esta é uma RETOMADA: a execução continua com os parâmetros ORIGINAIS "
        "abaixo, carregados do estado. Quaisquer parâmetros informados nesta "
        "chamada de retomada foram IGNORADOS.\n"
        "Parâmetros de entrada carregados do estado:\n"
        f"{linhas_params}\n\n"
        f"Progresso: {done} concluída(s) / {pend} pendente(s) / {err} com erro "
        f"(de {total}).\n"
        f"{linha_prox}\n\n"
        "Arquivos já criados nos diretórios desta execução:\n"
        + _bloco_diretorios(control_dir, work_dir, previos=True)
    )


def marcador_retomada(state):
    """Bloco apensado ao relatório quando uma retomada reabre etapas em erro.

    O relatório é append-only e, no caminho de erro, termina com as Considerações
    Finais da tentativa anterior. Sem um separador, os blocos da nova tentativa
    ficariam órfãos após essas Considerações. Este marcador reemoldura o arquivo:
    declara que o conteúdo acima é da tentativa anterior e abre a nova, listando
    as etapas já concluídas (puladas) e o ponto de reinício."""
    done = [s for s in state["steps"]
            if isinstance(s, dict) and s.get("status") == STATUS_DONE]
    mantidas = ", ".join(s["id"] for s in done) or "nenhuma"
    prox = step_pendente(state)
    reinicio = f"{prox['id']} — {prox.get('title', '')}" if prox is not None else "—"
    return (
        f"## 🔄 Retomada — {now()}\n\n"
        "A execução anterior foi interrompida por erro e está sendo reprocessada. "
        "Todo o conteúdo acima — inclusive eventuais Considerações Finais — "
        "refere-se à tentativa anterior.\n\n"
        f"- Etapas concluídas e mantidas (puladas, não reprocessadas): {mantidas}\n"
        f"- Reprocessando a partir de: {reinicio}"
    )


def bloco_objetivo(overview, params):
    """Seção `OBJETIVO DO WORKFLOW` do RESULTADO do --start, com os dados
    `[minúscula-kebab]` resolvidos pelos input_params. Vazia quando o workflow não
    declara o bloco `## Objetivo do Workflow` (recurso opcional) — nesse caso o
    --start responde exatamente como antes."""
    if not overview:
        return ""
    texto = render_placeholders(overview, params or {}).strip("\n")
    if not texto:
        return ""
    return "OBJETIVO DO WORKFLOW\n" + texto


def juntar_resultado(*partes):
    """Une as seções não vazias do RESULTADO, separadas por uma linha em branco."""
    return "\n\n".join(p for p in partes if p)


def acoes_start(objetivo):
    """Ações do --start. Quando há objetivo, antepõe a orientação de assumi-lo como
    contexto — deixando explícito que isso NÃO autoriza desviar da sequência de
    etapas, que continua sendo ditada pelo --get-next-step."""
    acoes = []
    if objetivo:
        acoes.append(
            "Assuma o OBJETIVO DO WORKFLOW acima como contexto orientador para "
            "interpretar situações e imprevistos durante a execução. Ele NÃO "
            "autoriza antecipar, pular, reordenar ou combinar etapas.")
    acoes.append("Obtenha a próxima etapa a executar chamando o comando "
                 "--get-next-step.")
    return acoes


def cmd_start(args, workflow_steps, overview=""):
    """Inicia uma nova execução ou retoma a anterior, decidindo pelo par
    (--resume, existência do arquivo de estado):

    - --resume true E há estado válido → RETOMADA: não limpa nem trunca; grava
      input_params["resume"]="true", reabre etapas em ERROR e devolve o resumo
      de progresso. Parâmetros adicionais informados nesta chamada são ignorados.
    - caso contrário (--resume false, ou --resume true SEM estado) → NOVA
      execução: limpa se --clean-dir, recria o estado (todas as etapas em
      PENDING) e inicia o relatório.

    Em qualquer ramo, input_params["resume"] guarda o valor de --resume recebido,
    como string, para que os sub-processos possam herdá-lo. Quando o workflow
    declara o bloco opcional `## Objetivo do Workflow`, ele é devolvido no
    RESULTADO.
    """
    control_dir, work_dir = derive_scope_dirs(args.execution_state_file)
    state_exists = os.path.isfile(args.execution_state_file)

    # RETOMADA: só quando pedida (--resume true) E há estado anterior para
    # continuar. Sem estado, a retomada é leniente e recai no ramo de nova
    # execução abaixo.
    if args.resume == "true" and state_exists:
        state = load_state(args.execution_state_file, "--start --resume true")
        params = state.get("input_params")
        if not isinstance(params, dict):
            params = {}
            state["input_params"] = params
        params["resume"] = "true"
        reprocessadas = reset_error_steps(state)
        save_state(args.execution_state_file, state)
        if reprocessadas:
            append_report(args.execution_report_file, marcador_retomada(state))
        objetivo = bloco_objetivo(overview, state.get("input_params"))
        envelope(SUCESSO,
                 descricao="Retomada de execução anterior.",
                 resultado=juntar_resultado(
                     objetivo,
                     resultado_retomada(state, control_dir, work_dir,
                                        reprocessadas)),
                 acoes=acoes_start(objetivo))
        return

    # NOVA execução: --resume false, ou --resume true sem estado (leniente). Se
    # --clean-dir foi informado, limpa o diretório passado; senão, não limpa.
    if workflow_steps is None:
        die("--workflow-file é necessário para iniciar uma nova execução: é dele "
            "que saem as etapas do estado.")
    if not args.input_params:
        die("--input-params é necessário para iniciar uma nova execução: é o "
            "objeto JSON gravado em \"input_params\" do arquivo de estado.")

    cleaned = bool(args.clean_dir)
    if cleaned:
        clean_dir(args.clean_dir)
    os.makedirs(work_dir, exist_ok=True)
    state = new_state(workflow_steps, args)
    state["input_params"]["resume"] = args.resume
    save_state(args.execution_state_file, state)
    init_report(args.execution_report_file, args.content)
    objetivo = bloco_objetivo(overview, state.get("input_params"))
    envelope(SUCESSO,
             descricao="Controle de execução das etapas iniciado e cabeçalho "
                       "do relatório registrado.",
             resultado=juntar_resultado(
                 objetivo,
                 resultado_nova_execucao(control_dir, work_dir, cleaned)),
             acoes=acoes_start(objetivo))


def cmd_get_next_step(args, workflow_steps):
    """Entrega a primeira etapa em PENDING. Somente-leitura: não grava o estado,
    então reemite a mesma etapa até ela ser registrada com --done. Se alguma
    etapa registrou ERROR, barra o fluxo com EXECUÇÃO INTERROMPIDA."""
    state = load_state(args.execution_state_file, "--get-next-step")

    com_erro = step_com_erro(state)
    if com_erro is not None:
        emit_interrompida(com_erro)
        return

    proxima = step_pendente(state)
    if proxima is None:
        emit_sem_pendencias()
        return

    emit_step(workflow_steps, proxima, state.get("input_params") or {})


def cmd_add_steps(args, workflow_steps):
    """Injeta etapas-instância no estado, imediatamente antes do step --before.

    Cada item do array JSON requer `id`, `title` e `template` (o id de um step
    marcado como `**Tipo:** template` no workflow). A sessão é herdada do
    template; o status entra como PENDING. É idempotente por `id`: ids já
    presentes no estado são mantidos como estão (preservando seu status/ordem),
    de modo que reexecutar a etapa que injeta — numa retomada — não duplica nem
    reabre módulos já processados.
    """
    state = load_state(args.execution_state_file, "--add-steps")

    if not args.before:
        die("--before <id> é obrigatório para --add-steps: é o step âncora antes "
            "do qual as etapas serão inseridas.")

    try:
        incoming = json.loads(args.add_steps)
    except (TypeError, json.JSONDecodeError) as exc:
        die(f"--add-steps não é um JSON válido: {exc}")
    if not isinstance(incoming, list) or not incoming:
        die("--add-steps deve ser um array JSON não vazio de etapas.")

    templates = {w["id"]: w for w in workflow_steps if w.get("is_template")}

    anchor_idx = next((i for i, s in enumerate(state["steps"])
                       if isinstance(s, dict) and s.get("id") == args.before), None)
    if anchor_idx is None:
        die(f"--before: não há step com id '{args.before}' no estado.")

    existentes = {s.get("id") for s in state["steps"] if isinstance(s, dict)}

    a_inserir, adicionados, ignorados = [], [], []
    for item in incoming:
        if not isinstance(item, dict):
            die("cada item de --add-steps deve ser um objeto JSON.")
        sid, title, tmpl = item.get("id"), item.get("title"), item.get("template")
        if not sid or not title or not tmpl:
            die("cada etapa de --add-steps requer 'id', 'title' e 'template'.")
        if tmpl not in templates:
            die(f"template '{tmpl}' não existe no workflow ou não é do tipo "
                "template: não há corpo-modelo para a etapa '{}'.".format(sid))
        if sid in existentes:
            ignorados.append(sid)
            continue
        a_inserir.append({
            "id": sid,
            "title": title,
            "session": templates[tmpl]["session"],
            "template": tmpl,
            "status": STATUS_PENDING,
            "completed_at": None,
        })
        existentes.add(sid)
        adicionados.append(sid)

    if a_inserir:
        state["steps"][anchor_idx:anchor_idx] = a_inserir
        save_state(args.execution_state_file, state)

    envelope(SUCESSO,
             descricao=(f"{len(adicionados)} etapa(s) inserida(s) antes de "
                        f"'{args.before}'; {len(ignorados)} já existia(m) e "
                        "foi(ram) mantida(s)."),
             resultado=("Inseridas: " + (", ".join(adicionados) or "nenhuma")
                        + "\nMantidas (já existiam): "
                        + (", ".join(ignorados) or "nenhuma")),
             acoes=["Siga o fluxo normal: obtenha a próxima etapa com "
                    "--get-next-step."])


def cmd_done(args):
    state = load_state(args.execution_state_file, "--done")

    alvo = find_step(state, args.done)

    if args.input_params:
        novos = parse_input_params(args.input_params)
        atuais = state.get("input_params")
        if atuais is None:
            atuais = {}
            state["input_params"] = atuais
        if not isinstance(atuais, dict):
            die("o campo 'input_params' do estado não é um objeto JSON válido.")
        atuais.update(novos)

    alvo["status"] = STATUS_ERROR if content_indica_erro(args.content) else STATUS_DONE
    alvo["completed_at"] = now()

    save_state(args.execution_state_file, state)
    append_step_report(args.execution_report_file, args.content,
                       alvo.get("session") or SEM_SESSAO)
    emit_done(alvo)


def cmd_finish(args):
    """Apensa as Considerações Finais ao relatório e devolve o Status Final.
    NÃO altera o arquivo de estado."""
    state = load_state(args.execution_state_file, "--finish")

    append_report(args.execution_report_file, args.content,
                  header="## Considerações Finais")
    emit_finish(state, args.execution_report_file)


# --------------------------------- CLI -----------------------------------------

def build_parser():
    # O detalhamento por comando vive na docstring do módulo e é reaproveitado
    # aqui, para que --help e o topo do arquivo nunca divirjam.
    parser = argparse.ArgumentParser(
        description="Controlador de etapas da skill spring-upgrade-v2.",
        epilog=__doc__.split("COMANDOS\n========\n", 1)[1].strip(),
        formatter_class=argparse.RawDescriptionHelpFormatter)
    grupo = parser.add_mutually_exclusive_group(required=True)
    grupo.add_argument("--start", action="store_true",
                       help="Inicia nova execução (--resume false) ou retoma a "
                            "anterior (--resume true). Não entrega etapa.")
    grupo.add_argument("--get-next-step", action="store_true",
                       help="Entrega a próxima etapa (ou reemite a aberta).")
    grupo.add_argument("--done", metavar="ID",
                       help="Registra a etapa <ID> e a fecha.")
    grupo.add_argument("--add-steps", metavar="JSON", dest="add_steps",
                       help="Injeta etapas (array JSON) no estado, antes de "
                            "--before. Idempotente por id.")
    grupo.add_argument("--finish", action="store_true",
                       help="Sela a execução e fecha o relatório.")

    parser.add_argument("--resume", choices=["true", "false"],
                        help="(--start) obrigatório. 'true' tenta retomar a "
                             "execução anterior (recai em nova execução se não "
                             "houver estado); 'false' inicia sempre uma nova.")

    parser.add_argument("--clean-dir", dest="clean_dir", default=None,
                        help="(--start, nova execução) se informado, limpa (rm -rf) "
                             "o diretório passado; se omitido, não limpa. O caminho "
                             "é validado (precisa conter um segmento .tmp, nunca o "
                             "próprio .tmp nem a raiz). Aplica-se também quando "
                             "--resume true recai em nova execução; ignorado numa "
                             "retomada de fato.")

    parser.add_argument("--before", metavar="ID",
                        help="(--add-steps) id do step âncora; as etapas são "
                             "inseridas imediatamente antes dele.")

    parser.add_argument("--workflow-file",
                        help="Caminho do arquivo de workflow (--start, "
                             "--get-next-step).")
    parser.add_argument("--execution-state-file", required=True,
                        help="Caminho do arquivo de estado da execução.")
    parser.add_argument("--execution-report-file",
                        help="Caminho do arquivo de relatório da execução "
                             "(--start, --done, --finish).")

    parser.add_argument("--input-params",
                        help="Objeto JSON com os parâmetros de entrada em "
                             "\"input_params\": inicial no --start; no --done, "
                             "mesclado (parâmetros criados/alterados na etapa).")

    parser.add_argument("--content",
                        help="Markdown a registrar no relatório (--start, "
                             "--done, --finish). Veja abaixo o que cada "
                             "comando espera.")
    return parser


def verbo_ativo(args):
    if args.start:
        return "start"
    if args.get_next_step:
        return "get_next_step"
    if args.done:
        return "done"
    if args.add_steps is not None:
        return "add_steps"
    return "finish"


def main():
    args = build_parser().parse_args()
    verbo = verbo_ativo(args)

    nome = f"--{verbo.replace('_', '-')}"

    if verbo == "start" and args.resume is None:
        die("--resume é necessário para --start: informe 'true' (retomar a "
            "execução anterior) ou 'false' (iniciar uma nova).")

    # Em todo --start o relatório é exigido: na nova execução recebe o cabeçalho
    # e, numa retomada que reabre uma etapa que falhou, recebe o marcador de
    # retomada. (A validação de --input-params e --workflow-file para a nova
    # execução fica no cmd_start, que é quem sabe, pela existência do estado, se
    # o --start recai em nova execução ou em retomada.)
    precisa_report = verbo in ("start", "done", "finish")
    if precisa_report and not args.execution_report_file:
        die(f"--execution-report-file é necessário para {nome}: é nele que o "
            "conteúdo enviado em --content será registrado.")

    # --start lê o workflow para obter as etapas (nova execução) e o bloco
    # opcional `## Objetivo do Workflow`. Como um --resume true sem estado recai em
    # nova execução, o workflow é lido também nesse caso — por isso o --start
    # sempre tenta lê-lo quando o caminho é informado. --get-next-step e
    # --add-steps exigem o workflow; --done/--finish nunca o leem.
    if verbo == "start":
        workflow_steps = parse_workflow(args.workflow_file) if args.workflow_file else None
        overview = parse_overview(args.workflow_file) if args.workflow_file else ""
        cmd_start(args, workflow_steps, overview)
    elif verbo in ("get_next_step", "add_steps"):
        if not args.workflow_file:
            die(f"--workflow-file é necessário para {nome}.")
        workflow_steps = parse_workflow(args.workflow_file)
        if verbo == "get_next_step":
            cmd_get_next_step(args, workflow_steps)
        else:
            cmd_add_steps(args, workflow_steps)
    else:
        (cmd_done if verbo == "done" else cmd_finish)(args)


if __name__ == "__main__":
    main()
