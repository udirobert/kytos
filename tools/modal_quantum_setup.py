"""Modal setup runner for Google Verifiable Quantum Circuit Compilation.

This job:
1. Mounts/creates the Modal Volume 'kytos-quantum' at /quantum-vol.
2. Authenticates with Kaggle using KAGGLE_API_TOKEN.
3. Downloads the official competition dataset (google-verifiable-quantum-circuit-compilation).
4. Unpacks and inventories baseline circuits and verifiers:
   - invsqrt.kmb
   - dqi.kmb
   - dfthcsos/
5. Reproduces baseline costs across the three benchmarks.
6. Runs the fast (~20 sec) verification smoke test on invsqrt (--max-x 65536).
7. Persists volume state for the subsequent agentic search loop.

Run:
    python tools/modal_quantum_setup.py
    # or
    modal run tools/modal_quantum_setup.py
"""

from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path

import modal

APP_NAME = "kytos-quantum-setup"
VOLUME_NAME = "kytos-quantum"
MOUNT_PATH = "/quantum-vol"


# Helper to read .env
def get_env_credentials() -> dict[str, str]:
    creds = {}
    env_file = Path(__file__).resolve().parents[1] / ".env"
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                creds[k.strip()] = v.strip().strip("\"'")
    return creds


creds = get_env_credentials()
kaggle_token = creds.get("KAGGLE_API_TOKEN") or os.environ.get("KAGGLE_API_TOKEN", "")

# Modal Volume
quantum_vol = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)

# Container image with C++20, Python 3.12, kickmix, qualtran, kaggle
quantum_image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("git", "curl", "build-essential", "unzip", "cmake", "ninja-build")
    .pip_install(
        "kaggle>=1.7.0",
        "kagglehub",
        "kickmix",
        "qualtran",
        "numpy",
        "scipy",
        "sympy",
        "networkx",
        "pytest",
    )
)

secret_dict = {}
if kaggle_token:
    secret_dict["KAGGLE_API_TOKEN"] = kaggle_token

quantum_secret = modal.Secret.from_dict(secret_dict) if secret_dict else None

app = modal.App(APP_NAME)


