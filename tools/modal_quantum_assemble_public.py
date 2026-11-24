"""q009 step 3 — pack the verified public trio into a submission.zip.

Builds the archive in the competition's layout from the *verified* files staged
under `/quantum-vol/public/`:

    submission.zip
      invsqrt.kmb            (sha bb676b95, scored 60,927.58)
      dqi.kmb                (sha 4b572141, scored 3.0504e11)
      dfthcsos/
        angle_k_0.kmb ... angle_k_14.kmb   (maoxin123 3,357-T loaders)
        submission.npz                     (prvsiyan table, 70ace3ef)

This only builds the artifact. It does not submit — that is a separate,
explicitly authorised step.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import time
import zipfile
from pathlib import Path

import modal

APP_NAME = "kytos-quantum-assemble-public"
VOLUME_NAME = "kytos-quantum"
MOUNT_PATH = "/quantum-vol"

quantum_vol = modal.Volume.from_name(VOLUME_NAME)

quantum_image = modal.Image.debian_slim(python_version="3.12").pip_install("numpy")

app = modal.App(APP_NAME)


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


@app.function(
    image=quantum_image,
    volumes={MOUNT_PATH: quantum_vol},
    cpu=2.0,
    memory=8192,
    timeout=3600,
)
def assemble(label: str = "q009_public_trio") -> dict:
    pub = Path(MOUNT_PATH) / "public"
    work = Path("/tmp/stage")
    shutil.rmtree(work, ignore_errors=True)
    (work / "dfthcsos").mkdir(parents=True)

    required = {
        "invsqrt.kmb": pub / "invsqrt.kmb",
        "dqi.kmb": pub / "dqi.kmb",
        "dfthcsos/submission.npz": pub / "table_prvsiyan.npz",
    }
    for name in required:
        src = required[name]
        if not src.exists():
            raise FileNotFoundError(f"missing {src} — run modal_quantum_locate.py first")

    manifest = {"members": {}, "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    shutil.copy2(required["invsqrt.kmb"], work / "invsqrt.kmb")
    shutil.copy2(required["dqi.kmb"], work / "dqi.kmb")
    shutil.copy2(required["dfthcsos/submission.npz"], work / "dfthcsos/submission.npz")

    loaders = sorted(pub.glob("angle_k_*.kmb"), key=lambda p: int(p.stem.split("_")[-1]))
    if not loaders:
        raise FileNotFoundError("no angle_k_*.kmb loaders staged")
    for p in loaders:
        shutil.copy2(p, work / "dfthcsos" / p.name)
    print(f"staged {len(loaders)} angle circuits + 2 single-task circuits", flush=True)

    out_dir = Path(MOUNT_PATH) / "submissions"
    out_dir.mkdir(parents=True, exist_ok=True)
    zip_path = out_dir / f"{label}.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for p in sorted(work.rglob("*")):
            if p.is_file():
                arc = str(p.relative_to(work))
                zf.write(p, arc)
                manifest["members"][arc] = {"bytes": p.stat().st_size, "sha256": _sha(p)}

    size = zip_path.stat().st_size
    manifest.update(
        {
            "zip_path": str(zip_path),
            "zip_bytes": size,
            "zip_mb": round(size / 2**20, 1),
            "zip_sha256": _sha(zip_path),
            "n_members": len(manifest["members"]),
            "expected_score": {
                "invsqrt_ratio": 34.0178,
                "dqi_ratio": 80.1185,
                "dfthcsos_ratio": 13.3642,
                "geomean": 33.148,
                "source": "experiments/q009-public-artifacts/verify.json",
            },
            "attribution": [
                "invsqrt bb676b95: rithvikredrouthu (d2148a7c), edit by varianceofx",
                "dqi 4b572141: tonylica",
                "chemistry loaders: maoxin123; table: prvsiyan (70ace3ef)",
                "generator lines / packaging: syed3000, Apache-2.0",
            ],
            "submitted": False,
        }
    )
    (out_dir / f"{label}_manifest.json").write_text(json.dumps(manifest, indent=2))
    quantum_vol.commit()
    print(
        f"wrote {zip_path} ({manifest['zip_mb']} MB, {manifest['n_members']} members)",
        flush=True,
    )
    return manifest


@app.local_entrypoint()
def main(label: str = "q009_public_trio"):
    res = assemble.remote(label=label)
    out = Path("experiments/q009-public-artifacts")
    out.mkdir(parents=True, exist_ok=True)
    (out / "assemble_manifest.json").write_text(json.dumps(res, indent=2))
    print("\n=== SUBMISSION ZIP (built, NOT submitted) ===")
    print(f"  {res['zip_path']}")
    print(f"  {res['zip_mb']} MB · {res['n_members']} members · sha {res['zip_sha256'][:16]}…")
    print(f"  expected leaderboard geomean: {res['expected_score']['geomean']}")
