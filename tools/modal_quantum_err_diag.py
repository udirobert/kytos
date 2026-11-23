"""q007 — invsqrt precision-frontier diagnostic (why round 2 produced 8/8 MODEL_FAIL).

Round 2 (`q004-search-v3`) recorded only `status: MODEL_FAIL` for all eight
candidates: no score, no error ratio, no circuit. This run makes the rejection
auditable and answers the question the receipt could not: *is there any
precision-bits configuration left that is both feasible and cheaper than the
Round 1 champion?*

For every configuration we evaluate the reference circuit's own fixed-point
model (`nr.relative_error`) over the FULL domain `x in [1, 3*(2**n_p-2)**2]`
(3,133,452 points) — the same domain the verifier checks, not a sample.

  err_ratio = max_x |model(x) - 1/sqrt(x)| * sqrt(x) / 2**-24

The verifier demands err_ratio < 1.0 at every x, so err_ratio >= 1.0 is a
guaranteed rejection. Round 1 also showed the model is *optimistic*: the
sb=27/pb=27/rb=28 candidate modelled at 0.826 but failed full verification, so
the practical feasible boundary sits near 0.93 (the champion's real worst ratio).

Outputs a JSON receipt to /quantum-vol/runs/err_diag/ and returns it.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import modal

APP_NAME = "kytos-quantum-err-diag"
VOLUME_NAME = "kytos-quantum"
MOUNT_PATH = "/quantum-vol"

quantum_vol = modal.Volume.from_name(VOLUME_NAME)

quantum_image = modal.Image.debian_slim(python_version="3.12").pip_install(
    "kickmix", "numpy", "scipy"
)

app = modal.App(APP_NAME)

# Round 2 candidates exactly as run in q004 (db, cb, sb, pb, rb, label).
ROUND2 = [
    (12, 17, 28, 27, 27, "champ_rb27"),
    (12, 17, 27, 27, 29, "sb27_pb27_rb29"),
    (12, 17, 27, 28, 28, "sb27_rb28"),
    (11, 17, 28, 27, 28, "db11_champ"),
    (12, 17, 28, 26, 28, "pb26"),
    (12, 17, 27, 27, 27, "sb27_pb27_rb27_db12"),
    (12, 17, 27, 26, 29, "sb27_pb26_rb29"),
    (14, 17, 27, 27, 29, "sb27_pb27_rb29_db14"),
]
R1_CHAMPION = (12, 17, 28, 27, 28, "r1_champion")
REFERENCE = (14, 17, 28, 28, 29, "paper_reference")


@app.function(
    image=quantum_image,
    volumes={MOUNT_PATH: quantum_vol},
    cpu=4.0,
    memory=16384,
    timeout=3600,
)
def run_diag(n_p: int = 10, grid: bool = True) -> dict:
    comp_dir = Path(MOUNT_PATH) / "comp"
    sys.path.insert(0, str(comp_dir / "verifiers/invsqrt"))
    import numpy as np

    import nr_reference_circuit as nr

    max_x = 3 * (2**n_p - 2) ** 2
    xs = np.arange(1, max_x + 1, dtype=np.int64)
    tol = 2.0**-24
    print(f"n_p={n_p} domain x in [1, {max_x}] ({max_x} points)", flush=True)

    def model(db, cb, sb, pb, rb) -> dict:
        prec = nr.Precision(
            delta_bits=db, coef_bits=cb, square_bits=sb, product_bits=pb, result_bits=rb
        )
        try:
            err = nr.relative_error(n_p, prec, xs)
        except ValueError as exc:
            # fixed_point_model refuses widths that would wrap in the circuit.
            return {
                "delta_bits": db,
                "coef_bits": cb,
                "square_bits": sb,
                "product_bits": pb,
                "result_bits": rb,
                "err_ratio_max": float("inf"),
                "err_ratio_argmax_x": -1,
                "frac_domain_over_tol": 1.0,
                "n_over_tol": int(max_x),
                "median_ratio": float("inf"),
                "model_raises": str(exc)[:160],
            }
        ratio = err / tol
        return {
            "delta_bits": db,
            "coef_bits": cb,
            "square_bits": sb,
            "product_bits": pb,
            "result_bits": rb,
            "err_ratio_max": float(ratio.max()),
            "err_ratio_argmax_x": int(ratio.argmax() + 1),
            "frac_domain_over_tol": float((ratio >= 1.0).mean()),
            "n_over_tol": int((ratio >= 1.0).sum()),
            "median_ratio": float(np.median(ratio)),
        }

    # --- Part 1: re-adjudicate round 2 with numbers -------------------------
    print("=== round-2 candidates (full-domain model) ===", flush=True)
    rows = []
    for db, cb, sb, pb, rb, label in ROUND2 + [R1_CHAMPION, REFERENCE]:
        t0 = time.time()
        row = model(db, cb, sb, pb, rb)
        row["label"] = label
        row["feasible_model"] = row["err_ratio_max"] < 1.0
        row["sec"] = round(time.time() - t0, 1)
        rows.append(row)
        print(
            f"  {label:24s} sb{sb} pb{pb} rb{rb} db{db}: "
            f"err_ratio={row['err_ratio_max']:.4f} "
            f"({'FEASIBLE' if row['feasible_model'] else 'REJECT'}) "
            f"over-tol={row['frac_domain_over_tol'] * 100:.2f}% of domain "
            f"[{row['sec']}s]",
            flush=True,
        )

    # --- Part 2: is any cheaper feasible config left? ----------------------
    # Cheaper <=> fewer bits. Search the region below/around the champion.
    frontier = []
    if grid:
        print("=== precision frontier sweep (cheaper-than-champion region) ===", flush=True)
        for sb in (26, 27, 28):
            for pb in (25, 26, 27, 28):
                for rb in (26, 27, 28, 29):
                    for db in (12, 13):
                        row = model(db, 17, sb, pb, rb)
                        cheaper = (sb, pb + 2, rb) < (28, 27 + 2, 28)
                        row["label"] = f"sb{sb}_pb{pb}_rb{rb}_db{db}"
                        row["cheaper_than_champion_qubits"] = bool(
                            (sb, max(sb, pb + 2, rb + 1)) < (28, max(28, 29, 29))
                        )
                        row["cheaper_than_champion_toffoli"] = bool(cheaper)
                        frontier.append(row)
        feas = [r for r in frontier if r["err_ratio_max"] < 1.0]
        feas.sort(key=lambda r: r["err_ratio_max"])
        print(f"  {len(feas)}/{len(frontier)} swept configs feasible on the model", flush=True)
        for r in feas[:12]:
            print(
                f"    {r['label']:22s} err_ratio={r['err_ratio_max']:.4f} "
                f"qubit_saving={r['cheaper_than_champion_qubits']} "
                f"toffoli_saving={r['cheaper_than_champion_toffoli']}",
                flush=True,
            )

    result = {
        "run": "q007-invsqrt-error-frontier",
        "n_p": n_p,
        "domain_points": int(max_x),
        "tolerance": tol,
        "round2_readjudicated": rows,
        "round2_all_rejected": all(
            not r["feasible_model"] for r in rows if r["label"] in {c[5] for c in ROUND2}
        ),
        "frontier": frontier,
        "frontier_feasible_count": sum(1 for r in frontier if r["err_ratio_max"] < 1.0),
        "note": (
            "err_ratio >= 1.0 means the verifier is guaranteed to reject at that x. "
            "The model is optimistic vs the verifier: sb27_pb27_rb28 modelled 0.826 but "
            "failed full verification, so treat the practical boundary as ~0.92."
        ),
    }

    out_dir = Path(MOUNT_PATH) / "runs/err_diag"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"err_diag_{int(time.time())}.json"
    out.write_text(json.dumps(result, indent=2))
    quantum_vol.commit()
    print(f"\nwrote {out}", flush=True)
    return result


@app.local_entrypoint()
def main(n_p: int = 10, grid: bool = True):
    res = run_diag.remote(n_p=n_p, grid=grid)
    out = Path("experiments/q007-invsqrt-frontier")
    out.mkdir(parents=True, exist_ok=True)
    (out / "err_diag.json").write_text(json.dumps(res, indent=2))
    print("\n=== SUMMARY ===")
    print("round2 all rejected:", res["round2_all_rejected"])
    print(
        "feasible configs on frontier:", res["frontier_feasible_count"], "/", len(res["frontier"])
    )
    print(f"saved {out}/err_diag.json")
