#!/usr/bin/env python3
"""
extract-effective-spring-bom-deps.py

Baixa o BOM do Spring Boot, executa `mvn help:effective-pom` sobre ele
e extrai apenas o <dependencyManagement>.

Output: JSON com as dependências gerenciadas (versões resolvidas) no stdout.
"""

import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Optional

M2_REPO = Path.home() / ".m2" / "repository"
NS = {"m": "http://maven.apache.org/POM/4.0.0"}


def ensure_bom(version: str) -> Optional[Path]:
    """Garante que o BOM do Spring Boot está no local do Maven."""
    bom_dir = M2_REPO / "org" / "springframework" / "boot" / "spring-boot-dependencies" / version
    pom_file = bom_dir / f"spring-boot-dependencies-{version}.pom"

    if pom_file.exists():
        return pom_file

    result = subprocess.run(
        ["mvn", "-q", "dependency:get",
         f"-Dartifact=org.springframework.boot:spring-boot-dependencies:{version}:pom"],
        capture_output=True, text=True, timeout=120,
    )
    if result.returncode != 0:
        print(f"ERRO: Falha ao baixar BOM: {result.stderr}", file=sys.stderr)
        sys.exit(1)

    return pom_file if pom_file.exists() else None


def extract_managed_dependencies(root: ET.Element, props: dict) -> dict:
    """
    Extrai todas as dependências de <dependencyManagement>,
    resolvendo referências a propriedades locais.
    Retorna {groupId:artifactId: version}
    """
    managed = {}
    deps_elem = root.find("m:dependencyManagement/m:dependencies", NS)
    if deps_elem is None:
        return managed

    for dep in deps_elem.findall("m:dependency", NS):
        g = dep.find("m:groupId", NS)
        a = dep.find("m:artifactId", NS)
        v = dep.find("m:version", NS)
        if g is not None and a is not None and v is not None:
            gid = g.text.strip()
            aid = a.text.strip()
            ver = v.text.strip()
            key = f"{gid}:{aid}"
            if key not in managed:
                managed[key] = ver

    return managed


def resolve_properties(managed: dict, props: dict) -> dict:
    """
    Resolve referências ${prop} nas versões das dependências gerenciadas.
    Itera até que nenhuma referência pendente reste ou estabilize.
    """
    max_iterations = 10
    for _ in range(max_iterations):
        changed = False
        for key, ver in managed.items():
            if "${" not in ver:
                continue
            resolved = ver
            for pname, pval in props.items():
                resolved = resolved.replace(f"${{{pname}}}", pval)
            if "${" not in resolved:
                managed[key] = resolved
                changed = True
        if not changed:
            break

    # Remove entradas que ainda têm ${} não resolvido
    return {k: v for k, v in managed.items() if "${" not in v}


def main():
    if len(sys.argv) != 2:
        print("Uso: extract-effective-spring-bom-deps.py <spring-boot-version>", file=sys.stderr)
        sys.exit(1)

    version = sys.argv[1]
    bom_file = ensure_bom(version)

    if bom_file is None:
        print(f"[ERRO] BOM spring-boot-dependencies:{version} não disponível", file=sys.stderr)
        sys.exit(1)

    effective_pom_file = bom_file.parent / "effective-pom.xml"
    result = subprocess.run(
        ["mvn", "-q", "help:effective-pom", "-f", str(bom_file),
         "-Doutput=" + str(effective_pom_file)],
        capture_output=True, text=True, timeout=300,
    )
    if result.returncode != 0:
        print(f"ERRO: Falha ao gerar effective-pom: {result.stderr}", file=sys.stderr)
        sys.exit(1)

    if not effective_pom_file.exists() or effective_pom_file.stat().st_size == 0:
        print("ERRO: effective-pom.xml não foi gerado ou está vazio", file=sys.stderr)
        sys.exit(1)

    tree = ET.parse(effective_pom_file)
    root = tree.getroot()

    # Extrai properties para resolver referências nas versões
    props = {}
    props_elem = root.find("m:properties", NS)
    if props_elem is not None:
        for child in props_elem:
            tag = child.tag.replace("{http://maven.apache.org/POM/4.0.0}", "")
            if child.text:
                props[tag] = child.text.strip()

    managed = extract_managed_dependencies(root, props)
    managed_resolved = resolve_properties(managed, props)

    import json

    output = {
        "version": version,
        "managed_dependencies": managed_resolved,
    }

    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
