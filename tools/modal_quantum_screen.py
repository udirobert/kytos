"""q019 — score every published invsqrt circuit with the exact cost model.

invsqrt is the highest-value task per unit (score = Q * C, C = Toffolis + T/4)
and the corpus publishes thousands of candidates: syed3000's portfolio alone held
2,936 invsqrt files, and the prvsiyan 1106 bundle has a dozen lineage variants.
Our q009 locate step staged only two of them (the 62-qubit parent and the
37-qubit champion we shipped).

This screens them all statically - num_qubits from the register layout,
Toffoli-like and T-like counts from the operation statistics - which is exact for
ranking because the verifier's C is those same counts plus per-shot HMR repeats
(a ~6% inflation that applies to every candidate). The best few then get a full
official verify.

Ranking is on Q * (toffoli + t_like/4), the verifier's own formula. Anything
below 60,927.58 (our shipped champion, 37 qubits at C = 1,646.69) is a straight
upgrade to the portfolio with no other work.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from pathlib import Path

import modal

APP_NAME = "kytos-quantum-screen"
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
CHAMPION_Q = 37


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
    cpu=8.0,
    memory=16384,
    timeout=7200,
)
def screen(token: str, slugs: list[str], limit: int = 4000) -> dict:
    import kickmix as km

    if token:
        kd = Path.home() / ".kaggle"
        kd.mkdir(parents=True, exist_ok=True)
        (kd / "access_token").write_text(token)
        os.chmod(kd / "access_token", 0o600)

    rows: list[dict] = []
    errors: list[dict] = []
    seen: set[str] = set()

    for slug in slugs:
        dest = Path("/tmp/dl") / slug.replace("/", "__")
        shutil.rmtree(dest, ignore_errors=True)
        dest.mkdir(parents=True, exist_ok=True)
        r = subprocess.run(
            ["kaggle", "datasets", "download", "-d", slug, "-p", str(dest), "--unzip"],
            capture_output=True,
            text=True,
            timeout=3600,
        )
        if r.returncode != 0:
            errors.append({"slug": slug, "tail": r.stderr[-200:]})
            continue

        cands = [
            p
            for p in dest.rglob("*")
            if p.is_file() and p.suffix == ".kmb" and "invsqrt" in str(p.relative_to(dest))
        ]
        print(f"{slug}: {len(cands)} invsqrt candidates", flush=True)
        for p in sorted(cands)[:limit]:
            rel = str(p.relative_to(dest))
            try:
                c = km.Circuit.from_file(str(p))
                st = c.operation_statistics()
                q = int(c.num_qubits)
                tof = int(st.num_toffoli_like)
                tl = int(st.num_t_like)
                cost = q * (tof + tl / 4.0)
                key = f"{q}:{tof}:{tl}"
                rows.append(
                    {
                        "dataset": slug,
                        "path": rel,
                        "bytes": p.stat().st_size,
                        "qubits": q,
                        "toffoli": tof,
                        "t_like": tl,
                        "static_cost": cost,
                        "ratio_vs_champion": CHAMPION / cost if cost else None,
                        "dupe": key in seen,
                    }
                )
                seen.add(key)
            except Exception as exc:  # noqa: BLE001
                errors.append({"path": rel, "err": f"{type(exc).__name__}: {exc}"[:150]})
        shutil.rmtree(dest, ignore_errors=True)

    rows.sort(key=lambda r: r["static_cost"])
    out = {
        "champion_static_ref": {"score": CHAMPION, "qubits": CHAMPION_Q, "cost": 1646.6875},
        "n_scored": len(rows),
        "n_errors": len(errors),
        "n_distinct_layouts": len(seen),
        "best": rows[:40],
        "qubits_histogram": {},
        "errors": errors[:10],
    }
    from collections import Counter

    out["qubits_histogram"] = dict(Counter(r["qubits"] for r in rows).most_common(20))

    run_dir = Path(MOUNT_PATH) / "runs/screen"
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / f"screen_{int(time.time())}.json").write_text(json.dumps(out, indent=2))
    quantum_vol.commit()
    return out


@app.local_entrypoint()
def main():
    res = screen.remote(
        _token(),
        [
            "syed3000/vqcc-own-circuit-portfolio",
            "prvsiyan/vqcc-verified-best-of-circuits-1106a",
            "asteriospanoras/qcc-circuit-atlas",
            "manwithacat/vqcc-hedge-wizardry",
        ],
    )
    out = Path("experiments/q019-invsqrt-screen")
    out.mkdir(parents=True, exist_ok=True)
    (out / "screen.json").write_text(json.dumps(res, indent=2))
    print(
        f"scored {res['n_scored']} invsqrt candidates, {res['n_errors']} errors, "
        f"{res['n_distinct_layouts']} distinct (q,tof,t) layouts"
    )
    print("qubits histogram:", res["qubits_histogram"])
    print(f"\nbest by static Q*(T+t/4), champion = {CHAMPION:,.2f}")
    for r in res["best"][:20]:
        print(
            f"  {r['static_cost']:>10,.1f}  Q={r['qubits']:>3} T={r['toffoli']:>5} "
            f"t={r['t_like']:>3}  x{r['ratio_vs_champion']:.3f}  "
            f"{r['dataset'].split('/')[0]:14} {r['path'][:60]}"
        )
