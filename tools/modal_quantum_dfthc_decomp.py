"""q011 — decompose dfthcsos Q_tot and T_tot, and find which terms are ours to move.

The verifier's own formula (verifiers/dfthcsos/verify.py):

    T_total = angles_toffoli + outer_state_prep + inner_state_prep
              + 2*(N-1)*(2*brot - 1)                       (Givens, U_T and U_T^dagger)
    Q_total = outer_persistent + inner_persistent        (state-prep, persistent)
            + J * brot                                   (angle-word registers)
            + max(outer_temp, inner_temp, ang_temp)       (shared workspace)

with J = batch_size (words streamed per circuit) and brot the angle-word width.
The 128-qubit rule caps each ANGLE circuit, not the shared workspace.

This run records the decomposition for the public artifact and the baseline
sample submission, so the levers are measured rather than guessed.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import modal

APP_NAME = "kytos-quantum-dfthc-decomp"
VOLUME_NAME = "kytos-quantum"
MOUNT_PATH = "/quantum-vol"

quantum_vol = modal.Volume.from_name(VOLUME_NAME)

quantum_image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("build-essential")
    .pip_install("kickmix", "numpy", "scipy")
)

app = modal.App(APP_NAME)


def _verify(ver: Path, sub_dir: Path, timeout: int = 3600) -> dict:
    # ver = .../comp/verifiers/dfthcsos/verify.py -> add comp/kickmix and comp/verifiers
    comp = ver.parents[2]
    env = dict(os.environ)
    # The volume's bundled kickmix.so needs GLIBCXX_3.4.32 (absent here); the pip
    # wheel is the same kickmix 1.0.0 and is what q009's passing run imported.
    env["PYTHONPATH"] = str(comp / "verifiers")
    t0 = time.time()
    res = subprocess.run(
        [sys.executable, str(ver), str(sub_dir)],
        capture_output=True,
        text=True,
        cwd=ver.parent,
        env=env,
        timeout=timeout,
    )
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
        "sec": round(time.time() - t0, 1),
        "payload": payload,
        "tail": out.strip().splitlines()[-15:] if payload is None else [],
    }


@app.function(
    image=quantum_image,
    volumes={MOUNT_PATH: quantum_vol},
    cpu=8.0,
    memory=16384,
    timeout=7200,
)
def decompose() -> dict:
    comp = Path(MOUNT_PATH) / "comp"
    ver = comp / "verifiers/dfthcsos/verify.py"
    pub = Path(MOUNT_PATH) / "public"
    work = Path("/tmp/dc")
    shutil.rmtree(work, ignore_errors=True)

    out: dict[str, dict] = {}

    # ---- public artifact (15 loaders + prvsiyan table) ----
    pub_dir = work / "public/dfthcsos"
    pub_dir.mkdir(parents=True)
    for p in sorted(pub.glob("angle_k_*.kmb"), key=lambda q: int(q.stem.split("_")[-1])):
        shutil.copy2(p, pub_dir / p.name)
    shutil.copy2(pub / "table_prvsiyan.npz", pub_dir / "submission.npz")
    print("=== public artifact ===", flush=True)
    out["public"] = _verify(ver, pub_dir)
    print(
        json.dumps((out["public"]["payload"] or {}).get("resources", {}), indent=1)[:2000],
        flush=True,
    )

    # ---- baseline sample submission ----
    base_src = comp / "sample_submission/dfthcsos"
    if base_src.is_dir():
        base_dir = work / "base/dfthcsos"
        shutil.copytree(base_src, base_dir)
        print("\n=== baseline sample ===", flush=True)
        out["baseline"] = _verify(ver, base_dir)
        print(
            json.dumps((out["baseline"]["payload"] or {}).get("resources", {}), indent=1)[:2000],
            flush=True,
        )

    quantum_vol.commit()
    run_dir = Path(MOUNT_PATH) / "runs/dfthc_decomp"
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / f"decomp_{int(time.time())}.json").write_text(json.dumps(out, indent=2))
    quantum_vol.commit()
    return out


@app.local_entrypoint()
def main():
    res = decompose.remote()
    out = Path("experiments/q011-dfthc-decomposition")
    out.mkdir(parents=True, exist_ok=True)
    (out / "decomp.json").write_text(json.dumps(res, indent=2))

    def terms(tag: str) -> None:
        p = (res.get(tag) or {}).get("payload") or {}
        r = p.get("resources") or {}
        if not r:
            print(f"{tag}: no resources ({p.get('status')})")
            return
        brot = r.get("brot")
        ang_pers = (
            r.get("angles_qubits", 0)
            - r.get("angles_selection_qubits", 0)
            - r.get("angles_persistent_qubits", 0)
        )
        print(f"\n[{tag}] score={p.get('score'):.4g} lambda_eff={r.get('lambda_eff')}")
        print(
            f"  T_total {r.get('toffoli')}: angles {r.get('angles_toffoli')} + outer "
            f"{r.get('outer_state_prep_toffoli')} + inner {r.get('inner_state_prep_toffoli')} "
            f"+ givens {r.get('givens_rotations_toffoli')}"
        )
        print(
            f"  Q_total {r.get('qubits')}: outer_p {r.get('outer_state_prep_persistent_qubits')} "
            f"+ inner_p {r.get('inner_state_prep_persistent_qubits')} "
            f"+ J*brot {r.get('angles_persistent_qubits')} (J*brot={brot}) "
            f"+ max_temp {r.get('temporary_qubits')}"
        )
        print(
            f"  ANGLE circuit: {r.get('angles_qubits')} qubits (cap 128) = selection "
            f"{r.get('angles_selection_qubits')} + persistent "
            f"{r.get('angles_persistent_qubits')} + temp {ang_pers}"
        )
        print(
            f"  workspace candidates: outer_temp {r.get('outer_state_prep_temporary_qubits')}, "
            f"inner_temp {r.get('inner_state_prep_temporary_qubits')}, ang_temp {ang_pers}"
        )

    for tag in ("public", "baseline"):
        terms(tag)
