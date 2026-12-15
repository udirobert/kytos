"""Post-submission source-conditioning panel for the Kytos KRAS slice.

Separate exploratory variant, not submitted v1.0. Eight independent two-qubit
Laplacian evolutions are packed into one 16-qubit job: the recorded and
edge-removed graphs, each initialized from all four basis states and measured
at the pocket basis state at t=2.0. The Qollab runtime pre-creates `backend`
and auto-calls main().
"""

import numpy as np
from scipy.linalg import expm

TIME = 2.0
RECORDED_EDGES = [(0, 1), (0, 2), (1, 2), (2, 3)]
ALTERED_EDGES = [(0, 1), (1, 2), (2, 3)]
SOURCES = [0, 1, 2, 3]
SITE = 3  # 2-qubit basis index '11' within each pair
CASES = [("recorded", RECORDED_EDGES, source) for source in SOURCES] + [
    ("altered", ALTERED_EDGES, source) for source in SOURCES
]


def adjacency(edges, n=4):
    a = np.zeros((n, n))
    for i, j in edges:
        a[i, j] = a[j, i] = 1.0
    return a


def laplacian(edges):
    a = adjacency(edges)
    return np.diag(a.sum(axis=1)) - a


def classical_site_probability(edges, source, t):
    a = adjacency(edges)
    q = np.diag(1.0 / a.sum(axis=1)) @ a - np.eye(4)
    return float(np.real(expm(q.T * t)[SITE, source]))


def ideal_site_probability(edges, source, t):
    u = expm(-1j * laplacian(edges) * t)
    return float(abs(u[SITE, source]) ** 2)


def build_circuit():
    from qiskit import QuantumCircuit
    from qiskit.circuit.library import HamiltonianGate

    n = 2 * len(CASES)
    qc = QuantumCircuit(n, n)
    for case_index, (_, edges, source) in enumerate(CASES):
        q0, q1 = 2 * case_index, 2 * case_index + 1
        if source & 0b01:
            qc.x(q0)
        if source & 0b10:
            qc.x(q1)
        qc.append(HamiltonianGate(laplacian(edges), TIME), [q0, q1])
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


def main(shots: int = 2048):
    from qiskit import transpile

    backend = globals()["backend"]
    qc = transpile(build_circuit(), backend, optimization_level=1)
    counts = backend.run(qc, shots=shots).result().get_counts()
    measured = site_marginals(counts, shots)

    print(
        "Post-submission source-conditioning panel on the disclosed induced "
        "4-supernode KRAS slice. Recorded edges: "
        f"{RECORDED_EDGES}; altered removes (0,2): {ALTERED_EDGES}; "
        f"readout node {SITE}; t={TIME}."
    )
    print(
        f"One {2 * len(CASES)}-qubit job carries eight independent two-qubit "
        f"evolutions; {shots} shots. Classical values are exact references."
    )
    print()
    print(" graph     source | measured  exact-q  classical | q - classical")
    print("----------------------------------------------------------------")
    for i, (graph, edges, source) in enumerate(CASES):
        exact = ideal_site_probability(edges, source, TIME)
        classical = classical_site_probability(edges, source, TIME)
        print(
            f" {graph:<8} {source:>6} | {measured[i]:>8.5f} "
            f"{exact:>8.5f} {classical:>9.5f} | {exact - classical:>+.5f}"
        )
    print()
    print(
        "Caveats: eight disjoint four-node experiments in one 16-qubit job, "
        "not a 16-node graph or a scaling claim. The source basis index is "
        "encoded with X gates before evolution. This probes whether the "
        "showcased response is source-conditioned, but remains an "
        "illustrative selected slice, not biological validation or quantum "
        "advantage."
    )
    return measured
