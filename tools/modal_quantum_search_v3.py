"""Round 2 precision search — guided by Round 1 champion analysis.

Round 1 results:
  Champion: db12,sb28,pb27,rb28 -> Q=256, T=7327, te=7583.13, score=1,941,280 (+6.34%)
  Near-miss: sb=27+pb=27 configs mostly FAIL on full verification (phase error close to tol)

Key insight from round 1 data:
  - Each Toffoli saved = ~256 score pts
  - Each qubit saved = ~7583 score pts (much more valuable)
  - Champion woe=0.9251 (7.5% slack left!) — there's room to push further

Round 2 targets:
  A. Push sb=27 more carefully with controlled rb (failed was sb=27+pb=27+rb=28)
     -> Try sb=27+pb=28+rb=28 (item 13 gave 258q,score=1,955,519 — worse than champ)
     -> Try sb=27+pb=28+rb=29 (might be better than champ? item 12 gave 259q=worse)
     -> Focus: can sb=27 alone beat sb=28+pb=27 combo?
  
  B. Push pb=26 (z register one more bit smaller)
     -> Python model: pb=26 err_ratio=1.40 — too aggressive for standalone
     -> But with higher rb? No, rb can't compensate for z precision
     
  C. Keep champion config and try reducing t_count or rotation count
     -> rotation_count=36 at eps=3.68e-13; relaxing to eps=1e-12 saves some cost?
     -> But rotations are synthesized from Z_POW gates — the eps is auto-computed
     
  D. Try sb=27+pb=27+rb=29 (the combo that wasn't in round 1!)
     -> Python model check: sb=27 gives err_ratio=0.826, pb=27 gives 0.677
        Combined might be ~0.90 — worth trying
     -> This was item 2 champion 1: sb=27,pb=27,rb=27 Q=254,T=7405 score=1,945,828

  E. Try the WINNING direction further: db=11 + champion base?
     -> db=11 err_ratio=2.17 from Python model — unlikely to pass on its own
     -> But with rb=29 to give more output precision?

  F. Important: assess toffoli_equivalent formula to understand rotation cost
     -> reduce rotation_count by reducing result_bits? No, rotations come from Z_POW on y1 bits

ACTUAL PLAN: Run these specific candidates not tested in round 1:
  1. db=12,sb=27,pb=27,rb=29 (wasn't in round 1 — combines champ Toffoli savings with extra qubit+sq saving)
  2. db=12,sb=27,pb=28,rb=29 (sb=27 alone with champ db=12)
  3. db=12,sb=27,pb=27,rb=28 — was item 1 and FULL_FAIL — SKIP
  4. db=12,sb=28,pb=27,rb=27 (champ but push rb one lower — has 7.5% woe slack)
  5. db=12,sb=27,pb=27,rb=30 (relax rb=30, more output bits = more acc buffer for sb/pb reduction)
  6. db=12,sb=27,pb=28,rb=28 (item 13: 258q,score=1,955,519 — worse than champ, skip)
  
Key: item 4 (champion config + rb=27) is the highest value target.
  Champ woe=0.9251, rb=27 gives 1 bit less output = more err but we have 7.5% slack.
  Python model says rb=27+pb=27+db=12 combined -> check individually.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import modal

APP_NAME = "kytos-quantum-search-v3"
VOLUME_NAME = "kytos-quantum"
MOUNT_PATH = "/quantum-vol"

quantum_vol = modal.Volume.from_name(VOLUME_NAME)

quantum_image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("git", "curl", "build-essential")
    .pip_install("kickmix", "numpy", "scipy")
)

app = modal.App(APP_NAME)

# Round 2 candidates — not tested in round 1, targeting champion improvement
# Format: (delta_bits, coef_bits, square_bits, product_bits, result_bits, label)
CANDIDATES = [
    # Push champion rb one lower (rb=27 vs champion's rb=28)
    # Champion woe=0.9251, Python model rb=27 is marginal — high risk/reward
    (12, 17, 28, 27, 27, "champ_rb27"),
    # Combine champion Toffoli savings (db=12) with square savings (sb=27)
    # but relax rb back to 29 for more acc buffer
    (12, 17, 27, 27, 29, "sb27_pb27_rb29"),
    # Champion db + sb=27 alone (pb=28 baseline) with rb=28
    (12, 17, 27, 28, 28, "sb27_rb28"),
    # Try db=11 — was err_ratio=2.17 from Python model but let's verify on circuit
    # (Python model may be conservative due to sampling)
    (11, 17, 28, 27, 28, "db11_champ"),
    # Champion base + push pb=26 (err_ratio=1.40 — risky but test it)
    (12, 17, 28, 26, 28, "pb26"),
    # Champion 1 (sb=27,pb=27,rb=27) with db=12 instead of db=14
    (12, 17, 27, 27, 27, "sb27_pb27_rb27_db12"),
    # Very aggressive: combine db=12 + sb=27 + pb=27 + rb=29 (relax output a lot)
    (12, 17, 27, 26, 29, "sb27_pb26_rb29"),
    # Try sb=27+pb=27+rb=28+db=14 that FULL_FAIL'd — with extra output bit (rb=29)
    (14, 17, 27, 27, 29, "sb27_pb27_rb29_db14"),
    # Try the full champion suite with n_p=11 (wider input range)
    # n_p=11 would be a different circuit but same Precision approach
    # Actually n_p must stay 10 — verifier is fixed to that domain
]


@app.function(
    image=quantum_image,
    volumes={MOUNT_PATH: quantum_vol},
    cpu=8.0,
    memory=32768,
    timeout=86400,
)
def run_search_v3(n_p: int = 10) -> dict:
    comp_dir = Path(MOUNT_PATH) / "comp"
    runs_dir = Path(MOUNT_PATH) / "runs/search_v3"
    runs_dir.mkdir(parents=True, exist_ok=True)
    cands_dir = Path(MOUNT_PATH) / "candidates"
    cands_dir.mkdir(parents=True, exist_ok=True)

    invsqrt_gen = comp_dir / "verifiers/invsqrt/nr_reference_circuit.py"
    invsqrt_verifier = comp_dir / "verifiers/invsqrt/verify_submission_invsqrt.py"

    baseline_file = Path(MOUNT_PATH) / "runs/baseline_costs_reproduced.json"
    baselines = json.loads(baseline_file.read_text())
    baseline_score = baselines["invsqrt"]["score"]

    # Round 1 champion
    champion_score = 1941280.5598621224  # db12,sb28,pb27,rb28
    current_best_score = champion_score
    print(f"Round 1 champion: {champion_score:.2f} (baseline: {baseline_score:.2f})")
    print(f"Seeking improvement beyond Round 1 champion (+{(baseline_score-champion_score)/baseline_score*100:.2f}%)")

    history = []
    champion_prec = None
    champion_path_str = None

    for i, (db, cb, sb, pb, rb, label) in enumerate(CANDIDATES, 1):
        prec_label = f"db{db}_cb{cb}_sb{sb}_pb{pb}_rb{rb}_{label}"
        print(f"\n--- [{i}/{len(CANDIDATES)}] {prec_label} ---")

        cand_id = f"cand_v3_np{n_p}_{prec_label}_{int(time.time())}"
        cand_file = cands_dir / f"{cand_id}.kmb"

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
err_ratio = error.max() / 2**-24
print(f'Model err_ratio={{err_ratio:.4f}} (tol=1.0) at x={{error.argmax()+1}}', flush=True)
if err_ratio >= 1.0:
    print('PRE_FILTER_FAIL: model already exceeds tolerance, skipping circuit build', flush=True)
    exit(0)
circuit = nr.build_nr_circuit(n_p, prec=prec)
circuit.to_file('{str(cand_file)}', format='kmb')
stats = circuit.operation_statistics()
print(f'Circuit: {{stats.num_toffoli_like}} Toffolis, {{circuit.num_qubits}} qubits', flush=True)
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as tf:
            tf.write(patch_script)
            patch_path = tf.name

        t0 = time.time()
        res_gen = subprocess.run(["python3", patch_path], capture_output=True, text=True, timeout=600)
        os.unlink(patch_path)

        gen_out = res_gen.stdout.strip()
        print(f"  Gen output: {gen_out}")

        if res_gen.returncode != 0:
            print(f"  Gen FAILED: {res_gen.stderr[:200]}")
            history.append({"i": i, "label": label, "status": "GEN_FAILED"})
            continue

        if "PRE_FILTER_FAIL" in gen_out:
            print(f"  Pre-filter rejected (model exceeds accuracy tolerance)")
            history.append({"i": i, "label": label, "status": "MODEL_FAIL"})
            continue

        if not cand_file.exists():
            print(f"  Gen produced no output file")
            history.append({"i": i, "label": label, "status": "NO_OUTPUT"})
            continue

        print(f"  Gen OK in {time.time()-t0:.1f}s")

        # Fast smoke test
        t_smoke = time.time()
        res_smoke = subprocess.run(
            ["python3", str(invsqrt_verifier), "--max-x", "65536", str(cand_file)],
            capture_output=True, text=True, timeout=120,
        )
        dt_smoke = time.time() - t_smoke

        smoke_data = {}
        try:
            smoke_data = json.loads(res_smoke.stdout)
        except Exception:
            pass

        if smoke_data.get("status") != "PASS":
            print(f"  Smoke FAIL in {dt_smoke:.1f}s: {smoke_data.get('error', smoke_data.get('status', '?'))}")
            history.append({"i": i, "label": label, "status": "SMOKE_FAIL", "smoke": smoke_data})
            cand_file.unlink(missing_ok=True)
            continue

        smoke_score = smoke_data.get("score", float("inf"))
        woe = smoke_data.get("worst_error_over_tolerance", "?")
        q = smoke_data.get("num_qubits")
        t_cnt = smoke_data.get("toffoli_count")
        print(f"  Smoke PASS in {dt_smoke:.1f}s: score={smoke_score:.2f} Q={q} T={t_cnt} woe={woe}")
        print(f"  vs champion: {(champion_score-smoke_score)/champion_score*100:+.3f}%")

        if smoke_score >= current_best_score:
            print(f"  Not better than current best {current_best_score:.2f}. Skip full verification.")
            history.append({
                "i": i, "label": label, "status": "NO_IMPROVEMENT",
                "smoke_score": smoke_score, "current_best": current_best_score,
                "num_qubits": q, "toffoli_count": t_cnt,
            })
            cand_file.unlink(missing_ok=True)
            continue

        # Full verification
        print(f"  ★ Smoke {smoke_score:.2f} < best {current_best_score:.2f}! Full verification...")
        t_full = time.time()
        res_full = subprocess.run(
            ["python3", str(invsqrt_verifier), str(cand_file)],
            capture_output=True, text=True, timeout=1800,
        )
        dt_full = time.time() - t_full

        full_data = {}
        try:
            full_data = json.loads(res_full.stdout)
        except Exception:
            full_data = {"raw": res_full.stdout[:500], "returncode": res_full.returncode}

        if full_data.get("status") == "PASS":
            verified_score = full_data["score"]
            gain_vs_baseline = (baseline_score - verified_score) / baseline_score * 100
            gain_vs_r1 = (champion_score - verified_score) / champion_score * 100
            print(f"  ★★ NEW CHAMPION ★★ score={verified_score:.2f}")
            print(f"     vs baseline: {gain_vs_baseline:+.3f}%, vs R1 champ: {gain_vs_r1:+.3f}%")
            print(f"     Q={full_data.get('num_qubits')}, T={full_data.get('toffoli_count')}, woe={full_data.get('worst_error_over_tolerance')}")
            current_best_score = verified_score
            champion_prec = prec_label
            champion_path = cands_dir / f"CHAMPION_v3_{prec_label}_np{n_p}.kmb"
            cand_file.rename(champion_path)
            champion_path_str = str(champion_path)
            history.append({
                "i": i, "label": label, "status": "CHAMPION",
                "score": verified_score,
                "gain_vs_baseline_pct": round(gain_vs_baseline, 4),
                "gain_vs_r1_pct": round(gain_vs_r1, 4),
                "full_data": full_data,
                "champion_path": str(champion_path),
            })
        else:
            err_msg = full_data.get("error", full_data.get("status", "ERROR"))
            print(f"  Full FAIL in {dt_full:.1f}s: {err_msg}")
            history.append({
                "i": i, "label": label, "status": "FULL_FAIL",
                "smoke_score": smoke_score, "error": str(err_msg)[:200],
            })
            cand_file.unlink(missing_ok=True)

        quantum_vol.commit()

    summary = {
        "round": 2,
        "baseline_score": baseline_score,
        "r1_champion_score": champion_score,
        "best_score": current_best_score,
        "improvement_vs_baseline_pct": round((baseline_score - current_best_score) / baseline_score * 100, 4),
        "improvement_vs_r1_pct": round((champion_score - current_best_score) / champion_score * 100, 4),
        "champion_prec": champion_prec,
        "champion_path": champion_path_str,
        "history": history,
    }
    ts = int(time.time())
    out = runs_dir / f"search_v3_{ts}.json"
    out.write_text(json.dumps(summary, indent=2))
    quantum_vol.commit()
    print(f"\n=== ROUND 2 DONE: best={current_best_score:.2f} vs r1={champion_score:.2f} ===")
    return summary


@app.local_entrypoint()
def main(n_p: int = 10):
    print(f"Launching Search v3 (Round 2) on Modal (n_p={n_p}, {len(CANDIDATES)} candidates)...")
    res = run_search_v3.remote(n_p=n_p)
    print("\n=== Round 2 Summary ===")
    for k, v in res.items():
        if k != "history":
            print(f"  {k}: {v}")
    out = Path("experiments/q004-search-v3")
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(res, indent=2))
    print(f"Saved to experiments/q004-search-v3/summary.json")
