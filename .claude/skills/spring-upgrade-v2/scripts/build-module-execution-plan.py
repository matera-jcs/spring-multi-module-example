#!/usr/bin/env python3
"""
build-execution-plan.py

Le o grafo de modulos gerado por discover-module-graph.py e calcula a ordem de
execucao (ordenacao topologica, por "batches") para o processamento dos modulos.

Modulos dentro de um mesmo batch nao possuem relacao de precedencia entre si e 
teoricamente podem ser processados em paralelo.

A ordenacao topologica e calculada sobre o grafo completo (todos os modulos),
mas o plano final so mantem os modulos que efetivamente precisam ser
atualizados -- ou seja, aqueles cujo campo `spring` (boot_version ou
framework_version) veio preenchido no grafo de entrada. Modulos sem nenhuma
referencia a Spring sao descartados do plano, preservando a ordem relativa
entre os modulos mantidos.

Uso:
    python3 build-module-execution-plan.py <module-graph-file> <output-file>

Exemplo:
    python3 build-module-execution-plan.py /home/usuario/meu-projeto/.tmp/module-hierarchy-graph.json /home/usuario/meu-projeto/.tmp/module-execution-plan.json
"""

import json
import sys
from pathlib import Path
from typing import Dict, List


def _needs_spring_update(module: Dict) -> bool:
    """True se o modulo tem alguma versao Spring efetiva detectada (boot ou framework)."""
    spring = module.get("spring") or {}
    return bool(spring.get("boot_version") or spring.get("framework_version"))


def build_plan(graph: Dict) -> Dict:
    module_ids = [m["module_id"] for m in graph.get("modules", [])]
    edges = graph.get("edges", [])
    modules_needing_update = {m["module_id"] for m in graph.get("modules", []) if _needs_spring_update(m)}

    if graph.get("cycles"):
        return {
            "status": "ERROR",
            "reason": "O grafo de modulos contem ciclo(s) — não é possível calcular uma ordem topológica.",
            "cycles": graph["cycles"],
            "batches": [],
            "execution_order": [],
        }

    in_degree: Dict[str, int] = {mid: 0 for mid in module_ids}
    adjacency: Dict[str, List[str]] = {mid: [] for mid in module_ids}

    for edge in edges:
        src, dst = edge["from_module"], edge["to_module"]
        if src not in in_degree or dst not in in_degree:
            continue
        adjacency[src].append(dst)
        in_degree[dst] += 1

    remaining = dict(in_degree)
    batches: List[List[str]] = []
    processed: List[str] = []

    current_batch = sorted(mid for mid, deg in remaining.items() if deg == 0)

    while current_batch:
        batches.append(current_batch)
        processed.extend(current_batch)
        next_batch_candidates: List[str] = []

        for mid in current_batch:
            for neighbor in adjacency.get(mid, []):
                remaining[neighbor] -= 1
                if remaining[neighbor] == 0:
                    next_batch_candidates.append(neighbor)

        current_batch = sorted(set(next_batch_candidates))

    unresolved = [mid for mid in module_ids if mid not in processed]
    if unresolved:
        return {
            "status": "ERROR",
            "reason": "Ciclo residual detectado — módulos não puderam ser ordenados.",
            "cycles": [unresolved],
            "batches": [],
            "execution_order": [],
        }

    execution_order = []
    order_index = 1
    filtered_batches: List[List[str]] = []
    for batch in batches:
        filtered_batch = [mid for mid in batch if mid in modules_needing_update]
        if not filtered_batch:
            continue
        filtered_batches.append(filtered_batch)

    for batch_index, batch in enumerate(filtered_batches):
        for mid in batch:
            execution_order.append({
                "order_index": order_index,
                "module_id": mid,
                "batch": batch_index,
            })
            order_index += 1

    return {
        "status": "OK",
        "batches": filtered_batches,
        "execution_order": execution_order,
    }


def main() -> None:
    if len(sys.argv) != 3:
        print("Uso: python3 build-module-execution-plan.py <module-graph-file> <output-file>", file=sys.stderr)
        sys.exit(1)

    graph_file, output_file = sys.argv[1], sys.argv[2]
    graph = json.loads(Path(graph_file).read_text(encoding="utf-8"))

    plan = build_plan(graph)

    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")

    total = len(plan.get("execution_order", []))
    print(f"Plano de execucao gerado ({plan['status']}): {total} modulo(s) em {len(plan.get('batches', []))} batch(es) -> {output_path}")
    if plan["status"] == "ERROR":
        print(f"ERRO: {plan.get('reason')}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
