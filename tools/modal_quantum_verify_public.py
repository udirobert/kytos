"""q009 step 2 — score the located public artifacts with the official verifiers.

Reads what `modal_quantum_locate.py` staged under `/quantum-vol/public/` and runs
the competition's own, unmodified verifiers on each artifact. Nothing is
rebuilt, patched or trusted: if the verifier rejects a file, that is the result.

Then it computes the per-task improvement ratio against our own measured
baselines (q001: invsqrt 2,072,622.89 · dqi 2.4439468646e13 · dfthcsos
3.3555995883e9) and the geometric mean the leaderboard would show — the number
that separates our 1.02274 submission from the 33.17 plateau.
"""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import modal

APP_NAME = "kytos-quantum-verify-public"
VOLUME_NAME = "kytos-quantum"
MOUNT_PATH = "/quantum-vol"

quantum_vol = modal.Volume.from_name(VOLUME_NAME)

quantum_image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("build-essential")
    .pip_install("kickmix", "numpy", "scipy")
)

app = modal.App(APP_NAME)

# Our own measured baselines (experiments/q001-setup/baseline_costs.json).
BASELINE = {
    "invsqrt": 2072622.8942662303,
    "dqi": 24439468646478.105,
    "dfthcsos": 3355599588.3155365,
}
# The public notebook's reference numbers, for cross-checking (they differ in the
# last digits because shot draws depend on the file hash and salt).
REF = {
    "invsqrt": 2076774.233715282,
    "dqi": 24439463583672.93,
    "dfthcsos": 3355599588.3155375,
}


def _run(cmd: list[str], cwd: Path | None = None, timeout: int = 5400) -> dict:
    t0 = time.time()
    env = dict(os.environ)
    res = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd, timeout=timeout, env=env)
    dt = time.time() - t0
    out = res.stdout + res.stderr
    payload = None
    dec = json.JSONDecoder()
    for i, ch in enumerate(out):
        if ch == "{":
            try:
                obj, _ = dec.raw_decode(out[i:])
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict) and "status" in obj:
                payload = obj
    return {
        "rc": res.returncode,
        "sec": round(dt, 1),
        "payload": payload,
        "tail": out.strip().splitlines()[-12:] if payload is None else [],
    }


