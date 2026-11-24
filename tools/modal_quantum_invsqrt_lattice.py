"""q022 — search the invsqrt precision lattice for a lower Q*C than the champion.

The platform's reference generator (`invsqrt/nr_reference_circuit.py`) carries a
*classical* fixed-point model of its own arithmetic, so a precision schedule can be
scored for accuracy in numpy, without building a circuit: normalize -> cubic
initial guess via Horner -> one Newton-Raphson step -> unary-controlled
de-normalize -> one Z_POW per phase bit.

Score is Q * C with C = Toffolis + T/4, and both come from the same schedule, so
this is a genuine 2-D search rather than a single knob:

    delta_bits   Horner multiplier width   -> gates
    coef_bits    coefficients and y0       -> qubits + gates
    square_bits  y0^2                      -> qubits
    product_bits M y0^2                    -> qubits + gates
    result_bits  p = y0(3 - M y0^2)        -> qubits + gates

The reference defaults give 2.84e-8 worst relative error (2^-24 = 5.96e-8), i.e.
one bit of margin left on the table. The champion we ship is 60,927.58 (37
qubits, C = 1,646.69). Anything this family reaches below that is a candidate;
the 30-qubit breakeven is C <= 2,031.95.

For each schedule the run records the model's worst relative error over the full
3,133,452-point domain and the built circuit's exact qubit and Toffoli counts.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import modal

APP_NAME = "kytos-quantum-invsqrt-lattice"
VOLUME_NAME = "kytos-quantum"
MOUNT_PATH = "/quantum-vol"

quantum_vol = modal.Volume.from_name(VOLUME_NAME)

quantum_image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("build-essential")
    .pip_install("kickmix", "numpy", "scipy")
)

app = modal.App(APP_NAME)

CHAMPION = 60927.57739905387


@app.function(
    image=quantum_image,
    volumes={MOUNT_PATH: quantum_vol},
    cpu=8.0,
    memory=32768,
    timeout=10800,
)
def lattice(max_builds: int = 40) -> dict:
    import numpy as np

    comp = Path(MOUNT_PATH) / "comp"
    sys.path.insert(0, str(comp / "verifiers"))
    sys.path.insert(0, str(comp / "verifiers/invsqrt"))
    from invsqrt import nr_reference_circuit as NR  # type: ignore[import-not-found]

    n_p = 10
    xs = np.arange(1, 3 * (2**n_p - 2) ** 2 + 1, dtype=np.int64)
    out: dict = {"n_x": int(xs.size), "champion": CHAMPION, "rows": [], "errors": []}

    # one-at-a-time scan around the tuned defaults, then the cheaper corners
    base = dict(delta_bits=14, coef_bits=17, square_bits=28, product_bits=28, result_bits=29)
    scheds = [dict(base)]
    for name, vals in (
        ("coef_bits", (15, 16, 18)),
        ("square_bits", (26, 27, 29)),
        ("product_bits", (26, 27, 29)),
        ("result_bits", (27, 28, 30)),
        ("delta_bits", (12, 13, 15)),
    ):
        for v in vals:
            s = dict(base)
            s[name] = v
            scheds.append(s)
    # corners that save the most qubits
    for s in (
        dict(base, coef_bits=16, square_bits=27, product_bits=27, result_bits=28),
        dict(base, coef_bits=16, square_bits=26, product_bits=26, result_bits=27),
        dict(base, coef_bits=15, square_bits=26, product_bits=26, result_bits=27, delta_bits=13),
        dict(base, coef_bits=17, square_bits=26, product_bits=26, result_bits=28, delta_bits=13),
        dict(base, coef_bits=18, square_bits=29, product_bits=29, result_bits=30),
    ):
        scheds.append(s)

    built = 0
    for s in scheds:
        rec = dict(s)
        try:
            prec = NR.Precision(**s)
            err = NR.relative_error(n_p, prec, xs)
            rec["worst_rel_err"] = float(np.max(np.abs(err)))
            rec["err_over_tol"] = rec["worst_rel_err"] / (2.0**-24)
        except Exception as exc:  # noqa: BLE001
            rec["model_error"] = f"{type(exc).__name__}: {exc}"[:160]
            out["rows"].append(rec)
            continue

        if built < max_builds and rec.get("err_over_tol", 9e9) <= 1.0:
            try:
                t0 = time.time()
                circuit = NR.build_nr_circuit(n_p, prec=prec)
                st = circuit.operation_statistics()
                q = int(circuit.num_qubits)
                tof = int(st.num_toffoli_like)
                tl = int(st.num_t_like)
                rec.update(
                    {
                        "qubits": q,
                        "toffoli": tof,
                        "t_like": tl,
                        "static_cost": q * (tof + tl / 4.0),
                        "build_sec": round(time.time() - t0, 1),
                    }
                )
                rec["beats_champion"] = rec["static_cost"] < CHAMPION
                built += 1
            except Exception as exc:  # noqa: BLE001
                rec["build_error"] = f"{type(exc).__name__}: {exc}"[:160]
        out["rows"].append(rec)
        print(
            f"{s} err/tol={rec.get('err_over_tol'):.3f} "
            f"Q={rec.get('qubits')} T={rec.get('toffoli')} "
            f"cost={rec.get('static_cost')}",
            flush=True,
        )
    quantum_vol.commit()
    return out


@app.local_entrypoint()
def main():
    res = lattice.remote()
    out = Path("experiments/q022-invsqrt-lattice")
    out.mkdir(parents=True, exist_ok=True)
    (out / "lattice.json").write_text(json.dumps(res, indent=2))
    print(f"domain {res['n_x']:,} values, champion Q*C = {res['champion']:,.2f}")
    rows = [r for r in res["rows"] if "static_cost" in r]
    rows.sort(key=lambda r: r["static_cost"])
    print(f"\n{len(rows)} schedules built")
    print(
        f"{'delta':>6}{'coef':>6}{'sq':>5}{'prod':>6}{'res':>5} {'err/tol':>9} "
        f"{'Q':>4}{'T':>7}{'Q*C':>12}  beat?"
    )
    for r in rows:
        print(
            f"{r['delta_bits']:>6}{r['coef_bits']:>6}{r['square_bits']:>5}"
            f"{r['product_bits']:>6}{r['result_bits']:>5} {r['err_over_tol']:>9.3f} "
            f"{r['qubits']:>4}{r['toffoli']:>7}{r['static_cost']:>12,.0f}  "
            f"{'YES' if r['beats_champion'] else '-'}"
        )
    bad = [r for r in res["rows"] if r.get("err_over_tol", 0) > 1.0]
    print(f"\n{len(bad)} schedules fail accuracy; cheapest failures:")
    for r in sorted(bad, key=lambda r: r["err_over_tol"])[:6]:
        print(
            f"   err/tol={r['err_over_tol']:.2f} delta={r['delta_bits']} "
            f"coef={r['coef_bits']} sq={r['square_bits']} "
            f"prod={r['product_bits']} res={r['result_bits']}"
        )
