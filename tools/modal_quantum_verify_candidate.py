"""q020 — full official verification of the neglected 39-qubit invsqrt.

q019 screened every published invsqrt circuit with the verifier's own cost
formula (Q * (Toffolis + T/4)) and found one nobody shipped:

    alt_tony_0023/invsqrt.kmb   Q=39  Toffoli 1452  T-like 1   static 56,637.75
    ours (bb676b95, shipped)    Q=37  Toffoli 1553  T-like 10  static 57,553.50

Six percent fewer gates for two more qubits nets ~1.6% on the task. Two things
that screen cannot tell us, and this run measures instead: whether the circuit
actually passes at 2^-24 over the full 3,133,452-point domain, and what the
per-shot executed count is (HMR repeats inflate ours from 57,553 static to
60,927 verified, i.e. 1.0586x).

A verified score below 60,927.5774 replaces a file in the portfolio with no
other work: the leaderboard score is a product of three independent ratios.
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

APP_NAME = "kytos-quantum-verify-candidate"
VOLUME_NAME = "kytos-quantum"
MOUNT_PATH = "/quantum-vol"

quantum_vol = modal.Volume.from_name(VOLUME_NAME)

quantum_image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("build-essential", "curl", "unzip")
    .pip_install("kaggle>=1.7.0", "six", "certifi", "urllib3", "kickmix", "numpy", "scipy")
)

app = modal.App(APP_NAME)

CHAMPION = 60927.57739905387
DATASET = "prvsiyan/vqcc-verified-best-of-circuits-1106a"
MEMBER = "alt_tony_0023/alt_tony_0023/invsqrt.kmb"


def _token() -> str:
    env = Path(__file__).resolve().parents[1] / ".env"
    for line in env.read_text().splitlines() if env.exists() else []:
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            if k.strip() == "KAGGLE_API_TOKEN":
                return v.strip().strip("\"'")
    return ""


@app.function(
    image=quantum_image,
    volumes={MOUNT_PATH: quantum_vol},
    cpu=16.0,
    memory=32768,
    timeout=14400,
)
def verify(token: str, member: str = MEMBER, salt: str = "") -> dict:
    if token:
        kd = Path.home() / ".kaggle"
        kd.mkdir(parents=True, exist_ok=True)
        (kd / "access_token").write_text(token)
        os.chmod(kd / "access_token", 0o600)

    work = Path("/tmp/cand")
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    r = subprocess.run(
        ["kaggle", "datasets", "download", "-d", DATASET, "-p", str(work), "--unzip"],
        capture_output=True,
        text=True,
        timeout=3600,
    )
    out: dict = {"download_rc": r.returncode, "member": member}
    if r.returncode != 0:
        out["download_tail"] = r.stderr[-400:]
        return out

    src = work / member
    out["found"] = src.exists()
    if not src.exists():
        return out
    cand = work / "candidate.kmb"
    shutil.copy2(src, cand)
    out["bytes"] = cand.stat().st_size

    # keep the candidate on the volume for the eventual portfolio build
    keep = Path(MOUNT_PATH) / "candidates"
    keep.mkdir(parents=True, exist_ok=True)
    shutil.copy2(cand, keep / "invsqrt_tony_0023.kmb")

    comp = Path(MOUNT_PATH) / "comp"
    ver = comp / "verifiers/invsqrt/verify_submission_invsqrt.py"
    env = dict(os.environ)
    env["PYTHONPATH"] = str(comp / "verifiers")

    t0 = time.time()
    cmd = [sys.executable, str(ver), str(cand)]
    if salt:
        cmd += ["--salt", salt]
    res = subprocess.run(cmd, capture_output=True, text=True, cwd=ver.parent, env=env, timeout=7200)
    elapsed = round(time.time() - t0, 1)
    text = res.stdout + res.stderr
    payload = None
    dec = json.JSONDecoder()
    for i, ch in enumerate(text):
        if ch == "{":
            try:
                obj, _ = dec.raw_decode(text[i:])
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict) and "status" in obj:
                payload = obj
    out.update(
        {
            "rc": res.returncode,
            "sec": elapsed,
            "salt": salt,
            "payload": payload,
            "tail": text.strip().splitlines()[-25:] if payload is None else [],
        }
    )
    if payload:
        score = float(payload.get("score") or 0.0)
        out["champion"] = CHAMPION
        out["ratio_vs_champion"] = CHAMPION / score if score else None
        out["geomean_if_swapped"] = 33.17029 * (CHAMPION / score) ** (1 / 3) if score else None
    quantum_vol.commit()
    return out


@app.local_entrypoint()
def main():
    res = verify.remote(_token())
    out = Path("experiments/q020-tony39-verify")
    out.mkdir(parents=True, exist_ok=True)
    (out / f"verify{('_' + res.get('salt')) if res.get('salt') else ''}.json").write_text(
        json.dumps(res, indent=2)
    )
    print(json.dumps({k: v for k, v in res.items() if k != "payload"}, indent=1)[:2500])
    p = res.get("payload") or {}
    if p:
        print("\nOFFICIAL RESULT")
        for k in (
            "status",
            "score",
            "num_qubits",
            "toffoli_count",
            "toffoli_equivalent",
            "max_toffoli_count",
            "worst_error_over_tolerance",
            "t_count",
            "eps_tolerance_used",
            "reason",
        ):
            if k in p:
                print(f"   {k} = {p[k]}")
        print(
            f"\n   champion {CHAMPION:,.4f} -> candidate {float(p.get('score', 0)):,.4f}"
            f"  ratio x{res.get('ratio_vs_champion'):.4f}"
            f"  geomean -> {res.get('geomean_if_swapped'):.4f}"
        )
