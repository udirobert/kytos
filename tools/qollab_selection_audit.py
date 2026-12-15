#!/usr/bin/env python3
"""Audit connected four-node source→pocket slices in the c008 KRAS core.

Local-only classical/exact analysis for the post-submission Qollab experiment
queue. It uses scipy expm and no quantum backend. The output records how often
single-edge deletions increase quantum readout, decrease classical readout, or
show both signs.
"""

from __future__ import annotations

import argparse
import itertools
import json
from collections import deque
from pathlib import Path

import numpy as np
from scipy.linalg import expm

REPO_ROOT = Path(__file__).resolve().parent.parent
GRAPH_PATH = (
    REPO_ROOT / "experiments/cleveland/c008-moth-qpu-tomography/metrics/graphs/kras_core.json"
)
SOURCE = 0
POCKET = 8
TIMES = [0.5, 1.0, 1.5, 2.0, 3.0]
SELECTED_NODES = [0, 3, 8, 11]
SELECTED_DELETED_EDGE = [0, 11]
SIGN_EPSILON = 1e-12


def _is_connected(nodes: tuple[int, ...], edges: list[tuple[int, int]]) -> bool:
    adjacency = {node: [] for node in nodes}
    for i, j in edges:
        adjacency[i].append(j)
        adjacency[j].append(i)
    seen = {nodes[0]}
    queue = deque([nodes[0]])
    while queue:
        node = queue.popleft()
        for neighbor in adjacency[node]:
            if neighbor not in seen:
                seen.add(neighbor)
                queue.append(neighbor)
    return seen == set(nodes)


def _matrices(nodes: tuple[int, ...], edges: list[tuple[int, int]]):
    index = {node: i for i, node in enumerate(nodes)}
    a = np.zeros((len(nodes), len(nodes)))
    for i, j in edges:
        a[index[i], index[j]] = a[index[j], index[i]] = 1.0
    laplacian = np.diag(a.sum(axis=1)) - a
    degree = a.sum(axis=1)
    classical = -np.eye(len(nodes))
    for i, deg in enumerate(degree):
        if deg > 0:
            classical[i, :] = a[i, :] / deg
            classical[i, i] -= 1.0
    return index, laplacian, classical


def _probabilities(nodes, edges, t):
    index, laplacian, classical = _matrices(nodes, edges)
    source = index[SOURCE]
    pocket = index[POCKET]
    quantum = abs(expm(-1j * laplacian * t)[pocket, source]) ** 2
    random_walk = np.real(expm(classical.T * t)[pocket, source])
    return float(quantum), float(random_walk)


def audit(graph_path: Path = GRAPH_PATH):
    graph = json.loads(graph_path.read_text(encoding="utf-8"))
    all_edges = sorted(tuple(map(int, edge)) for edge in graph["edges"])
    other_nodes = sorted(node for node in graph["node_map"] if int(node) not in (SOURCE, POCKET))

    cases = []
    slices = set()
    for extra in itertools.combinations(other_nodes, 2):
        nodes = tuple(sorted((SOURCE, int(extra[0]), int(extra[1]), POCKET)))
        edges = [edge for edge in all_edges if edge[0] in nodes and edge[1] in nodes]
        if not _is_connected(nodes, edges):
            continue
        slices.add(nodes)
        for deleted in edges:
            altered = [edge for edge in edges if edge != deleted]
            if not _is_connected(nodes, altered):
                continue
            for t in TIMES:
                q0, c0 = _probabilities(nodes, edges, t)
                q1, c1 = _probabilities(nodes, altered, t)
                cases.append(
                    {
                        "nodes": list(nodes),
                        "deleted_edge": list(deleted),
                        "time": t,
                        "recorded_quantum": q0,
                        "altered_quantum": q1,
                        "recorded_classical": c0,
                        "altered_classical": c1,
                        "delta_quantum": q1 - q0,
                        "delta_classical": c1 - c0,
                        "divergence": (q1 - q0) - (c1 - c0),
                    }
                )

    by_time = {}
    for t in TIMES:
        subset = [case for case in cases if case["time"] == t]
        selected = next(
            (
                case
                for case in subset
                if case["nodes"] == SELECTED_NODES and case["deleted_edge"] == SELECTED_DELETED_EDGE
            ),
            None,
        )
        by_time[str(t)] = {
            "cases": len(subset),
            "quantum_increased": sum(case["delta_quantum"] > SIGN_EPSILON for case in subset),
            "classical_decreased": sum(case["delta_classical"] < -SIGN_EPSILON for case in subset),
            "quantum_up_classical_down": sum(
                case["delta_quantum"] > SIGN_EPSILON and case["delta_classical"] < -SIGN_EPSILON
                for case in subset
            ),
            "selected_case": selected,
            "top_divergence": sorted(subset, key=lambda case: case["divergence"], reverse=True)[:3],
        }

    return {
        "schema_version": 1,
        "generated_by": "tools/qollab_selection_audit.py",
        "graph": str(graph_path.relative_to(REPO_ROOT)),
        "source_node": SOURCE,
        "readout_node": POCKET,
        "times": TIMES,
        "connected_four_node_slices": sorted(list(nodes) for nodes in slices),
        "deletion_controlled_four_node_slices": sorted(
            list(nodes) for nodes in {tuple(case["nodes"]) for case in cases}
        ),
        "case_count_per_time": len(cases) // len(TIMES),
        "selected_case_key": {
            "nodes": SELECTED_NODES,
            "deleted_edge": SELECTED_DELETED_EDGE,
        },
        "by_time": by_time,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, help="Write deterministic JSON output")
    args = parser.parse_args()
    result = json.dumps(audit(), indent=2, sort_keys=True) + "\n"
    if args.out:
        args.out.write_text(result, encoding="utf-8")
    else:
        print(result, end="")


if __name__ == "__main__":
    main()
