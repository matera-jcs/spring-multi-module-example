#!/usr/bin/env python3
"""
search-libs-spring-deps.py

Analisa um pom.xml de entrada e devolve a lista de todas as bibliotecas
cuja versão está EXPLICITAMENTE declarada no pom e que possuem relação
com o Spring Boot ou Spring Framework — ou seja, apenas as dependências
que precisariam ser ajustadas em uma migração de versão do Spring.

Fluxo:
  1. Lê o pom.xml original (declarações com <version> explícita + locais)
     Resolve ${propriedades} via hierarquia local (relativePath)
  2. Para cada dependência: analisa o POM no .m2 (hierarquia completa);
     se nada for encontrado, usa jdeps no JAR como fallback
  3. Exibe resultado formatado

Uso:
    python3 search-libs-spring-deps.py /caminho/para/pom.xml
"""

import re
import sys
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Optional
from dataclasses import dataclass, field


# ─────────────────────────────────────────────────────────────────────────────
# Constantes
# ─────────────────────────────────────────────────────────────────────────────

M2_REPO   = Path.home() / ".m2" / "repository"
NS        = {"m": "http://maven.apache.org/POM/4.0.0"}
MAX_DEPTH = 10

SPRING_BOOT_PROP_KEYS = {
    "spring-boot.version",
    "version.spring-boot",
    "springBootVersion",
    "spring.boot.version",
    "springboot.version",
}
SPRING_FWK_PROP_KEYS = {
    "spring.version",
    "version.spring.framework",
    "spring-framework.version",
    "springFrameworkVersion",
    "spring.framework.version",
}
SPRING_BOOT_BOM_COORDS = {
    "org.springframework.boot:spring-boot-dependencies",
    "org.springframework.boot:spring-boot-starter-parent",
}
SPRING_FWK_BOM_COORDS = {
    "org.springframework:spring-framework-bom",
}
# Artefatos cujas versões diretas identificam a versão do Spring Boot
SPRING_BOOT_KEY_ARTIFACTS = {
    "org.springframework.boot:spring-boot",
    "org.springframework.boot:spring-boot-autoconfigure",
    "org.springframework.boot:spring-boot-starter",
}
# Artefatos cujas versões diretas identificam a versão do Spring Framework
SPRING_FWK_KEY_ARTIFACTS = {
    "org.springframework:spring-core",
    "org.springframework:spring-context",
    "org.springframework:spring-beans",
    "org.springframework:spring-web",
}


# ─────────────────────────────────────────────────────────────────────────────
# Data classes
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class DepDeclaration:
    """Representa onde uma dependência foi declarada no pom.xml original."""
    group_id:    str
    artifact_id: str
    version:     Optional[str]
    dep_type:    str = "jar"
    locations:   list = field(default_factory=list)


@dataclass
class SpringInfo:
    """Resultado da análise Spring de uma dependência."""
    spring_related: bool          = False   # tem vínculo Spring
    boot_version:   Optional[str] = None    # versão do Spring Boot (se detectada)
    boot_source:    Optional[str] = None    # de onde veio a detecção do SB
    fwk_version:    Optional[str] = None    # versão do Spring Framework (se detectada)
    fwk_source:     Optional[str] = None    # de onde veio a detecção do SF
    via_jdeps:      bool          = False   # detecção foi via bytecode (jdeps)


# ─────────────────────────────────────────────────────────────────────────────
# Utilitários — XML
# ─────────────────────────────────────────────────────────────────────────────

def _strip_ns(tag: str) -> str:
    return re.sub(r"\{[^}]+\}", "", tag)


def _find_text(node: ET.Element, path: str) -> Optional[str]:
    el = node.find(path, NS)
    return el.text.strip() if (el is not None and el.text) else None


def _parse_xml(path: Path) -> Optional[ET.Element]:
    try:
        return ET.parse(path).getroot()
    except Exception:
        return None


# ─────────────────────────────────────────────────────────────────────────────
# Utilitários — .m2
# ─────────────────────────────────────────────────────────────────────────────

def _m2_pom(gid: str, aid: str, ver: str) -> Path:
    return M2_REPO / gid.replace(".", "/") / aid / ver / f"{aid}-{ver}.pom"


def _m2_jar(gid: str, aid: str, ver: str) -> Path:
    return M2_REPO / gid.replace(".", "/") / aid / ver / f"{aid}-{ver}.jar"


