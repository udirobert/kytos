"""Post-submission measured time sweep for the Kytos KRAS graph slice.

This is a separate exploratory variant of qollab/main.py, not the submitted
v1.0 experiment. It packs ten independent two-qubit Laplacian evolutions into
one 20-qubit circuit so every fixed time is measured in a single Qollab job:

  recorded graph at t = 0.5, 1.0, 1.5, 2.0, 3.0 -> qubit pairs 0-9
  altered graph at the same five times          -> qubit pairs 10-19

The 20-qubit width is parallel experimental capacity, not a 20-node protein
graph. Each pair still encodes the same disclosed four-supernode KRAS slice.
The Qollab runtime pre-creates `backend` and auto-calls main().
"""

import numpy as np
from scipy.linalg import expm

TIMES = [0.5, 1.0, 1.5, 2.0, 3.0]
RECORDED_EDGES = [(0, 1), (0, 2), (1, 2), (2, 3)]
ALTERED_EDGES = [(0, 1), (1, 2), (2, 3)]
SOURCE = 0
SITE = 3  # 2-qubit basis index '11' within each pair
CASES = [("recorded", RECORDED_EDGES, t) for t in TIMES] + [
    ("altered", ALTERED_EDGES, t) for t in TIMES
]


def adjacency(edges, n=4):
    a = np.zeros((n, n))
    for i, j in edges:
        a[i, j] = a[j, i] = 1.0
    return a


def laplacian(edges):
    a = adjacency(edges)
    return np.diag(a.sum(axis=1)) - a


def classical_site_probability(edges, t):
    a = adjacency(edges)
    q = np.diag(1.0 / a.sum(axis=1)) @ a - np.eye(4)
    return float(np.real(expm(q.T * t)[SITE, SOURCE]))


def ideal_site_probability(edges, t):
    u = expm(-1j * laplacian(edges) * t)
    return float(abs(u[SITE, SOURCE]) ** 2)


def build_circuit():
    from qiskit import QuantumCircuit
    from qiskit.circuit.library import HamiltonianGate

    n = 2 * len(CASES)
    qc = QuantumCircuit(n, n)
    for case_index, (_, edges, t) in enumerate(CASES):
        q0, q1 = 2 * case_index, 2 * case_index + 1
        qc.append(HamiltonianGate(laplacian(edges), t), [q0, q1])
    qc.measure(list(range(n)), list(range(n)))
    return qc


def site_marginals(counts, shots):
    totals = [0] * len(CASES)
    for bitstr, n in counts.items():
        val = int(bitstr.replace(" ", ""), 2)
        for case_index in range(len(CASES)):
            if ((val >> (2 * case_index)) & 0b11) == 0b11:
                totals[case_index] += n
    return [total / shots for total in totals]


def _case_row(case_index, measured):
    graph, edges, t = CASES[case_index]
    return (
        graph,
        t,
        measured[case_index],
        ideal_site_probability(edges, t),
        classical_site_probability(edges, t),
    )


def main(shots: int = 2048):
    from qiskit import transpile

    backend = globals()["backend"]
    qc = transpile(build_circuit(), backend, optimization_level=1)
    counts = backend.run(qc, shots=shots).result().get_counts()
    measured = site_marginals(counts, shots)

    print(
        "Post-submission exploratory sweep on the disclosed induced "
        "4-supernode slice of the 20-node KRAS G12C contact core "
        "(c008 metrics/graphs/kras_core.json). Recorded edges: "
        f"{RECORDED_EDGES}; altered removes (0,2): {ALTERED_EDGES}."
    )
    print(
        "Measured table: ten independent two-qubit Laplacian CTQWs in one "
        f"{2 * len(CASES)}-qubit job; {shots} shots. Classical values are "
        "exact CTRW references (Q = D^-1 A - I), not measurements."
    )
    print()
    print(" graph     t | measured  exact-q  classical | q - classical")
    print("-----------------------------------------------------------")
    rows = [_case_row(i, measured) for i in range(len(CASES))]
    for graph, t, meas, exact, classical in rows:
        print(
            f" {graph:<8} {t:>3.1f} | {meas:>8.5f} {exact:>8.5f} "
            f"{classical:>9.5f} | {meas - classical:>+.5f}"
        )

    rec_t2 = measured[TIMES.index(2.0)]
    alt_t2 = measured[len(TIMES) + TIMES.index(2.0)]
    print()
    print(
        f"t=2.0 check: recorded {rec_t2:.5f}, altered {alt_t2:.5f}; "
        "the observed sign is altered > recorded."
        if alt_t2 > rec_t2
        else f"t=2.0 check: recorded {rec_t2:.5f}, altered {alt_t2:.5f}."
    )
    print(
        "Caveats: this 20-qubit job is ten disjoint four-node experiments, "
        "not a 20-node graph or a scaling claim. The slice, readout and "
        "fixed times were selected for illustration; this is not blind "
        "allosteric-site recovery, biological validation, or a claim of "
        "quantum advantage."
    )
    return measured
