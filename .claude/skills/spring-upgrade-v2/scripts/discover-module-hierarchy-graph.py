#!/usr/bin/env python3
"""
discover-module-graph.py

Descobre toda a arvore de modulos Maven de um projeto multi-modulo, a partir do
pom.xml raiz, e monta o grafo de precedencia entre eles: quais modulos devem ser
processados antes de outros, considerando 3 tipos de relacao "local" (dentro do
proprio projeto):
  - parent     : o <parent> do modulo B e o modulo A (dentro do projeto).
  - dependency : o modulo B declara uma <dependency> direta para o modulo A.
  - bom-import : o modulo B importa o modulo A como BOM via
                 <dependencyManagement><dependency><scope>import</scope>.

Alem do grafo, cada modulo tem tambem a sua versao efetiva de Spring Boot,
Spring Framework e Java coletadas.

Uso:
    python3 discover-module-graph.py <pom-path> <output-file>

Exemplo:
    python3 discover-module-graph.py /home/usuario/meu-projeto/pom.xml /home/usuario/meu-projeto/.tmp/module-hierarchy-graph.json
"""

import json
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

NS = {"m": "http://maven.apache.org/POM/4.0.0"}

M2_REPO = Path.home() / ".m2" / "repository"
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
SPRING_BOOT_KEY_ARTIFACTS = {
    "org.springframework.boot:spring-boot",
    "org.springframework.boot:spring-boot-autoconfigure",
    "org.springframework.boot:spring-boot-starter",
}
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
class SpringVersions:
    boot_version: Optional[str] = None
    boot_source: Optional[str] = None
    framework_version: Optional[str] = None
    framework_source: Optional[str] = None
    declares_spring_in_pom: bool = False


@dataclass
class _VersionHit:
    """Resultado interno de uma busca por versao Spring: quem (owner_id, gid:aid)
    efetivamente declara a versao, e onde (location_desc, ex.: "via <parent> para
    o 'X'") -- usado para compor as mensagens de boot_source/framework_source."""
    version: str
    owner_id: str
    location_desc: str


@dataclass
class ModuleNode:
    module_id: str  # groupId:artifactId
    group_id: Optional[str]
    artifact_id: Optional[str]
    version: Optional[str]
    packaging: str
    pom_path: str
    parent_id: Optional[str] = None  # groupId:artifactId do parent (mesmo que externo)
    parent_is_local: bool = False
    child_module_ids: list = field(default_factory=list)
    spring: SpringVersions = field(default_factory=SpringVersions)
    java_version: Optional[str] = None


@dataclass
class GraphEdge:
    from_module: str  # precisa ser processado antes
    to_module: str
    type: str  # parent | dependency | bom-import


# ─────────────────────────────────────────────────────────────────────────────
# Utilitarios — XML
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


def _resolve(value: Optional[str], props: Dict[str, str], depth: int = 8) -> Optional[str]:
    if not value or depth == 0:
        return value
    resolved = re.sub(r"\$\{([^}]+)\}", lambda m: props.get(m.group(1), m.group(0)), value)
    if "${" in resolved and resolved != value:
        return _resolve(resolved, props, depth - 1)
    return resolved


def _own_properties(root: ET.Element) -> Dict[str, str]:
    props: Dict[str, str] = {}
    for child in root.findall("m:properties/*", NS):
        tag = _strip_ns(child.tag)
        if child.text:
            props[tag] = child.text.strip()
    return props


def _is_resolved(v: Optional[str]) -> bool:
    return bool(v) and "${" not in v


def _m2_pom(gid: str, aid: str, ver: str) -> Path:
    return M2_REPO / gid.replace(".", "/") / aid / ver / f"{aid}-{ver}.pom"