# ─────────────────────────────────────────────────────────────────────────────
# Utilitários — resolução de propriedades
# ─────────────────────────────────────────────────────────────────────────────

def _resolve(value: str, props: dict, depth: int = 8) -> str:
    if not value or depth == 0:
        return value
    resolved = re.sub(
        r"\$\{([^}]+)\}",
        lambda m: props.get(m.group(1), m.group(0)),
        value,
    )
    return _resolve(resolved, props, depth - 1) if ("${" in resolved and resolved != value) else resolved


def _is_resolved(v: Optional[str]) -> bool:
    return bool(v) and "${" not in v


# ─────────────────────────────────────────────────────────────────────────────
# Passo 1 — Coleta de propriedades da hierarquia local
# ─────────────────────────────────────────────────────────────────────────────

def collect_local_props(pom_xml: Path) -> dict:
    """
    Coleta todas as <properties> da hierarquia LOCAL do projeto seguindo
    <relativePath> enquanto o arquivo existir no filesystem.
    Propriedades do filho têm prioridade sobre as do pai.
    Para quando o parent não aponta para um arquivo local (parent no .m2).
    """
    props: dict = {}
    visited: set = set()
    current = pom_xml.resolve()

    while current and current.exists():
        canonical = str(current)
        if canonical in visited:
            break
        visited.add(canonical)

        root = _parse_xml(current)
        if root is None:
            break

        for child in root.findall("m:properties/*", NS):
            tag = _strip_ns(child.tag)
            if child.text:
                props.setdefault(tag, child.text.strip())   # filho não sobrescreve pai

        parent_node = root.find("m:parent", NS)
        if parent_node is None:
            break

        rel_path_node = parent_node.find("m:relativePath", NS)
        if rel_path_node is not None:
            rel_path = rel_path_node.text.strip() if rel_path_node.text else None
        else:
            rel_path = "../pom.xml"   # padrão Maven quando relativePath é omitido

        if not rel_path:
            break   # relativePath="" → parent está no .m2

        next_pom = (current.parent / rel_path).resolve()
        if next_pom.is_dir():
            next_pom = next_pom / "pom.xml"

        if not next_pom.exists():
            break   # parent não existe localmente, está no .m2

        current = next_pom

    return props


# ─────────────────────────────────────────────────────────────────────────────
# Passo 2a — Coleta de declarações do pom.xml original
# ─────────────────────────────────────────────────────────────────────────────

def _add_declaration(bucket: dict, decl: DepDeclaration) -> None:
    """Insere ou mescla uma declaração no dicionário keyed por groupId:artifactId."""
    key = f"{decl.group_id}:{decl.artifact_id}"
    if key in bucket:
        existing = bucket[key]
        for loc in decl.locations:
            if loc not in existing.locations:
                existing.locations.append(loc)
        if existing.version is None and _is_resolved(decl.version):
            existing.version = decl.version
    else:
        bucket[key] = decl


def _parse_deps_from(root: ET.Element, xpath: str, location: str) -> list:
    """Extrai dependências de um caminho XPath específico."""
    result = []
    for dep in root.findall(xpath, NS):
        gid  = _find_text(dep, "m:groupId")
        aid  = _find_text(dep, "m:artifactId")
        ver  = _find_text(dep, "m:version")
        dtype = _find_text(dep, "m:type") or "jar"
        if gid and aid:
            result.append(DepDeclaration(gid, aid, ver, dtype, [location]))
    return result


