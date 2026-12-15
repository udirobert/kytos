"""Assemble the BMB submission bundle locally from the Modal volume.

Pulls bmb-bundle/evidence/*.npz (evidence slices only — *.truth.npz dev
files are NOT shipped) into tools/bmb/final_model/evidence/, then writes
bundle_manifest.json recording every shipped payload file's size + sha256 for
the audit trail. The manifest does not hash itself; a self-referential sha256
cannot be stable. predict.py + method.md already live in final_model/.

Run:
  python3 tools/bmb/package_bundle.py
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
import time
from pathlib import Path

BUNDLE = Path(__file__).resolve().parent / "final_model"
EVID = BUNDLE / "evidence"
VOL = "kytos-vcc"
VOL_DIR = "bmb-bundle/evidence"


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    EVID.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(["modal", "volume", "get", VOL, VOL_DIR, td, "--force"], check=True)
        src = Path(td) / "evidence"
        shipped = []
        for p in sorted(src.glob("*.npz")):
            if p.name.endswith(".truth.npz"):
                continue  # dev-only measured deltas — never shipped
            dst = EVID / p.name
            dst.write_bytes(p.read_bytes())
            shipped.append(dst)

    entries = []
    for p in sorted(BUNDLE.rglob("*")):
        if p.is_file() and p.name != "bundle_manifest.json" and "__pycache__" not in str(p):
            entries.append(
                {
                    "path": str(p.relative_to(BUNDLE)),
                    "bytes": p.stat().st_size,
                    "sha256": _sha(p),
                }
            )
    manifest = {
        "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "evidence": [e["path"] for e in entries if e["path"].startswith("evidence/")],
        "total_bytes": sum(e["bytes"] for e in entries),
        "files": entries,
    }
    (BUNDLE / "bundle_manifest.json").write_text(json.dumps(manifest, indent=2))
    print(json.dumps({k: v for k, v in manifest.items() if k != "files"}, indent=2))


if __name__ == "__main__":
    main()
