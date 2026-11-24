"""Where the next unit of VQCC score lives: qubits or gates?

Reproduces the q010 numbers from q009's measured artifacts. Run: python3 sensitivity.py
"""

BASE = {"invsqrt": 2072622.8942662303, "dqi": 24439468646478.105, "dfthcsos": 3355599588.3155365}
PUBLIC = {"invsqrt": 60927.5774, "dqi": 3.050416470113978e11, "dfthcsos": 251089563.8731}

T_DQI, Q_DQI = 316131.2216, 900  # S = R Q^2 T
Q_INV, C_INV = 37, 1646.6913  # S = Q x C
T_DF, Q_DF = 13214.0, 405  # S = lambda_eff T_tot Q_tot

ratios = {k: BASE[k] / PUBLIC[k] for k in BASE}
G = (ratios["invsqrt"] * ratios["dqi"] * ratios["dfthcsos"]) ** (1 / 3)

rows = [
    ("dqi", "Toffoli per shot", G / 3 / T_DQI, None),
    ("dqi", "qubit", G / 3 * 2 / Q_DQI, 2 * T_DQI / Q_DQI),
    ("invsqrt", "Toffoli-equivalent", G / 3 / C_INV, None),
    ("invsqrt", "qubit", G / 3 / Q_INV, C_INV / Q_INV),
    ("dfthcsos", "Toffoli", G / 3 / T_DF, None),
    ("dfthcsos", "qubit", G / 3 / Q_DF, T_DF / Q_DF),
]

if __name__ == "__main__":
    print(f"geomean {G:.3f}  " + "  ".join(f"{k} {v:.2f}x" for k, v in ratios.items()))
    for task, unit, val, equiv in rows:
        tail = f"   <-> {equiv:.0f} Toffolis" if equiv else ""
        print(f"  {task:9s} -1 {unit:18s}: {val:+.3e}{tail}")
    print("  field's gate rewrite                            : +3.5e-05")
    print(f"  one invsqrt qubit / one gate rewrite            : {G / 3 / Q_INV / 3.5e-05:.0f}x")