def collect_original_declarations(pom_xml: Path) -> dict:
    """
    Lê o pom.xml original e coleta todas as declarações de dependência,
    registrando onde cada uma foi declarada (<parent>, <dependencies>,
    <dependencyManagement>, <profiles> + id do profile).

    Retorna dict "groupId:artifactId" → DepDeclaration.
    """
    root = _parse_xml(pom_xml)
    if root is None:
        print(f"[ERRO] Falha ao parsear {pom_xml}")
        sys.exit(1)

    declarations: dict[str, DepDeclaration] = {}

    # <parent>
    parent = root.find("m:parent", NS)
    if parent is not None:
        gid = _find_text(parent, "m:groupId")
        aid = _find_text(parent, "m:artifactId")
        ver = _find_text(parent, "m:version")
        if gid and aid and ver:
            _add_declaration(declarations, DepDeclaration(gid, aid, ver, "pom", ["<parent>"]))

    # <dependencyManagement>
    for d in _parse_deps_from(root,
            ".//m:dependencyManagement/m:dependencies/m:dependency",
            "<dependencyManagement>"):
        _add_declaration(declarations, d)

    # <dependencies>
    for d in _parse_deps_from(root,
            "./m:dependencies/m:dependency",
            "<dependencies>"):
        _add_declaration(declarations, d)

    # <profiles>
    for profile in root.findall("./m:profiles/m:profile", NS):
        pid = _find_text(profile, "m:id") or "?"
        location = f"<profiles> ({pid})"
        for d in _parse_deps_from(profile,
                ".//m:dependencies/m:dependency",
                location):
            _add_declaration(declarations, d)

    return declarations



# ─────────────────────────────────────────────────────────────────────────────
# Passo 3 — Análise Spring via POM hierárquico
# ─────────────────────────────────────────────────────────────────────────────

def _build_local_props(root: ET.Element, inherited: dict,
                        gid: str, aid: str, ver: str) -> dict:
    """Monta o mapa de propriedades para o POM atual, herdando do caller."""
    props = {
        "project.version":    ver,
        "project.groupId":    gid,
        "project.artifactId": aid,
        **inherited,
    }
    for child in root.findall("m:properties/*", NS):
        tag = _strip_ns(child.tag)
        if child.text:
            props.setdefault(tag, child.text.strip())   # filho não sobrescreve herdado
    return props


