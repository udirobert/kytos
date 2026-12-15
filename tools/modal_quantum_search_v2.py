"""Precision-sweep search for invsqrt circuit optimization.

Pre-filtered candidate list from local accuracy model analysis.
Only configs with err_ratio < 1.0 on the Python model are included.

Top candidates (est 2-3 qubits saved → ~16k-24k score pts improvement):
  Rank 1 (best): sb=27, pb=27, db=12, rb=28 → err_ratio=0.823, est -3 Q
  Rank 2:        sb=27, pb=27, db=14/13, rb=27 → err_ratio=0.915, est -3 Q
  Rank 3:        sb=28, pb=27, db=14/13, rb=28 → err_ratio=0.616, est -2 Q

Also testing delta_bits reduction for Toffoli savings with no qubit change.

Usage:
    modal run -d tools/modal_quantum_search_v2.py
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

import modal

APP_NAME = "kytos-quantum-search-v2"
VOLUME_NAME = "kytos-quantum"
MOUNT_PATH = "/quantum-vol"

quantum_vol = modal.Volume.from_name(VOLUME_NAME)

quantum_image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("git", "curl", "build-essential")
    .pip_install("kickmix", "numpy", "scipy")
)

app = modal.App(APP_NAME)

# Pre-filtered candidate list (passed Python accuracy model)
# Format: (delta_bits, coef_bits, square_bits, product_bits, result_bits)
CANDIDATES = [
    # Highest estimated savings first
    # est -3 Q (via sq+prod+possible scratch reduction)
    (12, 17, 27, 27, 28),  # err_ratio=0.823 — best combo
    (14, 17, 27, 27, 27),  # err_ratio=0.915
    (13, 17, 27, 27, 27),  # err_ratio=0.915
    (12, 17, 27, 27, 27),  # err_ratio=0.964
    (14, 17, 27, 27, 28),  # err_ratio=0.969
    (13, 17, 27, 27, 28),  # err_ratio=0.969
    # est -2 Q
    (14, 17, 28, 27, 28),  # err_ratio=0.616 — most headroom
    (13, 17, 28, 27, 28),  # err_ratio=0.616
    (12, 17, 28, 27, 28),  # err_ratio=0.730
    (13, 17, 28, 27, 27),  # err_ratio=0.806
    (14, 17, 28, 27, 27),  # err_ratio=0.811
    # est -1 Q (square only)
    (14, 17, 27, 28, 29),  # err_ratio=0.826 — sq only
    (12, 17, 27, 28, 28),  # err_ratio=0.878
    # est 0 Q but Toffoli savings via delta_bits reduction
    (12, 17, 28, 28, 29),  # err_ratio=0.797 — delta=12 saves Toffoli terms
    (13, 17, 28, 28, 29),  # err_ratio=0.458 — delta=13
    (12, 17, 28, 28, 28),  # err_ratio=0.878
    (13, 17, 28, 28, 28),  # err_ratio=0.591
    (14, 17, 28, 28, 28),  # err_ratio=0.504 — result_bits only
    (14, 17, 28, 28, 27),  # err_ratio=0.938 — result_bits-2
    (13, 17, 28, 28, 27),  # err_ratio=0.938
]


@app.function(
    image=quantum_image,
    volumes={MOUNT_PATH: quantum_vol},
    cpu=8.0,
    memory=32768,
    timeout=86400,
)
def run_search_v2(n_p: int = 10) -> dict:
    comp_dir = Path(MOUNT_PATH) / "comp"
    runs_dir = Path(MOUNT_PATH) / "runs/search_v2"
    runs_dir.mkdir(parents=True, exist_ok=True)
    cands_dir = Path(MOUNT_PATH) / "candidates"
    cands_dir.mkdir(parents=True, exist_ok=True)

    invsqrt_verifier = comp_dir / "verifiers/invsqrt/verify_submission_invsqrt.py"

    baseline_file = Path(MOUNT_PATH) / "runs/baseline_costs_reproduced.json"
    baselines = json.loads(baseline_file.read_text())
    baseline_score = baselines["invsqrt"]["score"]
    baseline_q = baselines["invsqrt"]["num_qubits"]
    baseline_t = baselines["invsqrt"]["toffoli_count"]
    print(f"Baseline: score={baseline_score:.2f}, Q={baseline_q}, T={baseline_t}")

    current_best_score = baseline_score
    history = []
    champion_path_str = None
    champion_prec = None

    for i, (db, cb, sb, pb, rb) in enumerate(CANDIDATES, 1):
        prec_label = f"db{db}_cb{cb}_sb{sb}_pb{pb}_rb{rb}"
        print(f"\n--- [{i}/{len(CANDIDATES)}] {prec_label} ---")

        cand_id = f"cand_invsqrt_np{n_p}_{prec_label}_{int(time.time())}"
        cand_file = cands_dir / f"{cand_id}.kmb"

        # Generate circuit with custom precision
        patch_script = f"""
import sys
sys.path.insert(0, '{str(comp_dir / "verifiers/invsqrt")}')
import nr_reference_circuit as nr
import numpy as np, math

