"""q017 — enumerate the public VQCC circuit corpus instead of rebuilding circuits.

The plateau portfolio is three files, and 106 teams sit on exactly the same
score, which says the field is copying rather than searching. But the files live
in *corpora*, not single submissions: `prvsiyan/vqcc-verified-best-of-circuits`
names itself "best of circuits" and its members sit under `alt_<who>_<version>/`
folders. Our q009 locate step only downloaded the members it was told to look
for by SHA, so the rest of the corpus has never been scored.

That is the orthogonal search space: the leaderboard is a product of three
independent per-task ratios, so one cheaper file is a straight upgrade with no
other work. This run lists what is actually published - versions, folders, files
and sizes - so the next step can score candidates with the official verifier
rather than guessing at constructions.

Costs nothing to run: no verification, no download of circuit payloads, just the
Kaggle metadata listing.
"""

from __future__ import annotations

import csv
import io
import json
import os
import subprocess
import time
from collections import Counter, defaultdict
from pathlib import Path

import modal

APP_NAME = "kytos-quantum-corpus"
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

# Every dataset our locate step tried, plus the search term for fresh ones.
SEEDS = [
    "prvsiyan/vqcc-verified-best-of-circuits-1106a",
    "syed3000/vqcc-own-circuit-portfolio",
    "manwithacat/vqcc-apache-public-circuits",
    "asteriospanoras/qcc-circuit-atlas",
    "dmitriigluzdov/vqcc-femoco-public-factorization",
    "sigmaborov/qcc-frozen-public-v70-portfolio",
    "malachiwmoody/vqcc-lb-24-7928-public-circuits",
    "samanyu1808/vqcc-credited-public-circuits-syed",
]


@app.function(
    image=quantum_image,
    volumes={MOUNT_PATH: quantum_vol},
    secrets=[modal.Secret.from_dict({"KAGGLE_API_TOKEN": _token})] if _token else [],
    cpu=2.0,
    memory=4096,
    timeout=3600,
)
def corpus(search: bool = True) -> dict:
    token = os.environ.get("KAGGLE_API_TOKEN", "")
    if token:
        kdir = Path.home() / ".kaggle"
        kdir.mkdir(parents=True, exist_ok=True)
        (kdir / "access_token").write_text(token)
        os.chmod(kdir / "access_token", 0o600)

    out: dict = {"datasets": {}, "search": [], "errors": []}

    for slug in SEEDS:
        try:
            res = subprocess.run(
                ["kaggle", "datasets", "files", slug, "--csv"],
                capture_output=True,
                text=True,
                timeout=600,
            )
        except subprocess.TimeoutExpired:
            out["errors"].append({"slug": slug, "error": "timeout"})
            continue
        if res.returncode != 0:
            out["errors"].append({"slug": slug, "rc": res.returncode, "tail": res.stderr[-400:]})
            continue
        rows = list(csv.DictReader(io.StringIO(res.stdout)))
        by_task: defaultdict[str, list] = defaultdict(list)
        folders: Counter[str] = Counter()
        for r in rows:
            name = r.get("name") or r.get("fileName") or ""
            size = int(r.get("totalBytes") or r.get("size") or 0)
            parts = name.split("/")
            task = next((p for p in parts if p in ("invsqrt", "dqi", "dfthcsos")), None)
            folder = parts[0] if len(parts) > 1 else ""
            if task:
                by_task[task].append({"name": name, "bytes": size})
            folders[folder] += 1
        out["datasets"][slug] = {
            "n_files": len(rows),
            "n_folders": len(folders),
            "folders": dict(folders.most_common(40)),
            "by_task": {
                t: {
                    "count": len(v),
                    "bytes": sum(x["bytes"] for x in v),
                    "sample": [x["name"] for x in v[:4]],
                }
                for t, v in by_task.items()
            },
        }
        print(
            f"{slug}: {len(rows)} files, {len(folders)} folders, "
            f"tasks { {t: len(v) for t, v in by_task.items()} }",
            flush=True,
        )

    if search:
        res = subprocess.run(
            ["kaggle", "datasets", "list", "-s", "vqcc", "--csv", "-v"],
            capture_output=True,
            text=True,
            timeout=600,
        )
        if res.returncode == 0:
            for r in csv.DictReader(io.StringIO(res.stdout)):
                out["search"].append(
                    {
                        "ref": r.get("ref") or r.get("dataset"),
                        "version": r.get("versionNumber"),
                        "lastUpdated": r.get("lastUpdated"),
                        "downloads": r.get("downloadCount") or r.get("totalDownloads"),
                    }
                )
        else:
            out["errors"].append({"search": "failed", "tail": res.stderr[-400:]})
        res2 = subprocess.run(
            ["kaggle", "datasets", "list", "-s", "quantum circuit compilation", "--csv", "-v"],
            capture_output=True,
            text=True,
            timeout=600,
        )
        if res2.returncode == 0:
            for r in csv.DictReader(io.StringIO(res2.stdout)):
                out["search"].append(
                    {
                        "ref": r.get("ref") or r.get("dataset"),
                        "version": r.get("versionNumber"),
                        "lastUpdated": r.get("lastUpdated"),
                        "downloads": r.get("downloadCount") or r.get("totalDownloads"),
                    }
                )

    run_dir = Path(MOUNT_PATH) / "runs/corpus"
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / f"corpus_{int(time.time())}.json").write_text(json.dumps(out, indent=2))
    quantum_vol.commit()
    return out


@app.local_entrypoint()
def main():
    res = corpus.remote()
    out = Path("experiments/q017-corpus")
    out.mkdir(parents=True, exist_ok=True)
    (out / "corpus.json").write_text(json.dumps(res, indent=2))
    for slug, v in res["datasets"].items():
        print(f"\n== {slug}: {v['n_files']} files, {v['n_folders']} folders")
        for t, d in v["by_task"].items():
            print(f"   {t}: {d['count']} files, {d['bytes'] / 1e6:.1f} MB")
        print("   folders:", list(v["folders"])[:12])
    print("\n== search results ==")
    for r in res["search"]:
        print(f"   {r['ref']}  v{r['version']}  {r['lastUpdated']}  dl={r['downloads']}")
    if res["errors"]:
        print("\nerrors:", json.dumps(res["errors"], indent=1)[:1500])