def _build_local_props(root: ET.Element, inherited: Dict[str, str],
                        gid: str, aid: str, ver: str) -> Dict[str, str]:
    props = {
        "project.version": ver,
        "project.groupId": gid,
        "project.artifactId": aid,
        **inherited,
    }
    for child in root.findall("m:properties/*", NS):
        tag = _strip_ns(child.tag)
        if child.text:
            props.setdefault(tag, child.text.strip())
    return props


def _walk_local_parent_chain(pom_xml: Path):
    """Gera (path, root) para o proprio modulo e cada <parent> local (via relativePath),
    na ordem proprio -> pai -> avo. Usado para resolver valores efetivos (proprios ou
    herdados), sem depender do `.m2` -- sempre le o pom.xml mais atual em disco."""
    visited: Set[str] = set()
    current: Optional[Path] = pom_xml.resolve()

    while current and current.exists():
        canonical = str(current)
        if canonical in visited:
            break
        visited.add(canonical)

        root = _parse_xml(current)
        if root is None:
            break

        yield current, root

        parent_node = root.find("m:parent", NS)
        if parent_node is None:
            break

        rel_path_node = parent_node.find("m:relativePath", NS)
        rel_path = rel_path_node.text.strip() if (rel_path_node is not None and rel_path_node.text) else "../pom.xml"
        if not rel_path:
            break

        next_pom = (current.parent / rel_path).resolve()
        if next_pom.is_dir():
            next_pom = next_pom / "pom.xml"
        if not next_pom.exists():
            break
        current = next_pom


def collect_local_props(pom_xml: Path) -> Dict[str, str]:
    """Sobe a cadeia de <parent><relativePath> local coletando properties (filho tem prioridade)."""
    props: Dict[str, str] = {}
    for _, root in _walk_local_parent_chain(pom_xml):
        for child in root.findall("m:properties/*", NS):
            tag = _strip_ns(child.tag)
            if child.text:
                props.setdefault(tag, child.text.strip())
    return props

    return props


def _find_local_property_owner(pom_xml: Path, key: str) -> Optional[Tuple[str, str]]:
    """Sobe a cadeia local de <parent> (proprio -> pai -> avo) e retorna (module_id, pom_path)
    do primeiro pom cujo proprio <properties> declara `key` -- usado para distinguir
    declaracao propria de heranca via parent local."""
    for path, root in _walk_local_parent_chain(pom_xml):
        if key not in _own_properties(root):
            continue
        gid = _find_text(root, "m:groupId")
        aid = _find_text(root, "m:artifactId")
        if gid is None:
            parent_node = root.find("m:parent", NS)
            if parent_node is not None:
                gid = _find_text(parent_node, "m:groupId")
        module_id = f"{gid}:{aid}" if gid and aid else str(path)
        return module_id, str(path)
    return None