@app.function(
    image=quantum_image,
    volumes={MOUNT_PATH: quantum_vol},
    cpu=8.0,
    memory=32768,
    timeout=14400,
)
def verify_public(tasks: list[str] | None = None) -> dict:
    comp = Path(MOUNT_PATH) / "comp"
    ver = comp / "verifiers"
    pub = Path(MOUNT_PATH) / "public"
    work = Path("/tmp/verify")
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)

    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join([str(comp / "kickmix"), str(ver)])

    tasks = tasks or ["invsqrt", "dqi", "dfthcsos"]
    results: dict[str, dict] = {}

    # ---------------- invsqrt ----------------
    if "invsqrt" in tasks and (pub / "invsqrt.kmb").exists():
        print("\n=== invsqrt (37-qubit public artifact) ===", flush=True)
        r = _run(
            [
                sys.executable,
                str(ver / "invsqrt/verify_submission_invsqrt.py"),
                str(pub / "invsqrt.kmb"),
            ]
        )
        print(f"  rc={r['rc']} {r['sec']}s {json.dumps(r['payload'])[:400]}", flush=True)
        results["invsqrt"] = r

    # ---------------- dqi ----------------
    if "dqi" in tasks and (pub / "dqi.kmb").exists():
        print("\n=== dqi (900-qubit public artifact) ===", flush=True)
        r = _run([sys.executable, str(ver / "dqi/verify_submission_dqi.py"), str(pub / "dqi.kmb")])
        print(f"  rc={r['rc']} {r['sec']}s {json.dumps(r['payload'])[:400]}", flush=True)
        results["dqi"] = r
        # Same file under a second salt: does the score move? (private-salt probe)
        r2 = _run(
            [
                sys.executable,
                str(ver / "dqi/verify_submission_dqi.py"),
                str(pub / "dqi.kmb"),
                "--salt",
                "kytos-probe-1",
            ]
        )
        print(
            f"  salt probe rc={r2['rc']} {r2['sec']}s {json.dumps(r2['payload'])[:300]}", flush=True
        )
        results["dqi_salt"] = r2

    # ---------------- dfthcsos ----------------
    if "dfthcsos" in tasks:
        loaders = sorted(pub.glob("angle_k_*.kmb"))
        table = None
        for name in ("table_maoxin123.npz", "table_prvsiyan.npz"):
            if (pub / name).exists():
                table = pub / name
                break
        if loaders and table:
            print(f"\n=== dfthcsos ({len(loaders)} loaders + {table.name}) ===", flush=True)
            sub = work / "dfthcsos"
            (sub / "dfthcsos").mkdir(parents=True)
            for f in loaders:
                idx = int(f.stem.split("_")[-1])
                shutil.copy2(f, sub / "dfthcsos" / f"angle_k_{idx}.kmb")
            shutil.copy2(table, sub / "dfthcsos" / "submission.npz")
            r = _run(
                [sys.executable, str(ver / "dfthcsos/verify.py"), str(sub / "dfthcsos")],
                cwd=ver / "dfthcsos",
            )
            print(f"  rc={r['rc']} {r['sec']}s {json.dumps(r['payload'])[:500]}", flush=True)
            results["dfthcsos"] = r
        else:
            results["dfthcsos"] = {"skipped": f"loaders={len(loaders)} table={table}"}

    # ---------------- ratios + geomean ----------------
    summary = {}
    for task, base in BASELINE.items():
        r = results.get(task, {})
        payload = (r or {}).get("payload") or {}
        score = payload.get("score")
        if score and payload.get("status") == "PASS":
            summary[task] = {
                "score": score,
                "baseline": base,
                "ratio": base / score,
                "counts": {
                    k: payload.get(k)
                    for k in (
                        "num_qubits",
                        "toffoli_count",
                        "toffoli_equivalent",
                        "reaction_depth",
                        "lambda_eff",
                        "repetition_factor",
                    )
                    if k in payload
                },
                "sec": r["sec"],
            }
        else:
            summary[task] = {
                "status": (payload or {}).get("status", r.get("rc")),
                "error": (payload or {}).get("error"),
            }

    ratios = [v["ratio"] for v in summary.values() if "ratio" in v]
    geomean = math.exp(sum(math.log(x) for x in ratios) / 3) if len(ratios) == 3 else None

    out = {
        "baseline": BASELINE,
        "ref": REF,
        "summary": summary,
        "geomean_all_three": geomean,
        "note": (
            "geomean_all_three is what the leaderboard shows for a submission "
            "made of exactly these files; any task left at baseline contributes 1.0."
        ),
        "raw": {
            k: {"rc": v.get("rc"), "sec": v.get("sec"), "tail": v.get("tail")}
            for k, v in results.items()
        },
    }
    run_dir = Path(MOUNT_PATH) / "runs/verify_public"
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / f"verify_{int(time.time())}.json").write_text(json.dumps(out, indent=2))
    quantum_vol.commit()
    return out


@app.local_entrypoint()
def main(tasks: str = ""):
    sel = [t for t in tasks.split(",") if t] or None
    res = verify_public.remote(tasks=sel)
    out = Path("experiments/q009-public-artifacts")
    out.mkdir(parents=True, exist_ok=True)
    (out / "verify.json").write_text(json.dumps(res, indent=2))
    print("\n=== PUBLIC ARTIFACT SCORES ===")
    for task, v in res["summary"].items():
        if "ratio" in v:
            print(f"  {task:10s} S={v['score']:.4g}  baseline/S = {v['ratio']:.2f}x  {v['counts']}")
        else:
            print(f"  {task:10s} NOT SCORED: {v}")
    print(f"  predicted leaderboard geomean: {res['geomean_all_three']}")
