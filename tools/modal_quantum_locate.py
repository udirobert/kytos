"""q009 step 1 — find the public VQCC artifacts by sha256.

The 33.17 leaderboard plateau is not a technique we can guess our way into; it is
a stack of public files that teams pin by sha256 and reuse. This run downloads
the public Kaggle datasets that host them, verifies every candidate member
against the pinned hashes, and stages the matches on the volume under
`public/` so later runs (and the official verifiers) can use them.

Pinned hashes are taken verbatim from the public reproduction notebook
`goodpjw2008/qcc-dqi-zero-test-cuts-lb-33-17067` (v12, LB 33.17067), which
states its sources: syed3000's generator lines (Apache-2.0), rithvikredrouthu's
invsqrt `d2148a7c` (edited by varianceofx to `bb676b95`), tonylica's DQI
`4b572141`, maoxin123's 3,357-T chemistry loaders, prvsiyan's table `70ace3ef`.

Nothing here trusts a filename: a member is kept only if its SHA-256 matches.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import time
import zipfile
from pathlib import Path

import modal

APP_NAME = "kytos-quantum-locate"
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
    .pip_install("kaggle>=1.7.0", "six", "certifi", "urllib3", "kickmix", "numpy")
)

app = modal.App(APP_NAME)

# sha256 -> destination name (from the reproduction notebook, v12)
PINS = {
    "bb676b95f94c923cc5482f6cd8d457ab5ff3e8180c8f7cfd2c9678335d0ba56b": "invsqrt.kmb",
    "4b5721411adc239f61fc11c773a2358b75dfe7cb15586efae4f0459c77d77e52": "dqi.kmb",
    "d2148a7cd7a4d0a004eca1e7b18f9fd1282df4ed3be4a9aa970842f9119fa307": "invsqrt_parent.kmb",
    "70ace3efe6ee7f12608f8edb6f37751e3916112ef15e9260e5aaece2d7e15105": "table_prvsiyan.npz",
    "508364c75b731ce27291708998d849642cda3d7f07c5990702fff7039936dd1a": "table_maoxin123.npz",
}

# Public datasets that may host these files, most likely first.
CANDIDATES = [
    "manwithacat/vqcc-apache-public-circuits",
    "syed3000/vqcc-own-circuit-portfolio",
    "prvsiyan/vqcc-verified-best-of-circuits-1106a",
    "asteriospanoras/qcc-circuit-atlas",
    "dmitriigluzdov/vqcc-femoco-public-factorization",
    "sigmaborov/qcc-frozen-public-v70-portfolio",
    "malachiwmoody/vqcc-lb-24-7928-public-circuits",
    "samanyu1808/vqcc-credited-public-circuits-syed",
]

LOADER_HASHES = {
    "f2004c1f1d12f4a0028252aa3febd713856d246ff21134ca91a92348c4bf2994": "angle_k_0.kmb",
    "55d06dd8ca615a9347d1f5e7f56995dbfc98271a9e7dcd41afcfa1471322e1ab": "angle_k_1.kmb",
    "ad15e5f7a198103af1fba6af7f36048948395853464b5876191844c8f2c4a539": "angle_k_2.kmb",
    "5ded23f357ebfa0ed1fe639f1cffd92d31957fb3845509d70abbb37c0bac5773": "angle_k_3.kmb",
    "c083539bde81b2b88f377fde85ac3b1ded11d1b2bcda246c59ec6a80597205fd": "angle_k_4.kmb",
    "6596b8f24e9fe2591ae5a9cfd63d3f4ed10d1b740cab1799b91eed55d1350da5": "angle_k_5.kmb",
    "5ea8a2182ae7c70bb6b7f095970b9abe7dde84d8ca4c6940713a75a70655a0cd": "angle_k_6.kmb",
    "f76cbba9b71e0f0601b2e906dd4c698438c1d8be7e65bb858c7f1626f3710c6e": "angle_k_7.kmb",
    "227472385bffce8eb08c31ee93d635755901b29107bb32177885e1b7e212f898": "angle_k_8.kmb",
    "62a3c1d1fb44df40a57df87b0907402fed4e581ec0dfe7f7647b92e75e0d4b3d": "angle_k_9.kmb",
    "6821f925554fec08153670bcc9ff83dc893d8cde72003727139c754b4ebbbbd9": "angle_k_10.kmb",
    "6d8ca06817049162d67d89aaf1ae0fd88acbb7ee984c4c28d222cd14e512ffda": "angle_k_11.kmb",
    "ddde7ec28d025883a9a789f4d313696d61797f26ab20016033362736cdf8bc72": "angle_k_12.kmb",
    "acaee97f692c612dddcac3bc1978f3f58348504fba3881bdd4a6b440aa2ed7e6": "angle_k_13.kmb",
    "5cef55cf6208b2cfd4f52a13b63241b4ce7b5196f9dddfe0349e484030db07cd": "angle_k_14.kmb",
}


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


@app.function(
    image=quantum_image,
    volumes={MOUNT_PATH: quantum_vol},
    secrets=[modal.Secret.from_dict({"KAGGLE_API_TOKEN": _token})] if _token else [],
    cpu=4.0,
    memory=16384,
    timeout=7200,
)
def locate(slugs: list[str] | None = None) -> dict:
    slugs = slugs or CANDIDATES
    token = os.environ.get("KAGGLE_API_TOKEN", "")
    if token:
        kdir = Path.home() / ".kaggle"
        kdir.mkdir(parents=True, exist_ok=True)
        (kdir / "access_token").write_text(token)
        os.chmod(kdir / "access_token", 0o600)

    wanted = dict(PINS)
    wanted.update(LOADER_HASHES)
    staged = Path(MOUNT_PATH) / "public"
    staged.mkdir(parents=True, exist_ok=True)

    found: dict[str, dict] = {}
    attempts = []
    dl_root = Path("/tmp/dl")
    shutil.rmtree(dl_root, ignore_errors=True)
    dl_root.mkdir(parents=True)

    def scan(path: Path, origin: str) -> None:
        """Match a file, or every member of a zip, against the pinned hashes."""
        if path.suffix in (".zip", ".pack"):
            try:
                with zipfile.ZipFile(path) as zf:
                    for info in zf.infolist():
                        if info.is_dir():
                            continue
                        data = zf.read(info)
                        digest = hashlib.sha256(data).hexdigest()
                        if digest in wanted and digest not in found:
                            dst = staged / wanted[digest]
                            dst.write_bytes(data)
                            found[digest] = {
                                "file": wanted[digest],
                                "origin": f"{origin}:{info.filename}",
                                "bytes": len(data),
                            }
                            label = f"{origin}:{info.filename}"
                            print(f"  FOUND {wanted[digest]} <- {label}", flush=True)
            except zipfile.BadZipFile:
                return
            return
        digest = _sha(path)
        if digest in wanted and digest not in found:
            dst = staged / wanted[digest]
            shutil.copy2(path, dst)
            found[digest] = {"file": wanted[digest], "origin": origin, "bytes": path.stat().st_size}
            print(f"  FOUND {wanted[digest]} <- {origin}", flush=True)

    for slug in slugs:
        remaining = [h for h in wanted if h not in found]
        if not remaining:
            break
        t0 = time.time()
        dest = dl_root / slug.replace("/", "__")
        dest.mkdir(parents=True, exist_ok=True)
        print(f"\n=== {slug} (need {len(remaining)} more) ===", flush=True)
        res = subprocess.run(
            ["kaggle", "datasets", "download", "-d", slug, "-p", str(dest), "--unzip"],
            capture_output=True,
            text=True,
            timeout=3600,
        )
        ok = res.returncode == 0
        print(f"  download rc={res.returncode} in {time.time() - t0:.0f}s", flush=True)
        if not ok:
            tail = (res.stdout + res.stderr).strip().splitlines()[-3:]
            print("  " + " | ".join(tail), flush=True)
        n_before = len(found)
        if ok:
            for p in sorted(dest.rglob("*")):
                if p.is_file():
                    scan(p, f"{slug}:{p.relative_to(dest)}")
        attempts.append(
            {
                "slug": slug,
                "rc": res.returncode,
                "new": len(found) - n_before,
                "sec": round(time.time() - t0, 1),
            }
        )
        quantum_vol.commit()
        shutil.rmtree(dest, ignore_errors=True)

    missing = sorted(wanted[h] for h in wanted if h not in found)
    result = {
        "found": {v["file"]: v for v in found.values()},
        "missing": missing,
        "attempts": attempts,
        "staged_dir": str(staged),
        "complete": not missing,
    }
    out = Path(MOUNT_PATH) / "runs/locate"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"locate_{int(time.time())}.json").write_text(json.dumps(result, indent=2))
    (staged / "locate_manifest.json").write_text(json.dumps(result, indent=2))
    quantum_vol.commit()
    print(f"\nfound {len(found)}/{len(wanted)}; missing {missing}", flush=True)
    return result


@app.local_entrypoint()
def main(slugs: str = ""):
    res = locate.remote(slugs=[s for s in slugs.split(",") if s] or None)
    out = Path("experiments/q009-public-artifacts")
    out.mkdir(parents=True, exist_ok=True)
    (out / "locate.json").write_text(json.dumps(res, indent=2))
    print("\n=== LOCATE SUMMARY ===")
    for f, meta in res["found"].items():
        print(f"  {f:24s} {meta['bytes']:>12,} B  <- {meta['origin']}")
    print(f"  missing: {res['missing'] or 'none'}")
    for a in res["attempts"]:
        print(f"  {a['slug']:52s} rc={a['rc']} new={a['new']} {a['sec']}s")