def _analyze_pom_recursive(gid: str, aid: str, ver: str, visited: Set[str],
                           depth: int, inherited_props: Dict[str, str],
                           local_lookup: Dict[str, Path]) -> Tuple[Optional["_VersionHit"], Optional["_VersionHit"]]:
    """Segue parents/BOMs em busca de versoes Spring: usa o pom.xml local (mais
    atual) quando o GAV pertence a um modulo ja descoberto no projeto; caso
    contrario, cai para o pom cacheado no repositorio `.m2` local. Retorna
    (boot_hit, framework_hit), cada um identificando o owner (gid:aid de quem
    efetivamente declara a versao) e a descricao de onde ela esta definida."""
    coord = f"{gid}:{aid}:{ver}"
    if coord in visited or depth > MAX_DEPTH:
        return None, None
    visited.add(coord)

    local_pom = local_lookup.get(f"{gid}:{aid}")
    if local_pom is not None:
        root = _parse_xml(local_pom)
    else:
        pom_file = _m2_pom(gid, aid, ver)
        if not pom_file.exists():
            return None, None
        root = _parse_xml(pom_file)

    if root is None:
        return None, None

    props = _build_local_props(root, inherited_props, gid, aid, ver)
    owner_id = f"{gid}:{aid}"
    boot_hit: Optional[_VersionHit] = None
    fwk_hit: Optional[_VersionHit] = None

    def _complete() -> bool:
        return bool(boot_hit and fwk_hit)

    for key in SPRING_BOOT_PROP_KEYS:
        if key in props and not boot_hit:
            v = _resolve(props[key], props)
            if _is_resolved(v):
                boot_hit = _VersionHit(v, owner_id, f"via propriedade '{key}'")

    for key in SPRING_FWK_PROP_KEYS:
        if key in props and not fwk_hit:
            v = _resolve(props[key], props)
            if _is_resolved(v):
                fwk_hit = _VersionHit(v, owner_id, f"via propriedade '{key}'")

    if _complete():
        return boot_hit, fwk_hit

    bom_queue: List[Tuple[str, str, str]] = []

    for dep in root.findall(".//m:dependencyManagement/m:dependencies/m:dependency", NS):
        dep_g = _resolve(_find_text(dep, "m:groupId") or "", props)
        dep_a = _resolve(_find_text(dep, "m:artifactId") or "", props)
        dep_v = _resolve(_find_text(dep, "m:version") or "", props)
        dep_t = _find_text(dep, "m:type") or "jar"
        dep_s = _find_text(dep, "m:scope") or ""
        coord_da = f"{dep_g}:{dep_a}"

        if coord_da in SPRING_BOOT_BOM_COORDS and _is_resolved(dep_v) and not boot_hit:
            boot_hit = _VersionHit(dep_v, owner_id, f"via <dependencyManagement> para o BOM '{coord_da}'")
        elif coord_da in SPRING_FWK_BOM_COORDS and _is_resolved(dep_v) and not fwk_hit:
            fwk_hit = _VersionHit(dep_v, owner_id, f"via <dependencyManagement> para o BOM '{coord_da}'")

        if dep_s == "import" and dep_t == "pom" and _is_resolved(dep_v):
            bom_queue.append((dep_g, dep_a, dep_v))

    if _complete():
        return boot_hit, fwk_hit

    for b_gid, b_aid, b_ver in bom_queue:
        child_boot, child_fwk = _analyze_pom_recursive(b_gid, b_aid, b_ver, visited, depth + 1, props, local_lookup)
        if not boot_hit and child_boot:
            boot_hit = child_boot
        if not fwk_hit and child_fwk:
            fwk_hit = child_fwk
        if _complete():
            return boot_hit, fwk_hit

    for dep in root.findall("m:dependencies/m:dependency", NS):
        dep_g = _resolve(_find_text(dep, "m:groupId") or "", props)
        dep_a = _resolve(_find_text(dep, "m:artifactId") or "", props)
        dep_v = _resolve(_find_text(dep, "m:version") or "", props)

        if not dep_g.startswith("org.springframework"):
            continue

        coord_da = f"{dep_g}:{dep_a}"
        if _is_resolved(dep_v):
            if coord_da in SPRING_BOOT_KEY_ARTIFACTS and not boot_hit:
                boot_hit = _VersionHit(dep_v, owner_id, f"via <dependency> para o '{coord_da}'")
            if coord_da in SPRING_FWK_KEY_ARTIFACTS and not fwk_hit:
                fwk_hit = _VersionHit(dep_v, owner_id, f"via <dependency> para o '{coord_da}'")

        if _complete():
            return boot_hit, fwk_hit

    parent = root.find("m:parent", NS)
    if parent is not None:
        p_g = _resolve(_find_text(parent, "m:groupId") or "", props)
        p_a = _resolve(_find_text(parent, "m:artifactId") or "", props)
        p_v = _resolve(_find_text(parent, "m:version") or "", props)
        coord_pa = f"{p_g}:{p_a}"
        if _is_resolved(p_v):
            if coord_pa in SPRING_BOOT_BOM_COORDS and not boot_hit:
                boot_hit = _VersionHit(p_v, owner_id, f"via <parent> para o '{coord_pa}'")
            if coord_pa in SPRING_FWK_BOM_COORDS and not fwk_hit:
                fwk_hit = _VersionHit(p_v, owner_id, f"via <parent> para o '{coord_pa}'")
        if p_g and p_a and _is_resolved(p_v) and not _complete():
            parent_boot, parent_fwk = _analyze_pom_recursive(p_g, p_a, p_v, visited, depth + 1, props, local_lookup)
            if not boot_hit and parent_boot:
                boot_hit = parent_boot
            if not fwk_hit and parent_fwk:
                fwk_hit = parent_fwk

    return boot_hit, fwk_hit


