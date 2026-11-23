"""dfthcsos parameter sweep search.

The dfthcsos score = lambda_eff * T * Q where:
  - lambda_eff depends on the factorization (U, W, H2_I, H1_I, Hsym_lower, tree_edges)
  - T (Toffoli count) depends on brot (rotation bits), keep_bits, and the circuit structure
  - Q (qubit count) depends on brot and the state prep structure

Baseline: brot=12, keep_bits=10 -> T=93237, Q=730, score=3.36e9

Key lever: brot reduction saves Toffolis (85% of cost from ANGLE circuits).
The dfthcsos reference has its own generator. We need to read it and understand
what parameters it exposes.

This script:
1. Lists the dfthcsos reference circuit generator files on the volume
2. Reads the reference to understand the brot/keep_bits parameter interface
3. Generates candidates with different brot and keep_bits values
4. Verifies each with the official verifier
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import modal

APP_NAME = "kytos-quantum-dfthcsos"
VOLUME_NAME = "kytos-quantum"
MOUNT_PATH = "/quantum-vol"

quantum_vol = modal.Volume.from_name(VOLUME_NAME)

quantum_image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("git", "curl", "build-essential")
    .pip_install("kickmix", "numpy", "scipy")
)

app = modal.App(APP_NAME)


@app.function(
    image=quantum_image,
    volumes={MOUNT_PATH: quantum_vol},
    cpu=8.0,
    memory=32768,
    timeout=86400,
)
def explore_dfthcsos() -> dict:
    """Explore dfthcsos reference circuit files and parameters."""
    comp_dir = Path(MOUNT_PATH) / "comp"
    df_dir = comp_dir / "verifiers/dfthcsos"

    print("=== dfthcsos verifier directory ===")
    for f in sorted(df_dir.rglob("*")):
        if f.is_file():
            size = f.stat().st_size
            print(f"  {f.relative_to(df_dir)} ({size:,} bytes)")

    print()
    print("=== Python files ===")
    for f in sorted(df_dir.glob("*.py")):
        print(f"\n--- {f.name} ---")
        content = f.read_text()
        print(content[:3000])
        print("...")

    return {"explored": True}


@app.function(
    image=quantum_image,
    volumes={MOUNT_PATH: quantum_vol},
    cpu=8.0,
    memory=32768,
    timeout=86400,
)
def run_dfthcsos_search() -> dict:
    """Sweep brot and keep_bits for dfthcsos optimization."""
    comp_dir = Path(MOUNT_PATH) / "comp"
    df_dir = comp_dir / "verifiers/dfthcsos"
    sample_dir = comp_dir / "sample_submission/dfthcsos"
    runs_dir = Path(MOUNT_PATH) / "runs/dfthcsos"
    runs_dir.mkdir(parents=True, exist_ok=True)
    cands_dir = Path(MOUNT_PATH) / "candidates/dfthcsos"
    cands_dir.mkdir(parents=True, exist_ok=True)

    baseline_file = Path(MOUNT_PATH) / "runs/baseline_costs_reproduced.json"
    baselines = json.loads(baseline_file.read_text())
    baseline_score = baselines["dfthcsos"]["score"]
    print(f"dfthcsos baseline: {baseline_score:.4e}")
    print(f"  brot=12, keep_bits=10, T=93237, Q=730")

    # First: read and understand the reference generator
    print("\n=== Listing dfthcsos verifier files ===")
    for f in sorted(df_dir.rglob("*")):
        if f.is_file():
            print(f"  {f.relative_to(df_dir)} ({f.stat().st_size:,} bytes)")

    # Find the reference circuit generator
    gen_files = list(df_dir.glob("*reference*")) + list(df_dir.glob("*circuit*")) + list(df_dir.glob("*gen*"))
    print(f"\nPotential generator files: {[f.name for f in gen_files]}")

    all_py = list(df_dir.glob("*.py"))
    print(f"All .py files: {[f.name for f in all_py]}")

    # Read all Python files to understand the interface
    for f in all_py:
        print(f"\n=== {f.name} (first 200 lines) ===")
        lines = f.read_text().splitlines()
        for i, line in enumerate(lines[:200]):
            print(f"{i+1:4d}: {line}")

    history = []
    current_best = baseline_score

    # Try the verifier with the existing sample submission to understand the format
    verify_py = df_dir / "verify.py"
    verify_cmd = ["python3", str(verify_py), str(sample_dir)]

    print(f"\n=== Running baseline verification ===")
    t0 = time.time()
    res = subprocess.run(verify_cmd, capture_output=True, text=True, timeout=300)
    dt = time.time() - t0
    print(f"Time: {dt:.1f}s")
    print(f"stdout: {res.stdout[:500]}")
    print(f"stderr: {res.stderr[:200]}")

    result = {"explored": True, "files": [f.name for f in all_py], "history": history}
    out = runs_dir / f"dfthcsos_explore_{int(time.time())}.json"
    out.write_text(json.dumps(result, indent=2))
    quantum_vol.commit()
    return result


@app.local_entrypoint()
def main():
    print("Exploring dfthcsos reference circuit structure...")
    res = run_dfthcsos_search.remote()
    print("Files found:", res.get("files"))
    out = Path("experiments/q006-dfthcsos")
    out.mkdir(parents=True, exist_ok=True)
    (out / "explore.json").write_text(json.dumps(res, indent=2))
