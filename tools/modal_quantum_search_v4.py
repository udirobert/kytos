"""Round 3 invsqrt search — candidates released by q007's full-domain frontier.

Why these: q007 re-adjudicated all eight round-2 candidates over the full
3,133,452-point domain and every one exceeded the verifier tolerance
(err_ratio 1.06-2.37), so round 2 could not have produced a circuit. The same
sweep found that the round-1/round-2 assumption "square_bits=27 is infeasible"
was really "square_bits=27 *at delta_bits=12* is infeasible": raising delta_bits
to 13 buys enough accuracy to make square_bits=27 feasible (err_ratio 0.79-0.88),
and delta_bits costs Toffolis while square_bits costs a qubit.

Candidates (db, cb, sb, pb, rb, label) with the q007 full-domain err_ratio:

    (13, 17, 27, 28, 28, "sb27_db13")            0.7888
    (13, 17, 27, 28, 29, "sb27_rb29_db13")       0.8824
    (12, 17, 27, 28, 29, "sb27_rb29_db12")       0.9684  <- marginal, smoke only
    (13, 17, 28, 27, 29, "champ_rb29_db13")      0.8385
    (13, 17, 28, 28, 28, "db13_rb28_ctrl")       0.7324  <- control, not cheaper

Every candidate is re-checked against the full-domain model here (not a sample),
then built, smoke-verified (--max-x 65536), and full-verified only if the smoke
score beats the round-1 champion (1,941,280.56). Champion cost for reference:
Q=256, T=7327, toffoli_equivalent 7583.13, woe 0.9251.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
import time
from pathlib import Path

import modal

APP_NAME = "kytos-quantum-search-v4"
VOLUME_NAME = "kytos-quantum"
MOUNT_PATH = "/quantum-vol"

quantum_vol = modal.Volume.from_name(VOLUME_NAME)

quantum_image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("git", "curl", "build-essential")
    .pip_install("kickmix", "numpy", "scipy")
)

app = modal.App(APP_NAME)

R1_CHAMPION_SCORE = 1941280.5598621224

CANDIDATES = [
    (13, 17, 27, 28, 28, "sb27_db13"),
    (13, 17, 27, 28, 29, "sb27_rb29_db13"),
    (12, 17, 27, 28, 29, "sb27_rb29_db12"),
    (13, 17, 28, 27, 29, "champ_rb29_db13"),
    (13, 17, 28, 28, 28, "db13_rb28_ctrl"),
]


@app.function(
    image=quantum_image,
    volumes={MOUNT_PATH: quantum_vol},
    cpu=8.0,
    memory=32768,
    timeout=86400,
)
def run_search_v4(n_p: int = 10) -> dict:
    comp_dir = Path(MOUNT_PATH) / "comp"
    cands_dir = Path(MOUNT_PATH) / "candidates"
    runs_dir = Path(MOUNT_PATH) / "runs/search_v4"
    cands_dir.mkdir(parents=True, exist_ok=True)
    runs_dir.mkdir(parents=True, exist_ok=True)

    invsqrt_verifier = comp_dir / "verifiers/invsqrt/verify_submission_invsqrt.py"

    history = []
    best = R1_CHAMPION_SCORE
    champion = None

    for i, (db, cb, sb, pb, rb, label) in enumerate(CANDIDATES, 1):
        print(
            f"\n--- [{i}/{len(CANDIDATES)}] {label} (db{db} cb{cb} sb{sb} pb{pb} rb{rb}) ---",
            flush=True,
        )
        cand_file = cands_dir / f"v4_{label}_np{n_p}.kmb"

        nr_dir = str(comp_dir / "verifiers/invsqrt")
        patch = f"""
import sys
sys.path.insert(0, {nr_dir!r})
import nr_reference_circuit as nr
import numpy as np

prec = nr.Precision(delta_bits={db}, coef_bits={cb}, square_bits={sb},
                    product_bits={pb}, result_bits={rb})
n_p = {n_p}
max_x = 3 * (2**n_p - 2)**2
err = nr.relative_error(n_p, prec, np.arange(1, max_x + 1))
ratio = err.max() / 2**-24
print(f'MODEL err_ratio={{ratio:.4f}} at x={{err.argmax()+1}}', flush=True)
if ratio >= 1.0:
    print('PRE_FILTER_FAIL', flush=True)
    sys.exit(0)