def _own_pom_declares_spring(root: ET.Element, props: Dict[str, str]) -> bool:
    """True se o proprio pom.xml (sem heranca) referencia Spring via <parent>,
    <dependencyManagement> ou <dependency>."""
    parent = root.find("m:parent", NS)
    if parent is not None:
        p_g = _resolve(_find_text(parent, "m:groupId") or "", props)
        if p_g.startswith("org.springframework"):
            return True

    for dep in root.findall(".//m:dependencyManagement/m:dependencies/m:dependency", NS):
        dep_g = _resolve(_find_text(dep, "m:groupId") or "", props)
        if dep_g.startswith("org.springframework"):
            return True

    for dep in root.findall("m:dependencies/m:dependency", NS):
        dep_g = _resolve(_find_text(dep, "m:groupId") or "", props)
        if dep_g.startswith("org.springframework"):
            return True

    return False


def _collect_spring_dependencies(root: ET.Element, props: Dict[str, str],
                                  local_lookup: Dict[str, Path],
                                  visited: Set[str], depth: int) -> List[Tuple[str, str, str]]:
    """Retorna as dependencias org.springframework* declaradas em <dependencies> (nao
    <dependencyManagement>) do proprio pom e de toda a cadeia de <parent> (local ou
    remota via `.m2`) -- usado para o Caso 2: heranca real de <dependency> do parent."""
    found: List[Tuple[str, str, str]] = []

    for dep in root.findall("m:dependencies/m:dependency", NS):
        dep_g = _resolve(_find_text(dep, "m:groupId") or "", props)
        dep_a = _resolve(_find_text(dep, "m:artifactId") or "", props)
        dep_v = _resolve(_find_text(dep, "m:version") or "", props)
        if dep_g.startswith("org.springframework"):
            found.append((dep_g, dep_a, dep_v))

    parent = root.find("m:parent", NS)
    if parent is None:
        return found

    p_g = _resolve(_find_text(parent, "m:groupId") or "", props)
    p_a = _resolve(_find_text(parent, "m:artifactId") or "", props)
    p_v = _resolve(_find_text(parent, "m:version") or "", props)
    coord = f"{p_g}:{p_a}:{p_v}"
    if not p_g or not p_a or coord in visited or depth >= MAX_DEPTH:
        return found
    visited.add(coord)

    parent_root: Optional[ET.Element] = None
    local_pom = local_lookup.get(f"{p_g}:{p_a}")
    if local_pom is not None:
        parent_root = _parse_xml(local_pom)
    elif _is_resolved(p_v):
        pom_file = _m2_pom(p_g, p_a, p_v)
        if pom_file.exists():
            parent_root = _parse_xml(pom_file)

    if parent_root is None:
        return found

    parent_props = _build_local_props(parent_root, props, p_g, p_a, p_v)
    found.extend(_collect_spring_dependencies(parent_root, parent_props, local_lookup, visited, depth + 1))
    return found


