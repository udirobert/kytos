"""q017b — inventory the live public corpus: every candidate file, hashed.

q017 listed 40 published VQCC datasets and showed the field has kept moving since
our Nov-6 snapshot: `manwithacat/vqcc-apache-public-circuits` was updated the same
day we ran it (2026-11-24) and has 255k downloads, `prvsiyan/vqcc-verified-best-of`
2026-11-23, `syed3000/vqcc-own-circuit-portfolio` 2026-11-20. Our portfolio is
built from the 1106 snapshot.

The leaderboard is a product of three independent per-task ratios, so one cheaper
file is a straight upgrade. This run downloads the live datasets, walks the tree,
and records every invsqrt / dqi / dfthcsos candidate with its size and sha256, so
the next step can verify the best of each instead of guessing.

Payloads are deleted after hashing: only the inventory is kept on the volume.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

import modal

APP_NAME = "kytos-quantum-inventory"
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

# the live ones first: recent updates and the largest audiences
SLUGS = [
    "manwithacat/vqcc-apache-public-circuits",
    "prvsiyan/vqcc-verified-best-of-circuits-1106a",
    "syed3000/vqcc-own-circuit-portfolio",
    "asteriospanoras/qcc-circuit-atlas",
    "manwithacat/vqcc-hedge-wizardry",
    "manwithacat/vqcc-loader-workbench",
]

TASKS = ("invsqrt", "dqi", "dfthcsos")


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


@app.function(
    image=quantum_image,
    volumes={MOUNT_PATH: quantum_vol},
    secrets=[modal.Secret.from_dict({"KAGGLE_API_TOKEN": _token})] if _token else [],
    cpu=4.0,
    memory=8192,
    timeout=7200,
)
def inventory(slugs: list[str] | None = None) -> dict:
    token = os.environ.get("KAGGLE_API_TOKEN", "")
    if token:
        kdir = Path.home() / ".kaggle"
        kdir.mkdir(parents=True, exist_ok=True)
        (kdir / "access_token").write_text(token)
        os.chmod(kdir / "access_token", 0o600)

    slugs = slugs or SLUGS
    out: dict = {"datasets": {}, "errors": [], "files": []}

    for slug in slugs:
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
            out["errors"].append({"slug": slug, "rc": res.returncode, "tail": res.stderr[-400:]})
            shutil.rmtree(dest, ignore_errors=True)
            continue

        entries = []
        for p in sorted(dest.rglob("*")):
            if not p.is_file():
                continue
            rel = str(p.relative_to(dest))
            size = p.stat().st_size
            task = next((t for t in TASKS if t in rel), None)
            entry = {
                "dataset": slug,
                "path": rel,
                "bytes": size,
                "task": task,
                "name": p.name,
                "sha256": _sha256(p) if size < (1 << 31) else None,
            }
            entries.append(entry)
            if task:
                out["files"].append(entry)
        out["datasets"][slug] = {
            "n_files": len(entries),
            "bytes": sum(e["bytes"] for e in entries),
            "sec": round(time.time() - t0, 1),
            "top_dirs": sorted({e["path"].split("/")[0] for e in entries})[:20],
            "task_counts": {t: sum(1 for e in entries if e["task"] == t) for t in TASKS},
        }
        print(
            f"{slug}: {len(entries)} files, {out['datasets'][slug]['bytes'] / 1e6:.0f} MB, "
            f"tasks {out['datasets'][slug]['task_counts']}",
            flush=True,
        )
        shutil.rmtree(dest, ignore_errors=True)

    run_dir = Path(MOUNT_PATH) / "runs/inventory"
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / f"inventory_{int(time.time())}.json").write_text(json.dumps(out, indent=2))
    quantum_vol.commit()
    return out


@app.local_entrypoint()
def main():
    res = inventory.remote()
    out = Path("experiments/q017-corpus")
    out.mkdir(parents=True, exist_ok=True)
    (out / "inventory.json").write_text(json.dumps(res, indent=2))
    for slug, v in res["datasets"].items():
        print(f"\n== {slug}: {v['n_files']} files {v['bytes'] / 1e6:.0f} MB {v['task_counts']}")
        print("   dirs:", v["top_dirs"][:10])
    seen = {}
    for f in res["files"]:
        if f["task"] and f["sha256"]:
            seen.setdefault(f["sha256"], []).append(f)
    print(f"\nunique task files: {len(seen)}")
    for sha, fs in sorted(seen.items(), key=lambda kv: (kv[1][0]["task"] or "", kv[1][0]["bytes"]))[
        :60
    ]:
        f = fs[0]
        who = f["dataset"].split("/")[0]
        print(f"   {f['task']:9} {f['bytes']:>10,}  {sha[:12]}  {who}/{f['path']}")
    if res["errors"]:
        print("\nerrors:", json.dumps(res["errors"], indent=1)[:1200])