prec = nr.Precision(
    delta_bits={db}, coef_bits={cb},
    square_bits={sb}, product_bits={pb}, result_bits={rb},
)
n_p = {n_p}
max_x = 3 * (2**n_p - 2)**2
error = nr.relative_error(n_p, prec, np.arange(1, max_x + 1))
print(
    f'Model err: 2^{{math.log2(error.max()):.3f}} at x={{error.argmax()+1}} (tol 2^-24)',
    flush=True,
)
circuit = nr.build_nr_circuit(n_p, prec=prec)
circuit.to_file('{str(cand_file)}', format='kmb')
stats = circuit.operation_statistics()
print(f'Circuit: {{stats.num_toffoli_like}} Toffolis, {{circuit.num_qubits}} qubits', flush=True)
"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as tf:
            tf.write(patch_script)
            patch_path = tf.name

        t0 = time.time()
        res_gen = subprocess.run(
            ["python3", patch_path], capture_output=True, text=True, timeout=180
        )
        os.unlink(patch_path)

        if res_gen.returncode != 0 or not cand_file.exists():
            print(f"  Gen FAILED: {res_gen.stderr[:300]}")
            history.append(
                {"i": i, "prec": prec_label, "status": "GEN_FAILED", "stderr": res_gen.stderr[:300]}
            )
            continue

        gen_out = res_gen.stdout.strip()
        print(f"  Gen OK in {time.time() - t0:.1f}s: {gen_out}")

        # Fast smoke test
        t_smoke = time.time()
        res_smoke = subprocess.run(
            ["python3", str(invsqrt_verifier), "--max-x", "65536", str(cand_file)],
            capture_output=True,
            text=True,
            timeout=120,
        )
        dt_smoke = time.time() - t_smoke

        smoke_data = {}
        try:
            smoke_data = json.loads(res_smoke.stdout)
        except Exception:
            pass

        if smoke_data.get("status") != "PASS":
            woe = smoke_data.get("worst_error_over_tolerance", "?")
            print(f"  Smoke FAIL in {dt_smoke:.1f}s: {smoke_data.get('status')} woe={woe}")
            history.append(
                {"i": i, "prec": prec_label, "status": "SMOKE_FAIL", "smoke": smoke_data}
            )
            cand_file.unlink(missing_ok=True)
            continue

        smoke_score = smoke_data.get("score", float("inf"))
        print(
            f"  Smoke PASS in {dt_smoke:.1f}s: score={smoke_score:.2f} "
            f"Q={smoke_data.get('num_qubits')} T={smoke_data.get('toffoli_count')}"
        )
        print(f"  vs baseline: {(baseline_score - smoke_score) / baseline_score * 100:+.3f}%")

        if smoke_score >= current_best_score:
            print(
                f"  Not better than current best {current_best_score:.2f}. Skip full verification."
            )
            history.append(
                {
                    "i": i,
                    "prec": prec_label,
                    "status": "SMOKE_NO_IMPROVEMENT",
                    "smoke_score": smoke_score,
                    "current_best": current_best_score,
                    "num_qubits": smoke_data.get("num_qubits"),
                    "toffoli_count": smoke_data.get("toffoli_count"),
                }
            )
            cand_file.unlink(missing_ok=True)
            continue

        # Full verification
        print(
            f"  ★ Smoke score {smoke_score:.2f} < best {current_best_score:.2f}! "
            "Running full verification (~18 min)..."
        )
        t_full = time.time()
        res_full = subprocess.run(
            ["python3", str(invsqrt_verifier), str(cand_file)],
            capture_output=True,
            text=True,
            timeout=1800,
        )
        dt_full = time.time() - t_full

        full_data = {}
        try:
            full_data = json.loads(res_full.stdout)
        except Exception:
            full_data = {"raw": res_full.stdout[:500]}

        if full_data.get("status") == "PASS":
            verified_score = full_data["score"]
            gain_pct = (baseline_score - verified_score) / baseline_score * 100
            print(
                f"  ★★ NEW CHAMPION ★★ verified score={verified_score:.2f} "
                f"({gain_pct:+.3f}% vs baseline)"
            )
            print(
                f"     Q={full_data.get('num_qubits')}, T={full_data.get('toffoli_count')}, "
                f"woe={full_data.get('worst_error_over_tolerance')}"
            )
            current_best_score = verified_score
            champion_prec = prec_label
            champion_path = cands_dir / f"CHAMPION_{prec_label}_np{n_p}.kmb"
            cand_file.rename(champion_path)
            champion_path_str = str(champion_path)
            history.append(
                {
                    "i": i,
                    "prec": prec_label,
                    "status": "CHAMPION",
                    "score": verified_score,
                    "gain_pct": round(gain_pct, 4),
                    "full_data": full_data,
                    "champion_path": str(champion_path),
                }
            )
        else:
            print(
                f"  Full verification FAILED: {full_data.get('status', 'ERROR')} in {dt_full:.1f}s"
            )
            print(f"  woe={full_data.get('worst_error_over_tolerance', '?')}")
            history.append(
                {
                    "i": i,
                    "prec": prec_label,
                    "status": "FULL_FAIL",
                    "smoke_score": smoke_score,
                    "full_data": full_data,
                }
            )
            cand_file.unlink(missing_ok=True)

        quantum_vol.commit()

    summary = {
        "baseline_score": baseline_score,
        "best_score": current_best_score,
        "improvement_pct": round((baseline_score - current_best_score) / baseline_score * 100, 4),
        "champion_prec": champion_prec,
        "champion_path": champion_path_str,
        "total_candidates": len(CANDIDATES),
        "history": history,
    }
    ts = int(time.time())
    out = runs_dir / f"search_v2_{ts}.json"
    out.write_text(json.dumps(summary, indent=2))
    quantum_vol.commit()
    print(f"\n=== DONE: best_score={current_best_score:.2f} (baseline={baseline_score:.2f}) ===")
    return summary


@app.local_entrypoint()
def main(n_p: int = 10):
    print(f"Launching Search v2 on Modal (n_p={n_p}, {len(CANDIDATES)} pre-filtered candidates)...")
    res = run_search_v2.remote(n_p=n_p)
    print("\n=== Final Summary ===")
    for k, v in res.items():
        if k != "history":
            print(f"  {k}: {v}")
    out = Path("experiments/q003-search-v2")
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(res, indent=2))
    print("Saved to experiments/q003-search-v2/summary.json")