def _analyze_pom_recursive(gid: str, aid: str, ver: str,
                            visited: set, depth: int,
                            inherited_props: dict) -> SpringInfo:
    """
    Percorre recursivamente o POM de uma lib e sua hierarquia (parent +
    BOMs importados em <dependencyManagement>) buscando sinais Spring.

    Coleta as duas versões (Boot e Framework) antes de retornar, navegando
    o parent chain enquanto alguma delas estiver ausente.
    """
    coord = f"{gid}:{aid}:{ver}"
    if coord in visited or depth > MAX_DEPTH:
        return SpringInfo()
    visited.add(coord)

    pom_file = _m2_pom(gid, aid, ver)
    if not pom_file.exists():
        return SpringInfo()

    root = _parse_xml(pom_file)
    if root is None:
        return SpringInfo()

    props = _build_local_props(root, inherited_props, gid, aid, ver)
    info  = SpringInfo()

    def _complete() -> bool:
        """True quando já temos tanto boot_version quanto fwk_version."""
        return bool(info.boot_version and info.fwk_version)

    # ── 1. Propriedades que indicam versão Spring Boot ────────────────────
    for key in SPRING_BOOT_PROP_KEYS:
        if key in props and not info.boot_version:
            v = _resolve(props[key], props)
            if _is_resolved(v):
                info.spring_related = True
                info.boot_version   = v
                info.boot_source    = f"propriedade '{key}'"

    # ── 2. Propriedades que indicam versão Spring Framework ───────────────
    for key in SPRING_FWK_PROP_KEYS:
        if key in props and not info.fwk_version:
            v = _resolve(props[key], props)
            if _is_resolved(v):
                info.spring_related = True
                info.fwk_version    = v
                info.fwk_source     = f"propriedade '{key}'"

    if _complete():
        return info

    # ── 3. <dependencyManagement> ─────────────────────────────────────────
    bom_queue: list[tuple[str, str, str]] = []   # BOMs importados para navegar depois

    for dep in root.findall(".//m:dependencyManagement/m:dependencies/m:dependency", NS):
        dep_g = _resolve(_find_text(dep, "m:groupId")    or "", props)
        dep_a = _resolve(_find_text(dep, "m:artifactId") or "", props)
        dep_v = _resolve(_find_text(dep, "m:version")    or "", props)
        dep_t = _find_text(dep, "m:type")  or "jar"
        dep_s = _find_text(dep, "m:scope") or ""
        coord_da = f"{dep_g}:{dep_a}"

        # BOM de Spring Boot → registra versão se ainda não tiver
        if coord_da in SPRING_BOOT_BOM_COORDS:
            info.spring_related = True
            if _is_resolved(dep_v) and not info.boot_version:
                info.boot_version = dep_v
                info.boot_source  = f"BOM {coord_da} em <dependencyManagement>"

        # BOM de Spring Framework → registra versão se ainda não tiver
        elif coord_da in SPRING_FWK_BOM_COORDS:
            info.spring_related = True
            if _is_resolved(dep_v) and not info.fwk_version:
                info.fwk_version = dep_v
                info.fwk_source  = f"BOM {coord_da} em <dependencyManagement>"

        # Qualquer BOM importado via scope=import, type=pom → enfileira para navegar
        if dep_s == "import" and dep_t == "pom" and _is_resolved(dep_v):
            bom_queue.append((dep_g, dep_a, dep_v))

    if _complete():
        return info

    # Navega os BOMs importados
    for b_gid, b_aid, b_ver in bom_queue:
        child_info = _analyze_pom_recursive(b_gid, b_aid, b_ver, visited, depth + 1, props)
        if child_info.spring_related:
            info.spring_related = True
            if not info.boot_version and child_info.boot_version:
                info.boot_version = child_info.boot_version
                info.boot_source  = child_info.boot_source
            if not info.fwk_version and child_info.fwk_version:
                info.fwk_version  = child_info.fwk_version
                info.fwk_source   = child_info.fwk_source
            if _complete():
                return info

    # ── 4. <dependencies> diretas na org.springframework ─────────────────
    for dep in root.findall(".//m:dependencies/m:dependency", NS):
        dep_g = _resolve(_find_text(dep, "m:groupId")    or "", props)
        dep_a = _resolve(_find_text(dep, "m:artifactId") or "", props)
        dep_v = _resolve(_find_text(dep, "m:version")    or "", props)

        if not dep_g.startswith("org.springframework"):
            continue

        info.spring_related = True
        coord_da = f"{dep_g}:{dep_a}"

        if _is_resolved(dep_v):
            if coord_da in SPRING_BOOT_KEY_ARTIFACTS and not info.boot_version:
                info.boot_version = dep_v
                info.boot_source  = f"dependência direta de {coord_da}"
            if coord_da in SPRING_FWK_KEY_ARTIFACTS and not info.fwk_version:
                info.fwk_version = dep_v
                info.fwk_source  = f"dependência direta de {coord_da}"

        if _complete():
            return info

    # ── 5. Sobe para o <parent> (mesmo se spring_related=True sem versão) ─
    parent = root.find("m:parent", NS)
    if parent is not None:
        p_g = _resolve(_find_text(parent, "m:groupId")    or "", props)
        p_a = _resolve(_find_text(parent, "m:artifactId") or "", props)
        p_v = _resolve(_find_text(parent, "m:version")    or "", props)
        if p_g and p_a and _is_resolved(p_v):
            parent_info = _analyze_pom_recursive(p_g, p_a, p_v, visited, depth + 1, props)
            if parent_info.spring_related:
                info.spring_related = True
                if not info.boot_version and parent_info.boot_version:
                    info.boot_version = parent_info.boot_version
                    info.boot_source  = parent_info.boot_source
                if not info.fwk_version and parent_info.fwk_version:
                    info.fwk_version  = parent_info.fwk_version
                    info.fwk_source   = parent_info.fwk_source

    return info


# ─────────────────────────────────────────────────────────────────────────────
# Passo 3c — Fallback: jdeps
# ─────────────────────────────────────────────────────────────────────────────

def _check_via_jdeps(gid: str, aid: str, ver: str) -> bool:
    """Executa jdeps no JAR e retorna True se encontrar referências org.springframework."""
    jar = _m2_jar(gid, aid, ver)
    if not jar.exists():
        return False
    try:
        result = subprocess.run(
            ["jdeps", "--ignore-missing-deps", str(jar)],
            capture_output=True, text=True, timeout=30,
        )
        return "org.springframework" in result.stdout
    except Exception:
        return False


# ─────────────────────────────────────────────────────────────────────────────
# Orquestrador: análise completa de uma lib
# ─────────────────────────────────────────────────────────────────────────────

