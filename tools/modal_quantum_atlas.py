"""q018 — read the atlas metadata: what does the field already know is best?

q017b inventoried 334 unique published circuit files across five live datasets,
including `asteriospanoras/qcc-circuit-atlas` (curated: `best/`, `frontier/`,
`circuits.csv`, `public_manifest.csv`, `families.csv`, `sources.csv`) and
`syed3000/vqcc-own-circuit-portfolio` (2,936 invsqrt files plus a generator tree
with COMPARISON.md and verification_summary.json).

Before any verification spend, the atlas's own tables answer the question
directly: the best *known* cost per task, and which candidates the field has
already scored and rejected. A frontier folder literally named
`qcc_28_23837_submission` is a 28.23837 leaderboard probe, i.e. a failure - worth
knowing so we do not re-verify it.

This run pulls only small metadata files (<512 KB, csv/md/json/txt) and prints
them, so the next step can spend verifier time on the few candidates that the
published record does not already rule out.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from pathlib import Path

import modal

APP_NAME = "kytos-quantum-atlas"
VOLUME_NAME = "kytos-quantum"
MOUNT_PATH = "/quantum-vol"

quantum_vol = modal.Volume.from_name(VOLUME_NAME)


def _creds() -> dict:
    out = {}
    env = Path(__file__).resolve().parents[1] / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip().strip("\"'")
    return out


_token = _creds().get("KAGGLE_API_TOKEN") or os.environ.get("KAGGLE_API_TOKEN", "")

quantum_image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("curl", "unzip")
    .pip_install("kaggle>=1.7.0", "six", "certifi", "urllib3")
)

app = modal.App(APP_NAME)

SLUGS = [
    "asteriospanoras/qcc-circuit-atlas",
    "syed3000/vqcc-own-circuit-portfolio",
]

KEYWORDS = (
    "manifest",
    "best",
    "frontier",
    "score",
    "readme",
    "comparison",
    "families",
    "sources",
    "verification",
    "summary",
    "circuits",
    "leaderboard",
)
MAX_BYTES = 512 * 1024


@app.function(
    image=quantum_image,
    volumes={MOUNT_PATH: quantum_vol},
    secrets=[modal.Secret.from_dict({"KAGGLE_API_TOKEN": _token})] if _token else [],
    cpu=4.0,
    memory=8192,
    timeout=7200,
)
def atlas() -> dict:
    token = os.environ.get("KAGGLE_API_TOKEN", "")
    if token:
        kdir = Path.home() / ".kaggle"
        kdir.mkdir(parents=True, exist_ok=True)
        (kdir / "access_token").write_text(token)
        os.chmod(kdir / "access_token", 0o600)

    out: dict = {"datasets": {}, "errors": []}
    store = Path(MOUNT_PATH) / "corpus/meta"

    for slug in SLUGS:
        dest = Path("/tmp/dl") / slug.replace("/", "__")
        shutil.rmtree(dest, ignore_errors=True)
        dest.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        res = subprocess.run(
            ["kaggle", "datasets", "download", "-d", slug, "-p", str(dest), "--unzip"],
            capture_output=True,
            text=True,
            timeout=3600,
        )
        if res.returncode != 0:
            out["errors"].append({"slug": slug, "tail": res.stderr[-300:]})
            continue

        meta_files = []
        for p in sorted(dest.rglob("*")):
            if not p.is_file():
                continue
            rel = str(p.relative_to(dest))
            low = rel.lower()
            if p.stat().st_size > MAX_BYTES:
                continue
            if not low.endswith((".csv", ".md", ".json", ".txt", ".tsv")):
                continue
            if not any(k in low for k in KEYWORDS):
                continue
            meta_files.append({"path": rel, "bytes": p.stat().st_size})

        # copy them onto the volume so they survive
        tdir = store / slug.replace("/", "__")
        shutil.rmtree(tdir, ignore_errors=True)
        tdir.mkdir(parents=True, exist_ok=True)
        for m in meta_files:
            src = dest / m["path"]
            dst = tdir / m["path"]
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)

        out["datasets"][slug] = {
            "sec": round(time.time() - t0, 1),
            "n_meta": len(meta_files),
            "meta": meta_files[:80],
        }
        print(f"{slug}: {len(meta_files)} metadata files in {time.time() - t0:.0f}s", flush=True)
        for m in meta_files[:40]:
            print(f"   {m['bytes']:>8,}  {m['path']}", flush=True)
        shutil.rmtree(dest, ignore_errors=True)

    quantum_vol.commit()
    return out


@app.local_entrypoint()
def main():
    res = atlas.remote()
    out = Path("experiments/q018-atlas")
    out.mkdir(parents=True, exist_ok=True)
    (out / "atlas_meta.json").write_text(json.dumps(res, indent=2))
    for slug, v in res["datasets"].items():
        print(f"\n== {slug}: {v['n_meta']} meta files")
        for m in v["meta"]:
            print(f"   {m['bytes']:>8,}  {m['path']}")
    if res["errors"]:
        print("\nerrors:", json.dumps(res["errors"], indent=1)[:800])
