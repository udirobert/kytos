import json
import os
import shutil
import subprocess
from pathlib import Path
import modal

vol = modal.Volume.from_name("kytos-quantum")
img = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("curl", "unzip")
    .pip_install("kaggle>=1.7.0", "six", "certifi", "urllib3")
)
app = modal.App("kytos-quantum-atlas-csv")


def _token():
    env = Path(__file__).resolve().parents[1] / ".env"
    for line in env.read_text().splitlines() if env.exists() else []:
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            if k.strip() == "KAGGLE_API_TOKEN":
                return v.strip().strip("\"'")
    return ""


@app.function(image=img, volumes={"/quantum-vol": vol}, cpu=4.0, memory=8192, timeout=3600)
def dump(token: str) -> dict:
    if token:
        kd = Path.home() / ".kaggle"
        kd.mkdir(parents=True, exist_ok=True)
        (kd / "access_token").write_text(token)
        os.chmod(kd / "access_token", 0o600)
    dest = Path("/tmp/a")
    shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True)
    r = subprocess.run(
        [
            "kaggle",
            "datasets",
            "download",
            "-d",
            "asteriospanoras/qcc-circuit-atlas",
            "-p",
            str(dest),
            "--unzip",
        ],
        capture_output=True,
        text=True,
        timeout=1800,
    )
    out = {"rc": r.returncode, "err": r.stderr[-300:], "files": []}
    out["top"] = [
        (p.name, p.is_dir(), (p.stat().st_size if p.is_file() else len(list(p.iterdir()))))
        for p in sorted(dest.iterdir())
    ]
    for p in sorted(dest.rglob("*")):
        if p.is_file() and p.suffix.lower() in (".csv", ".md", ".json", ".txt"):
            rel = str(p.relative_to(dest))
            txt = p.read_text(errors="replace")
            out["files"].append(
                {
                    "path": rel,
                    "bytes": p.stat().st_size,
                    "head": txt[:3000] if p.stat().st_size < 3_000_000 else txt[:1500],
                    "lines": txt.count("\n"),
                }
            )
    tdir = Path("/quantum-vol/corpus/atlas")
    shutil.rmtree(tdir, ignore_errors=True)
    tdir.mkdir(parents=True)
    for p in sorted(dest.rglob("*")):
        if p.is_file() and p.suffix.lower() in (".csv", ".md") and p.stat().st_size < 8_000_000:
            d = tdir / p.relative_to(dest)
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, d)
    vol.commit()
    return out


@app.local_entrypoint()
def main():
    r = dump.remote(_token())
    Path("experiments/q018-atlas").mkdir(parents=True, exist_ok=True)
    Path("experiments/q018-atlas/atlas_files.json").write_text(json.dumps(r, indent=2))
    print("rc", r["rc"], r["err"])
    print("top:", r["top"])
    for f in r["files"]:
        print(f"\n=== {f['path']} ({f['bytes']:,} bytes, {f['lines']} lines) ===")
        print(f["head"][:1400])