def detect_spring_versions(root: ET.Element, local_props: Dict[str, str], pom_xml: Path,
                          local_lookup: Dict[str, Path]) -> SpringVersions:
    """Detecta versoes Spring em 2 casos: (1) o proprio pom.xml referencia Spring via
    <parent>, <dependencyManagement> ou <dependency>; (2) o proprio pom nao referencia
    Spring, mas o modulo tem codigo (packaging != pom) e herda transitivamente uma
    <dependency> a Spring via <dependencies> de algum <parent> (local ou remoto via
    `.m2`). Fora desses 2 casos, retorna vazio."""
    info = SpringVersions()
    gid = _find_text(root, "m:groupId") or ""
    aid = _find_text(root, "m:artifactId") or ""
    ver = _find_text(root, "m:version") or ""
    if not gid or not ver:
        parent = root.find("m:parent", NS)
        if parent is not None:
            if not gid:
                gid = _find_text(parent, "m:groupId") or ""
            if not ver:
                ver = _find_text(parent, "m:version") or ""

    props = _build_local_props(root, local_props, gid, aid, ver)
    packaging = _find_text(root, "m:packaging") or "jar"

    if not _own_pom_declares_spring(root, props):
        if packaging == "pom":
            return info
        if not _collect_spring_dependencies(root, props, local_lookup, set(), 0):
            return info

    for key in SPRING_BOOT_PROP_KEYS:
        if info.boot_version:
            break
        owner = _find_local_property_owner(pom_xml, key)
        if owner is None:
            continue
        v = _resolve(props.get(key), props)
        if not _is_resolved(v):
            continue
        owner_module_id, owner_pom_path = owner
        info.boot_version = v
        location_desc = f"via propriedade '{key}'"
        if owner_pom_path == str(pom_xml.resolve()):
            info.boot_source = f"Versão definida {location_desc}"
            info.declares_spring_in_pom = True
        else:
            info.boot_source = (
                f"Versão herdada do parent '{owner_module_id}'. "
                f"'{owner_module_id}' define a versão {location_desc}"
            )

    for key in SPRING_FWK_PROP_KEYS:
        if info.framework_version:
            break
        owner = _find_local_property_owner(pom_xml, key)
        if owner is None:
            continue
        v = _resolve(props.get(key), props)
        if not _is_resolved(v):
            continue
        owner_module_id, owner_pom_path = owner
        info.framework_version = v
        location_desc = f"via propriedade '{key}'"
        if owner_pom_path == str(pom_xml.resolve()):
            info.framework_source = f"Versão definida {location_desc}"
            info.declares_spring_in_pom = True
        else:
            info.framework_source = (
                f"Versão herdada do parent '{owner_module_id}'. "
                f"'{owner_module_id}' define a versão {location_desc}"
            )

    for dep in root.findall(".//m:dependencyManagement/m:dependencies/m:dependency", NS):
        dep_g = _resolve(_find_text(dep, "m:groupId") or "", props)
        dep_a = _resolve(_find_text(dep, "m:artifactId") or "", props)
        dep_v = _resolve(_find_text(dep, "m:version") or "", props)
        coord_da = f"{dep_g}:{dep_a}"

        if coord_da in SPRING_BOOT_BOM_COORDS and _is_resolved(dep_v) and not info.boot_version:
            info.boot_version = dep_v
            info.boot_source = f"Versão definida via <dependencyManagement> para o BOM '{coord_da}'"
            info.declares_spring_in_pom = True
        elif coord_da in SPRING_FWK_BOM_COORDS and _is_resolved(dep_v) and not info.framework_version:
            info.framework_version = dep_v
            info.framework_source = f"Versão definida via <dependencyManagement> para o BOM '{coord_da}'"
            info.declares_spring_in_pom = True

    for dep in root.findall("m:dependencies/m:dependency", NS):
        dep_g = _resolve(_find_text(dep, "m:groupId") or "", props)
        dep_a = _resolve(_find_text(dep, "m:artifactId") or "", props)
        dep_v = _resolve(_find_text(dep, "m:version") or "", props)

        if not dep_g.startswith("org.springframework"):
            continue

        coord_da = f"{dep_g}:{dep_a}"
        if _is_resolved(dep_v):
            if coord_da in SPRING_BOOT_KEY_ARTIFACTS and not info.boot_version:
                info.boot_version = dep_v
                info.boot_source = f"Versão definida via <dependency> para o '{coord_da}'"
                info.declares_spring_in_pom = True
            if coord_da in SPRING_FWK_KEY_ARTIFACTS and not info.framework_version:
                info.framework_version = dep_v
                info.framework_source = f"Versão definida via <dependency> para o '{coord_da}'"
                info.declares_spring_in_pom = True

    if info.boot_version and info.framework_version:
        return info

    parent = root.find("m:parent", NS)
    if parent is not None:
        p_g = _resolve(_find_text(parent, "m:groupId") or "", props)
        p_a = _resolve(_find_text(parent, "m:artifactId") or "", props)
        p_v = _resolve(_find_text(parent, "m:version") or "", props)
        coord_pa = f"{p_g}:{p_a}"
        if _is_resolved(p_v):
            if coord_pa in SPRING_BOOT_BOM_COORDS and not info.boot_version:
                info.boot_version = p_v
                info.boot_source = f"Versão definida via <parent> para o '{coord_pa}'"
                info.declares_spring_in_pom = True
            if coord_pa in SPRING_FWK_BOM_COORDS and not info.framework_version:
                info.framework_version = p_v
                info.framework_source = f"Versão definida via <parent> para o '{coord_pa}'"
                info.declares_spring_in_pom = True
        if p_g and p_a and _is_resolved(p_v) and not (info.boot_version and info.framework_version):
            parent_boot, parent_fwk = _analyze_pom_recursive(p_g, p_a, p_v, set(), 0, props, local_lookup)
            if not info.boot_version and parent_boot:
                info.boot_version = parent_boot.version
                info.boot_source = (
                    f"Versão herdada do parent '{parent_boot.owner_id}'. "
                    f"'{parent_boot.owner_id}' define a versão {parent_boot.location_desc}"
                )
            if not info.framework_version and parent_fwk:
                info.framework_version = parent_fwk.version
                info.framework_source = (
                    f"Versão herdada do parent '{parent_fwk.owner_id}'. "
                    f"'{parent_fwk.owner_id}' define a versão {parent_fwk.location_desc}"
                )

    return info