circuit = nr.build_nr_circuit(n_p, prec=prec)
circuit.to_file({str(cand_file)!r}, format='kmb')
stats = circuit.operation_statistics()
print(f'BUILT {{stats.num_toffoli_like}} Toffolis, {{circuit.num_qubits}} qubits', flush=True)
"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as tf:
            tf.write(patch)
            path = tf.name

        gen = subprocess.run(["python3", path], capture_output=True, text=True, timeout=1800)
        out = (gen.stdout + gen.stderr).strip()
        print("  " + out.replace("\n", "\n  "), flush=True)
        if gen.returncode != 0 or "PRE_FILTER_FAIL" in out or not cand_file.exists():
            history.append(
                {"i": i, "label": label, "status": "PRE_FILTER_REJECT", "model_out": out[-300:]}
            )
            continue

        res = subprocess.run(
            ["python3", str(invsqrt_verifier), "--max-x", "65536", str(cand_file)],
            capture_output=True,
            text=True,
            timeout=1800,
        )
        try:
            smoke = json.loads(res.stdout)
        except Exception:
            smoke = {"status": "NO_JSON", "raw": (res.stdout + res.stderr)[-300:]}

        if smoke.get("status") != "PASS":
            print(f"  SMOKE FAIL: {smoke.get('error', smoke.get('status'))}", flush=True)
            history.append({"i": i, "label": label, "status": "SMOKE_FAIL", "smoke": smoke})
            cand_file.unlink(missing_ok=True)
            continue

        s_score = smoke["score"]
        print(
            f"  SMOKE PASS score={s_score:.2f} Q={smoke.get('num_qubits')} "
            f"T={smoke.get('toffoli_count')} woe={smoke.get('worst_error_over_tolerance')} "
            f"({(R1_CHAMPION_SCORE - s_score) / R1_CHAMPION_SCORE * 100:+.3f}% vs champ)",
            flush=True,
        )

        if s_score >= best:
            history.append(
                {
                    "i": i,
                    "label": label,
                    "status": "NO_IMPROVEMENT",
                    "smoke_score": s_score,
                    "num_qubits": smoke.get("num_qubits"),
                    "toffoli_count": smoke.get("toffoli_count"),
                }
            )
            cand_file.unlink(missing_ok=True)
            continue

        print("  full verification...", flush=True)
        t_full = time.time()
        res2 = subprocess.run(
            ["python3", str(invsqrt_verifier), str(cand_file)],
            capture_output=True,
            text=True,
            timeout=3600,
        )
        try:
            full = json.loads(res2.stdout)
        except Exception:
            full = {"status": "NO_JSON", "raw": (res2.stdout + res2.stderr)[-400:]}
        dt = time.time() - t_full

        if full.get("status") == "PASS":
            new = full["score"]
            print(
                f"  FULL PASS score={new:.2f} in {dt:.0f}s "
                f"({(R1_CHAMPION_SCORE - new) / R1_CHAMPION_SCORE * 100:+.3f}% vs champ)",
                flush=True,
            )
            history.append(
                {
                    "i": i,
                    "label": label,
                    "status": "FULL_PASS",
                    "score": new,
                    "gain_vs_r1_pct": round((R1_CHAMPION_SCORE - new) / R1_CHAMPION_SCORE * 100, 4),
                    "full_data": full,
                }
            )
            if new < best:
                best = new
                champion = {
                    "label": label,
                    "score": new,
                    "prec": [db, cb, sb, pb, rb],
                    "path": str(cands_dir / f"CHAMPION_v4_{label}_np{n_p}.kmb"),
                    "full_data": full,
                }
                cand_file.rename(cands_dir / f"CHAMPION_v4_{label}_np{n_p}.kmb")
        else:
            print(
                f"  FULL FAIL in {dt:.0f}s: {full.get('status')} {full.get('error', '')}",
                flush=True,
            )
            history.append(
                {
                    "i": i,
                    "label": label,
                    "status": "FULL_FAIL",
                    "smoke_score": s_score,
                    "full": full,
                }
            )
            cand_file.unlink(missing_ok=True)

        quantum_vol.commit()

    summary = {
        "round": 3,
        "baseline_score": 2072622.8942662303,
        "r1_champion_score": R1_CHAMPION_SCORE,
        "best_score": best,
        "improvement_vs_baseline_pct": round(
            (2072622.8942662303 - best) / 2072622.8942662303 * 100, 4
        ),
        "improvement_vs_r1_pct": round((R1_CHAMPION_SCORE - best) / R1_CHAMPION_SCORE * 100, 4),
        "champion": champion,
        "history": history,
    }
    out = runs_dir / f"search_v4_{int(time.time())}.json"
    out.write_text(json.dumps(summary, indent=2))
    quantum_vol.commit()
    print(f"\n=== ROUND 3 DONE best={best:.2f} ===\nwrote {out}", flush=True)
    return summary


@app.local_entrypoint()
def main(n_p: int = 10):
    res = run_search_v4.remote(n_p=n_p)
    out = Path("experiments/q008-search-v4")
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(res, indent=2))
    print("\n=== SUMMARY ===")
    for row in res["history"]:
        print(
            f"  {row['label']:20s} {row['status']:18s} "
            f"{row.get('score', row.get('smoke_score', ''))}"
        )
    print(
        f"best={res['best_score']:.2f} "
        f"(vs r1 {res['r1_champion_score']:.2f}, {res['improvement_vs_r1_pct']:+.3f}%)"
    )
    print(f"saved {out}/summary.json")
