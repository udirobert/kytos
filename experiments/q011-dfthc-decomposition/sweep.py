"""dfthcsos cost landscape around the shipped factorization (q011).

Uses the competition verifier's own cost model (verifier_costs_prepare.py, a
byte copy of comp/verifiers/dfthcsos/scoreinfra/costs_prepare.py) so the
arithmetic is the scorer's, not ours.

S = lambda_eff * T_total * Q_total, with Q_total =
    outer_persistent + inner_persistent + J*brot + max(outer_temp, inner_temp, ang_temp)

Measured on the shipped artifact (official verifier, q011): Q=405, T=13,214,
lambda_eff=46.918, inner_temp=287 (71% of Q_total), ANGLE circuits 82 temp /
6,714 Toffolis, J=5, brot=7. Inverting the model on those numbers returns a
unique (R, B, C) = (46, 127, 9) at N=76, chi=10, beta=7.

Run: uv run --no-project --with numpy python sweep.py
"""

import importlib.machinery
import importlib.util
import sys
from pathlib import Path

# Vendored byte-identical copy of the competition verifier's costs_prepare.py.
# The ".vendor" suffix keeps it off the lint path: it is evidence, not our source.
_VENDOR = Path(__file__).with_name("verifier_costs_prepare.py.vendor")
_loader = importlib.machinery.SourceFileLoader("cp", str(_VENDOR))
_spec = importlib.util.spec_from_loader("cp", _loader)
cp = importlib.util.module_from_spec(_spec)
sys.modules["cp"] = cp
_spec.loader.exec_module(cp)

N, CHI, BETA = 76, 10, 7
J = 5  # batch_size, from the shipped circuits
ANG_TEMP, ANG_TOF = 82, 6714  # measured ANGLE-circuit terms
Q0, T0 = 405, 13214
G0 = 33.148  # plateau geomean (q009)
R, C = 46, 9


def costs(B: int, R: int = R, C: int = C, beta: int = BETA, J: int = J) -> dict:
    m = cp.SpinFreeData_V1(R=R, B=B, C=C, N=N, chi=CHI, beta=beta, optimize_qubits=True)
    o = m.outer_state_prep_qubit_cost()
    i = m.inner_state_prep_qubit_cost()
    q = o["persistent"] + i["persistent"] + J * beta + max(o["temporary"], i["temporary"], ANG_TEMP)
    t = ANG_TOF + m.outer_state_prep() + m.inner_state_prep() + m.givens_rotations()
    return {"B": B, "inner_temp": i["temporary"], "Q_total": q, "T_total": t}


if __name__ == "__main__":
    print(f"{'B':>5} {'inner_t':>8} {'Q_tot':>6} {'T_tot':>7} {'S/S0':>7} {'dG':>7}")
    for B in (63, 79, 95, 111, 127, 143, 159, 191, 255):
        c = costs(B)
        s = (c["T_total"] / T0) * (c["Q_total"] / Q0)  # lambda_eff held fixed
        print(
            f"{B:5d} {c['inner_temp']:8d} {c['Q_total']:6d} {c['T_total']:7d} "
            f"{s:7.3f} {G0 * ((1 / s) ** (1 / 3) - 1):+7.3f}"
        )
    print("\nlambda_eff and the 20 mHa Frobenius bound are NOT modelled here;")
    print("they are the gate on every row above, and only the verifier decides them.")