def detect_java_version(pom_xml: Path, local_props: Dict[str, str]) -> Optional[str]:
    """Versao efetiva do Java: propria do modulo ou herdada da cadeia local de <parent>.
    `local_props` ja contem as properties com prioridade do proprio modulo (collect_local_props)."""
    for key in ("java.version", "maven.compiler.release", "maven.compiler.source", "maven.compiler.target"):
        if key in local_props:
            v = _resolve(local_props[key], local_props)
            if _is_resolved(v):
                return v

    for _, root in _walk_local_parent_chain(pom_xml):
        for plugin in root.findall("m:build/m:plugins/m:plugin", NS):
            aid = _find_text(plugin, "m:artifactId")
            if aid and "maven-compiler-plugin" in aid:
                config = plugin.find("m:configuration", NS)
                if config is not None:
                    for tag in ("m:release", "m:source", "m:target"):
                        val = _find_text(config, tag)
                        if val:
                            v = _resolve(val, local_props)
                            if _is_resolved(v):
                                return v

    return None


# ─────────────────────────────────────────────────────────────────────────────
# Descoberta recursiva de modulos (via <modules><module>)
# ─────────────────────────────────────────────────────────────────────────────

def _discover_module_paths(root_pom: Path) -> List[Path]:
    discovered: List[Path] = []
    visited: Set[str] = set()
    queue: List[Path] = [root_pom]

    while queue:
        pom = queue.pop(0)
        canonical = str(pom.resolve())
        if canonical in visited:
            continue
        visited.add(canonical)

        if not pom.exists():
            continue

        discovered.append(pom)
        root = _parse_xml(pom)
        if root is None:
            continue

        for mod in root.findall("m:modules/m:module", NS):
            if not mod.text:
                continue
            child_dir = (pom.parent / mod.text.strip()).resolve()
            child_pom = child_dir / "pom.xml" if child_dir.is_dir() else child_dir
            queue.append(child_pom)

    return discovered