def analyze_spring_relation(gid: str, aid: str, ver: str,
                             dep_type: str = "jar") -> Optional[SpringInfo]:
    """
    Retorna SpringInfo se a lib tiver vínculo com Spring, None caso contrário.
    Ordem: POM analysis → jdeps (somente para type=jar).
    """
    # 3a/3b: análise via POM hierárquico
    info = _analyze_pom_recursive(gid, aid, ver, set(), 0, {})
    if info.spring_related:
        return info

    # 3c: fallback jdeps (apenas para JARs)
    if dep_type == "jar" and _check_via_jdeps(gid, aid, ver):
        fallback = SpringInfo()
        fallback.spring_related = True
        fallback.via_jdeps      = True
        return fallback

    # 3d: sem vínculo Spring
    return None


# ─────────────────────────────────────────────────────────────────────────────
# Passo 4 — Output formatado
# ─────────────────────────────────────────────────────────────────────────────

def print_results(results: list) -> None:
    """
    results: list of (gid, aid, ver, SpringInfo, locations)
    """
    SEP = "=" * 56

    print()
    print(SEP)
    print(" Dependências declaradas com vínculo com Spring")
    print(SEP)

    if not results:
        print()
        print("  (nenhuma dependência com vínculo Spring encontrada)")
        print()
        return

    for gid, aid, ver, info, locations in results:
        label = f"{gid}:{aid}:{ver}"
        print()
        print(f"- {label}")

        # Versões detectadas
        if info.via_jdeps:
            print(f"    - Spring           : versão indeterminável (detectado via bytecode)")
        else:
            if info.boot_version:
                print(f"    - Spring Boot      : {info.boot_version}")
            if info.fwk_version:
                print(f"    - Spring Framework : {info.fwk_version}")
            if not info.boot_version and not info.fwk_version:
                print(f"    - Spring           : versão indeterminável")

        # Informações complementares
        print(f"    Informações Complementares")

        if info.via_jdeps:
            print(f"        - Spring detectado via: bytecode (jdeps)")
        else:
            if info.boot_source:
                print(f"        - Spring Boot detectado via: {info.boot_source}")
            if info.fwk_source:
                print(f"        - Spring Framework detectado via: {info.fwk_source}")
            if not info.boot_source and not info.fwk_source:
                print(f"        - Fonte: não determinável via POM")

        locs = ", ".join(locations)
        print(f"        - Locais declarados: {locs}")

    print()


# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────

def main() -> None:
    pom_xml = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path("pom.xml").resolve()

    if not pom_xml.exists():
        print(f"[ERRO] Arquivo não encontrado: {pom_xml}")
        sys.exit(1)

    # ── 1. Coleta declarações e resolve versões via propriedades locais ────
    print("[1/3] Coletando declarações do pom.xml e propriedades locais...")
    declarations = collect_original_declarations(pom_xml)
    local_props  = collect_local_props(pom_xml)

    # Apenas deps com <version> explícita; resolve ${...} via hierarquia local
    deps: list[tuple[str, str, str, str, list]] = []   # gid, aid, ver, type, locations
    unresolved: list[str] = []
    for key, decl in declarations.items():
        if decl.version is None:
            continue                          # sem <version> explícita → ignora
        ver = _resolve(decl.version, local_props)
        if _is_resolved(ver):
            deps.append((decl.group_id, decl.artifact_id, ver,
                          decl.dep_type, decl.locations))
        else:
            unresolved.append(f"{key} (versão: {decl.version})")

    print(f"       → {len(deps)} dependência(s) com versão explícita para análise")
    if unresolved:
        print(f"       ⚠ {len(unresolved)} dependência(s) com versão não resolvível localmente:")
        for u in unresolved:
            print(f"         - {u}")

    # ── 2. Analisa cada dependência ───────────────────────────────────────
    print("[2/3] Analisando vínculos com Spring...")
    results: list[tuple[str, str, str, SpringInfo, list]] = []

    for gid, aid, ver, dtype, locations in deps:
        label = f"{gid}:{aid}:{ver}"
        sys.stdout.write(f"       → {label:<70}\r")
        sys.stdout.flush()

        info = analyze_spring_relation(gid, aid, ver, dtype)
        if info:
            results.append((gid, aid, ver, info, locations))

    sys.stdout.write(" " * 80 + "\r")   # limpa a linha de progresso

    print(f"[3/3] {len(results)} dependência(s) com vínculo Spring encontrada(s).")

    # ── 3. Exibe resultado ────────────────────────────────────────────────
    print_results(results)


if __name__ == "__main__":
    main()