@app.function(
    image=quantum_image,
    volumes={MOUNT_PATH: quantum_vol},
    secrets=[quantum_secret] if quantum_secret else [],
    cpu=8.0,
    memory=32768,
    timeout=3600,
)
def setup_competition_and_smoke_test() -> dict:
    """Download competition files, reproduce baseline costs, and execute smoke test."""
    t0 = time.time()
    results = {
        "status": "pending",
        "volume": VOLUME_NAME,
        "mount_path": MOUNT_PATH,
        "steps": [],
    }

    comp_dir = Path(MOUNT_PATH) / "comp"
    comp_dir.mkdir(parents=True, exist_ok=True)
    runs_dir = Path(MOUNT_PATH) / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)

    # 1. Setup Kaggle credentials
    token = os.environ.get("KAGGLE_API_TOKEN", "")
    if token:
        kaggle_dir = Path.home() / ".kaggle"
        kaggle_dir.mkdir(parents=True, exist_ok=True)
        token_path = kaggle_dir / "access_token"
        token_path.write_text(token.strip())
        token_path.chmod(0o600)
        results["steps"].append({"step": "kaggle_auth", "status": "ok"})
    else:
        results["steps"].append({"step": "kaggle_auth", "status": "missing_token"})

    # 2. Check/Download competition dataset
    if (
        not (comp_dir / "sample_submission/invsqrt.kmb").exists()
        and not (comp_dir / "invsqrt.kmb").exists()
    ):
        print("Checking competition files list...")
        res_files = subprocess.run(
            [
                "kaggle",
                "competitions",
                "files",
                "-c",
                "google-verifiable-quantum-circuit-compilation",
            ],
            capture_output=True,
            text=True,
        )
        print("Kaggle files stdout:\n", res_files.stdout)

        # Try downloading via python KaggleApi or per-file download
        from kaggle.api.kaggle_api_extended import KaggleApi

        api = KaggleApi()
        api.authenticate()

        # Let's try downloading all competition files
        try:
            print("Attempting api.competition_download_files...")
            api.competition_download_files(
                "google-verifiable-quantum-circuit-compilation",
                path=str(comp_dir),
                force=True,
                quiet=False,
            )
            print("api.competition_download_files succeeded!")
        except Exception as e:
            print(
                f"api.competition_download_files failed: {e}. "
                "Falling back to parsing CLI file list and downloading individual files..."
            )

            # Use CLI to list files with pagination
            all_files = []
            page_token = None
            for page in range(10):  # limit to 10 pages
                cmd = [
                    "kaggle",
                    "competitions",
                    "files",
                    "-c",
                    "google-verifiable-quantum-circuit-compilation",
                ]
                if page_token:
                    cmd.extend(["--page-token", page_token])
                res = subprocess.run(cmd, capture_output=True, text=True)
                lines = res.stdout.splitlines()
                following_page = None
                in_table = False
                for line in lines:
                    if line.startswith("Next Page Token"):
                        following_page = line.partition("=")[2].strip()
                    if line.startswith("---"):
                        in_table = True
                        continue
                    if in_table and line.strip():
                        parts = line.split()
                        if parts:
                            all_files.append(parts[0])
                if not following_page or following_page == page_token:
                    break
                page_token = following_page

            print(f"Total files listed via CLI: {len(all_files)}")
            for fname in all_files:
                out_target = comp_dir / fname
                if out_target.exists():
                    print(f"Already downloaded: {fname}")
                    continue
                out_target.parent.mkdir(parents=True, exist_ok=True)
                print(f"Downloading {fname} via CLI...")
                res_dl = subprocess.run(
                    [
                        "kaggle",
                        "competitions",
                        "download",
                        "-c",
                        "google-verifiable-quantum-circuit-compilation",
                        "-f",
                        fname,
                        "-p",
                        str(out_target.parent),
                    ],
                    capture_output=True,
                    text=True,
                )
                print(
                    f"DL {fname} stdout: {res_dl.stdout.strip()} | stderr: {res_dl.stderr.strip()}"
                )

                # Kaggle CLI might download <fname>.zip or directly <basename>
                basename = Path(fname).name
                cand_zip = out_target.parent / f"{basename}.zip"
                if cand_zip.exists():
                    subprocess.run(
                        ["unzip", "-o", str(cand_zip), "-d", str(out_target.parent)],
                        capture_output=True,
                    )
                    cand_zip.unlink(missing_ok=True)
                cand_direct = out_target.parent / basename
                if cand_direct.exists() and cand_direct != out_target:
                    cand_direct.rename(out_target)

        # Check if zip exists
        for z in comp_dir.glob("*.zip"):
            print(f"Unzipping {z}...")
            subprocess.run(["unzip", "-o", str(z), "-d", str(comp_dir)], capture_output=True)

    # 3. Inventory files on volume
    file_inventory = []
    for p in comp_dir.rglob("*"):
        if p.is_file():
            file_inventory.append(
                {
                    "path": str(p.relative_to(comp_dir)),
                    "size_bytes": p.stat().st_size,
                    "size_mb": round(p.stat().st_size / (1024 * 1024), 2),
                }
            )
    results["inventory"] = file_inventory
    print(f"Total files in comp_dir: {len(file_inventory)}")

    # 4. Search for verifier scripts / baseline circuits
    invsqrt_file = None
    dqi_file = None
    dfthcsos_dir = None

    for ext in [".kmb", ".kmx"]:
        cand = comp_dir / f"invsqrt{ext}"
        if cand.exists():
            invsqrt_file = cand
            break
        for f in comp_dir.rglob(f"invsqrt{ext}"):
            invsqrt_file = f
            break

    for ext in [".kmb", ".kmx"]:
        cand = comp_dir / f"dqi{ext}"
        if cand.exists():
            dqi_file = cand
            break
        for f in comp_dir.rglob(f"dqi{ext}"):
            dqi_file = f
            break

    cand_dir = comp_dir / "dfthcsos"
    if cand_dir.exists() and cand_dir.is_dir():
        dfthcsos_dir = cand_dir
    else:
        for d in comp_dir.rglob("dfthcsos"):
            if d.is_dir():
                dfthcsos_dir = d
                break

    results["paths"] = {
        "invsqrt": str(invsqrt_file) if invsqrt_file else None,
        "dqi": str(dqi_file) if dqi_file else None,
        "dfthcsos": str(dfthcsos_dir) if dfthcsos_dir else None,
    }

    # Search for python evaluation scripts in comp_dir or qualtran
    py_scripts = [f["path"] for f in file_inventory if f["path"].endswith(".py")]
    results["py_scripts"] = py_scripts
    print("Found python scripts in comp_dir:", py_scripts)

    # 5. Baseline Cost Reproduction
    baseline_costs = {}
    import kickmix

    print(f"Kickmix version: {getattr(kickmix, '__version__', 'unknown')}")

    # Inspect invsqrt circuit
    if invsqrt_file:
        try:
            print(f"Loading {invsqrt_file}...")
            # kickmix circuit loading
            c_invsqrt = (
                kickmix.Circuit.from_kmb(str(invsqrt_file))
                if hasattr(kickmix.Circuit, "from_kmb")
                else None
            )
            if c_invsqrt is None and hasattr(kickmix, "load"):
                c_invsqrt = kickmix.load(str(invsqrt_file))
            if c_invsqrt is not None:
                q_count = (
                    c_invsqrt.num_qubits
                    if hasattr(c_invsqrt, "num_qubits")
                    else getattr(c_invsqrt, "qubits", None)
                )
                toffoli_count = getattr(c_invsqrt, "toffoli_count", None)
                t_count = getattr(c_invsqrt, "t_count", 0)
                baseline_costs["invsqrt"] = {
                    "num_qubits": q_count,
                    "toffoli_count": toffoli_count,
                    "t_count": t_count,
                }
                print(f"invsqrt parsed: qubits={q_count}, toffolis={toffoli_count}")
        except Exception as e:
            print(f"Error inspecting invsqrt: {e}")
            baseline_costs["invsqrt_error"] = str(e)

    # 6. Execute Fast Smoke Test (invsqrt verification)
    smoke_results = {"status": "not_run"}
    invsqrt_verifier = None
    for p in comp_dir.rglob("verify_submission_invsqrt.py"):
        invsqrt_verifier = p
        break

    if invsqrt_verifier and invsqrt_file:
        print(f"Discovered invsqrt verifier at: {invsqrt_verifier}")
        # Run --help to inspect options
        help_res = subprocess.run(
            ["python3", str(invsqrt_verifier), "--help"], capture_output=True, text=True
        )
        print("invsqrt verifier --help:\n", help_res.stdout[:1000])

        smoke_t0 = time.time()
        smoke_cmd = ["python3", str(invsqrt_verifier)]
        if "--max-x" in help_res.stdout or "--max_x" in help_res.stdout:
            opt = "--max-x" if "--max-x" in help_res.stdout else "--max_x"
            smoke_cmd.extend([opt, "65536"])
        if "--circuit" in help_res.stdout:
            smoke_cmd.extend(["--circuit", str(invsqrt_file)])
        elif "--submission" in help_res.stdout:
            smoke_cmd.extend(["--submission", str(invsqrt_file)])
        else:
            smoke_cmd.append(str(invsqrt_file))

        print(f"Executing fast smoke verification: {' '.join(smoke_cmd)}")
        res_smoke = subprocess.run(smoke_cmd, capture_output=True, text=True, timeout=300)
        smoke_duration = time.time() - smoke_t0
        smoke_results = {
            "status": "ok" if res_smoke.returncode == 0 else "failed",
            "cmd": smoke_cmd,
            "returncode": res_smoke.returncode,
            "duration_sec": round(smoke_duration, 2),
            "stdout": res_smoke.stdout[:2000],
            "stderr": res_smoke.stderr[:2000],
        }
        print(f"Smoke test finished in {smoke_duration:.2f}s with code {res_smoke.returncode}")
        print("Smoke stdout:\n", res_smoke.stdout[:1000])
        if res_smoke.stderr:
            print("Smoke stderr:\n", res_smoke.stderr[:1000])
    else:
        print(f"Verifier script not found. Searched in {comp_dir}. Available scripts: {py_scripts}")
        smoke_results = {
            "status": "skipped_pending_verifier_discovery",
            "available_scripts": py_scripts,
        }

    results["smoke_test"] = smoke_results
    results["baseline_costs"] = baseline_costs
    results["elapsed_sec"] = round(time.time() - t0, 2)
    results["status"] = "completed"

    # Save manifest of setup to volume
    manifest_path = runs_dir / "q001_setup_manifest.json"
    manifest_path.write_text(json.dumps(results, indent=2))
    print(f"Setup manifest saved to {manifest_path}")

    # Commit volume
    quantum_vol.commit()
    print("Modal Volume committed successfully.")

    return results


@app.local_entrypoint()
def main():
    print(f"Starting {APP_NAME} on Modal...")
    res = setup_competition_and_smoke_test.remote()
    print("Setup execution result:")
    print(json.dumps(res, indent=2))
    # Write local copy of facts
    out_dir = Path("experiments/q001-setup")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "facts.json").write_text(json.dumps(res, indent=2))
    print(f"Saved local facts to {out_dir / 'facts.json'}")


if __name__ == "__main__":
    with app.run():
        main()