# ─────────────────────────────────────────────────────────────────────────────
# Extracao de node + dados brutos (dependencias/bom-imports) por modulo
# ─────────────────────────────────────────────────────────────────────────────

def _build_local_lookup(pom_paths: List[Path]) -> Dict[str, Path]:
    """Mapeia groupId:artifactId -> pom.xml para todo modulo local descoberto (ignora versao)."""
    lookup: Dict[str, Path] = {}
    for pom_path in pom_paths:
        root = _parse_xml(pom_path)
        if root is None:
            continue
        group_id = _find_text(root, "m:groupId")
        artifact_id = _find_text(root, "m:artifactId")
        if group_id is None:
            parent_node = root.find("m:parent", NS)
            if parent_node is not None:
                group_id = _find_text(parent_node, "m:groupId")
        if group_id and artifact_id:
            lookup[f"{group_id}:{artifact_id}"] = pom_path
    return lookup


def _extract_node(pom_path: Path, local_lookup: Dict[str, Path]) -> Optional[Tuple[ModuleNode, Dict]]:
    root = _parse_xml(pom_path)
    if root is None:
        return None

    group_id = _find_text(root, "m:groupId")
    artifact_id = _find_text(root, "m:artifactId")
    version = _find_text(root, "m:version")
    packaging = _find_text(root, "m:packaging") or "jar"

    parent_node = root.find("m:parent", NS)
    parent_group = parent_artifact = parent_version = None
    if parent_node is not None:
        parent_group = _find_text(parent_node, "m:groupId")
        parent_artifact = _find_text(parent_node, "m:artifactId")
        parent_version = _find_text(parent_node, "m:version")
        if group_id is None:
            group_id = parent_group
        if version is None:
            version = parent_version

    if group_id is None or artifact_id is None:
        return None

    props = _own_properties(root)
    props.setdefault("project.groupId", group_id)
    props.setdefault("project.artifactId", artifact_id)
    if version:
        props.setdefault("project.version", version)

    node = ModuleNode(
        module_id=f"{group_id}:{artifact_id}",
        group_id=group_id,
        artifact_id=artifact_id,
        version=_resolve(version, props),
        packaging=packaging,
        pom_path=str(pom_path.resolve()),
        parent_id=f"{parent_group}:{parent_artifact}" if parent_group and parent_artifact else None,
    )

    local_props = collect_local_props(pom_path)
    node.spring = detect_spring_versions(root, local_props, pom_path, local_lookup)
    node.java_version = detect_java_version(pom_path, local_props)

    raw = {"dependencies": [], "bom_imports": []}

    for dep in root.findall("m:dependencies/m:dependency", NS):
        dep_g = _find_text(dep, "m:groupId")
        dep_a = _find_text(dep, "m:artifactId")
        if dep_g and dep_a:
            raw["dependencies"].append(f"{dep_g}:{dep_a}")

    for dep in root.findall("m:dependencyManagement/m:dependencies/m:dependency", NS):
        dep_g = _find_text(dep, "m:groupId")
        dep_a = _find_text(dep, "m:artifactId")
        dep_t = _find_text(dep, "m:type") or "jar"
        dep_s = _find_text(dep, "m:scope") or ""
        if dep_g and dep_a and dep_t == "pom" and dep_s == "import":
            raw["bom_imports"].append(f"{dep_g}:{dep_a}")

    return node, raw


# ─────────────────────────────────────────────────────────────────────────────
# Deteccao de ciclos (DFS)
# ─────────────────────────────────────────────────────────────────────────────

