"""Reproduce all three baseline costs on Modal.

Runs:
1. invsqrt baseline verification (fast smoke & full cost)
2. dqi baseline verification (and check options for fast verification)
3. dfthcsos baseline verification
"""

from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

import modal

APP_NAME = "kytos-quantum-baselines"
VOLUME_NAME = "kytos-quantum"
MOUNT_PATH = "/quantum-vol"

quantum_vol = modal.Volume.from_name(VOLUME_NAME)

quantum_image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("git", "curl", "build-essential", "unzip", "cmake", "ninja-build")
    .pip_install(
        "kaggle>=1.7.0",
        "kickmix",
        "qualtran",
        "numpy",
        "scipy",
        "sympy",
        "networkx",
        "pytest",
    )
)

app = modal.App(APP_NAME)


@app.function(
    image=quantum_image,
    volumes={MOUNT_PATH: quantum_vol},
    cpu=8.0,
    memory=32768,
    timeout=3600,
)
def compute_all_baseline_costs() -> dict:
    comp_dir = Path(MOUNT_PATH) / "comp"
    results = {}

    # 1. invsqrt
    invsqrt_verifier = comp_dir / "verifiers/invsqrt/verify_submission_invsqrt.py"
    invsqrt_file = comp_dir / "sample_submission/invsqrt.kmb"
    print(f"Running invsqrt verification with {invsqrt_verifier}...")
    t0 = time.time()
    res = subprocess.run(
        ["python3", str(invsqrt_verifier), "--max-x", "65536", str(invsqrt_file)],
        capture_output=True,
        text=True,
    )
    dt = time.time() - t0
    print(f"invsqrt done in {dt:.2f}s:\n{res.stdout}")
    if res.stdout.strip().startswith("{"):
        try:
            results["invsqrt"] = json.loads(res.stdout)
        except Exception:
            results["invsqrt"] = {"raw": res.stdout}
    else:
        results["invsqrt"] = {"raw": res.stdout, "stderr": res.stderr}

    # 2. dqi
    dqi_verifier = comp_dir / "verifiers/dqi/verify_submission_dqi.py"
    dqi_file = comp_dir / "sample_submission/dqi.kmb"
    print("Checking dqi verifier options...")
    help_dqi = subprocess.run(
        ["python3", str(dqi_verifier), "--help"], capture_output=True, text=True
    )
    print("dqi --help:\n", help_dqi.stdout)
    results["dqi_help"] = help_dqi.stdout

    # Run fast dqi if options exist, e.g. shots/samples
    dqi_cmd = ["python3", str(dqi_verifier)]
    if "--shots" in help_dqi.stdout:
        dqi_cmd.extend(["--shots", "100"])
    if "--batch-size" in help_dqi.stdout:
        dqi_cmd.extend(["--batch-size", "100"])
    dqi_cmd.append(str(dqi_file))

    print(f"Running dqi verifier: {' '.join(dqi_cmd)}")
    t0 = time.time()
    res_dqi = subprocess.run(dqi_cmd, capture_output=True, text=True, timeout=600)
    dt_dqi = time.time() - t0
    print(f"dqi done in {dt_dqi:.2f}s:\n{res_dqi.stdout}")
    if res_dqi.stdout.strip().startswith("{"):
        try:
            results["dqi"] = json.loads(res_dqi.stdout)
        except Exception:
            results["dqi"] = {"raw": res_dqi.stdout}
    else:
        results["dqi"] = {"raw": res_dqi.stdout, "stderr": res_dqi.stderr}

    # 3. dfthcsos
    dfthcsos_verifier = comp_dir / "verifiers/dfthcsos/verify.py"
    dfthcsos_dir = comp_dir / "sample_submission/dfthcsos"
    print("Checking dfthcsos verifier options...")
    help_df = subprocess.run(
        ["python3", str(dfthcsos_verifier), "--help"], capture_output=True, text=True
    )
    print("dfthcsos --help:\n", help_df.stdout)
    results["dfthcsos_help"] = help_df.stdout

    df_cmd = ["python3", str(dfthcsos_verifier), str(dfthcsos_dir)]
    print(f"Running dfthcsos verifier: {' '.join(df_cmd)}")
    t0 = time.time()
    res_df = subprocess.run(df_cmd, capture_output=True, text=True, timeout=600)
    dt_df = time.time() - t0
    print(f"dfthcsos done in {dt_df:.2f}s:\n{res_df.stdout}")
    if res_df.stdout.strip().startswith("{"):
        try:
            results["dfthcsos"] = json.loads(res_df.stdout)
        except Exception:
            results["dfthcsos"] = {"raw": res_df.stdout}
    else:
        results["dfthcsos"] = {"raw": res_df.stdout, "stderr": res_df.stderr}

    out_file = Path(MOUNT_PATH) / "runs/baseline_costs_reproduced.json"
    out_file.write_text(json.dumps(results, indent=2))
    quantum_vol.commit()
    return results


@app.local_entrypoint()
def main():
    print("Computing all baseline costs on Modal...")
    res = compute_all_baseline_costs.remote()
    out_file = Path("experiments/q001-setup/baseline_costs.json")
    out_file.write_text(json.dumps(res, indent=2))
    print(f"Saved baseline costs to {out_file}")


if __name__ == "__main__":
    main()
