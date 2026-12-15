"""Post-submission all-edge-deletion panel for the Kytos KRAS slice.

Separate exploratory variant, not submitted v1.0. Five independent two-qubit
Laplacian evolutions are packed into one 10-qubit job: the recorded graph and
one variant for each single-edge deletion at t=2.0. The Qollab runtime
pre-creates `backend` and auto-calls main().
"""

import numpy as np
from scipy.linalg import expm

TIME = 2.0
RECORDED_EDGES = [(0, 1), (0, 2), (1, 2), (2, 3)]
DELETIONS = [None, (0, 1), (0, 2), (1, 2), (2, 3)]
SOURCE = 0
SITE = 3  # 2-qubit basis index '11' within each pair
CASES = [("recorded" if deleted is None else f"delete{deleted}", deleted) for deleted in DELETIONS]


def adjacency(edges, n=4):
    a = np.zeros((n, n))
    for i, j in edges:
        a[i, j] = a[j, i] = 1.0
    return a


def case_edges(deleted):
    return [edge for edge in RECORDED_EDGES if edge != deleted]


def laplacian(edges):
    a = adjacency(edges)
    return np.diag(a.sum(axis=1)) - a


def classical_site_probability(edges, t):
    a = adjacency(edges)
    degree = a.sum(axis=1)
    q = -np.eye(4)
    for i, deg in enumerate(degree):
        if deg > 0:
            q[i, :] = a[i, :] / deg
            q[i, i] -= 1.0
    return float(np.real(expm(q.T * t)[SITE, SOURCE]))


def ideal_site_probability(edges, t):
    u = expm(-1j * laplacian(edges) * t)
    return float(abs(u[SITE, SOURCE]) ** 2)


def build_circuit():
    from qiskit import QuantumCircuit
    from qiskit.circuit.library import HamiltonianGate

    n = 2 * len(CASES)
    qc = QuantumCircuit(n, n)
    for case_index, (_, deleted) in enumerate(CASES):
        q0, q1 = 2 * case_index, 2 * case_index + 1
        qc.append(HamiltonianGate(laplacian(case_edges(deleted)), TIME), [q0, q1])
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
    reference_q = ideal_site_probability(RECORDED_EDGES, TIME)
    reference_c = classical_site_probability(RECORDED_EDGES, TIME)

    print(
        "Post-submission edge-deletion panel on the disclosed induced "
        "4-supernode KRAS slice. Recorded edges: "
        f"{RECORDED_EDGES}; source {SOURCE}; readout {SITE}; t={TIME}."
    )
    print(
        f"One {2 * len(CASES)}-qubit job carries five independent two-qubit "
        f"evolutions; {shots} shots. Classical values are exact references."
    )
    print()
    print(" control      | measured  exact-q  classical | delta-q  delta-c")
    print("---------------------------------------------------------------")
    for i, (label, deleted) in enumerate(CASES):
        edges = case_edges(deleted)
        exact = ideal_site_probability(edges, TIME)
        classical = classical_site_probability(edges, TIME)
        print(
            f" {label:<12} | {measured[i]:>8.5f} {exact:>8.5f} "
            f"{classical:>9.5f} | {measured[i] - reference_q:>+.5f} "
            f"{classical - reference_c:>+.5f}"
        )
    print()
    print(
        "Caveats: five disjoint four-node controls in one 10-qubit job, not "
        "a 10-node graph or a scaling claim. Deleting (2,3) disconnects the "
        "readout node; its classical value is the zero-probability reference "
        "under an explicit zero-degree convention. Exploratory panel only: "
        "not blind site recovery, biological validation, or quantum advantage."
    )
    return measured