def _detect_cycles(node_ids: Set[str], edges: List[GraphEdge]) -> List[List[str]]:
    adjacency: Dict[str, List[str]] = {nid: [] for nid in node_ids}
    for e in edges:
        adjacency.setdefault(e.from_module, []).append(e.to_module)

    WHITE, GRAY, BLACK = 0, 1, 2
    color = {nid: WHITE for nid in node_ids}
    cycles: List[List[str]] = []

    def dfs(node: str, stack: List[str]) -> None:
        color[node] = GRAY
        stack.append(node)
        for neighbor in adjacency.get(node, []):
            if neighbor not in color:
                continue
            if color[neighbor] == GRAY:
                cycle_start = stack.index(neighbor)
                cycles.append(stack[cycle_start:] + [neighbor])
            elif color[neighbor] == WHITE:
                dfs(neighbor, stack)
        stack.pop()
        color[node] = BLACK

    for nid in node_ids:
        if color[nid] == WHITE:
            dfs(nid, [])

    return cycles


# ─────────────────────────────────────────────────────────────────────────────
# Montagem do grafo
# ─────────────────────────────────────────────────────────────────────────────

def build_graph(pom_path: str) -> Dict:
    root_pom = Path(pom_path)
    if not root_pom.exists():
        return {
            "project_root": str(root_pom.parent.resolve()),
            "modules": [],
            "edges": [],
            "cycles": [],
            "errors": [f"pom.xml não encontrado em '{pom_path}'"],
        }

    pom_paths = _discover_module_paths(root_pom)
    local_lookup = _build_local_lookup(pom_paths)

    nodes: Dict[str, ModuleNode] = {}
    raw_by_id: Dict[str, Dict] = {}
    errors: List[str] = []

    for pom_path in pom_paths:
        extracted = _extract_node(pom_path, local_lookup)
        if extracted is None:
            errors.append(f"Falha ao processar '{pom_path}'")
            continue
        node, raw = extracted
        if node.module_id in nodes:
            errors.append(f"GAV duplicado detectado: '{node.module_id}' ({pom_path})")
            continue
        nodes[node.module_id] = node
        raw_by_id[node.module_id] = raw

    local_ids = set(nodes.keys())
    edges: List[GraphEdge] = []

    for module_id, node in nodes.items():
        if node.parent_id and node.parent_id in local_ids and node.parent_id != module_id:
            node.parent_is_local = True
            nodes[node.parent_id].child_module_ids.append(module_id)
            edges.append(GraphEdge(from_module=node.parent_id, to_module=module_id, type="parent"))

        for dep_id in raw_by_id[module_id]["dependencies"]:
            if dep_id in local_ids and dep_id != module_id:
                edges.append(GraphEdge(from_module=dep_id, to_module=module_id, type="dependency"))

        for bom_id in raw_by_id[module_id]["bom_imports"]:
            if bom_id in local_ids and bom_id != module_id:
                edges.append(GraphEdge(from_module=bom_id, to_module=module_id, type="bom-import"))

    cycles = _detect_cycles(local_ids, edges)

    return {
        "project_root": str(root_pom.parent.resolve()),
        "modules": [asdict(n) for n in nodes.values()],
        "edges": [asdict(e) for e in edges],
        "cycles": cycles,
        "errors": errors,
    }


def main() -> None:
    if len(sys.argv) != 3:
        print("Uso: python3 discover-module-graph.py <pom-path> <output-file>", file=sys.stderr)
        sys.exit(1)

    pom_path, output_file = sys.argv[1], sys.argv[2]
    result = build_graph(pom_path)

    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Arvore de estrutura dos modulos gerada com {len(result['modules'])} modulo(s) e {len(result['edges'])} aresta(s) -> {output_path}")
    if result["cycles"]:
        print(f"AVISO: {len(result['cycles'])} ciclo(s) detectado(s) no grafo.", file=sys.stderr)
    if result["errors"]:
        print(f"AVISO: {len(result['errors'])} erro(s) durante o parsing.", file=sys.stderr)


if __name__ == "__main__":
    main()
