"""Assemble a Kaggle submission zip for the VQCC competition.

The submission format requires:
  submission.zip:
    invsqrt.kmb     (or our champion file)
    dqi.kmb         (sample submission baseline)
    dfthcsos/
      angle_k_0.kmb
      ...
      angle_k_9.kmb
      submission.npz

This script copies the champion invsqrt from the Modal volume, uses
the baseline dqi and dfthcsos from the sample_submission, and assembles
a zip ready for Kaggle upload.

Usage:
    modal run tools/modal_quantum_assemble.py --champion-path /quantum-vol/candidates/CHAMPION_db12_cb17_sb28_pb27_rb28_np10.kmb --output-label q003_r1_champ
"""

from __future__ import annotations

import json
import shutil
import zipfile
from pathlib import Path

import modal

APP_NAME = "kytos-quantum-assemble"
VOLUME_NAME = "kytos-quantum"
MOUNT_PATH = "/quantum-vol"

quantum_vol = modal.Volume.from_name(VOLUME_NAME)
quantum_image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("curl")
    .pip_install("kickmix", "numpy")
)

app = modal.App(APP_NAME)


@app.function(
    image=quantum_image,
    volumes={MOUNT_PATH: quantum_vol},
    cpu=4.0,
    memory=16384,
    timeout=3600,
)
def assemble_submission(
    champion_path: str,
    output_label: str = "submission",
) -> dict:
    """
    Copy champion invsqrt + baselines into a submission dir, zip it,
    and store it on the volume.
    """
    comp_dir = Path(MOUNT_PATH) / "comp"
    sample_dir = comp_dir / "sample_submission"
    out_dir = Path(MOUNT_PATH) / f"submissions/{output_label}"
    out_dir.mkdir(parents=True, exist_ok=True)

    champion = Path(champion_path)
    if not champion.exists():
        raise FileNotFoundError(f"Champion file not found: {champion_path}")

    # 1. invsqrt — champion
    invsqrt_dst = out_dir / "invsqrt.kmb"
    shutil.copy2(champion, invsqrt_dst)
    print(f"Copied champion: {champion} -> {invsqrt_dst} ({champion.stat().st_size/1024:.1f} KB)")

    # 2. dqi — baseline (845 MB)
    dqi_src = sample_dir / "dqi.kmb"
    dqi_dst = out_dir / "dqi.kmb"
    shutil.copy2(dqi_src, dqi_dst)
    print(f"Copied dqi baseline: {dqi_dst} ({dqi_dst.stat().st_size/1024/1024:.1f} MB)")

    # 3. dfthcsos — baseline directory
    dfthcsos_dst = out_dir / "dfthcsos"
    if dfthcsos_dst.exists():
        shutil.rmtree(dfthcsos_dst)
    shutil.copytree(sample_dir / "dfthcsos", dfthcsos_dst)
    df_files = list(dfthcsos_dst.iterdir())
    print(f"Copied dfthcsos: {len(df_files)} files")

    # 4. Zip everything
    zip_path = Path(MOUNT_PATH) / f"submissions/{output_label}.zip"
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        for f in out_dir.rglob("*"):
            if f.is_file():
                arcname = f.relative_to(out_dir)
                zf.write(f, arcname)
                print(f"  + {arcname} ({f.stat().st_size/1024:.1f} KB)")

    zip_size = zip_path.stat().st_size
    print(f"\nSubmission zip: {zip_path} ({zip_size/1024/1024:.1f} MB)")

    quantum_vol.commit()

    return {
        "zip_path": str(zip_path),
        "zip_size_mb": round(zip_size / 1024 / 1024, 2),
        "champion_path": champion_path,
        "output_label": output_label,
        "invsqrt_size_kb": round(invsqrt_dst.stat().st_size / 1024, 1),
    }


@app.local_entrypoint()
def main(
    champion_path: str = "/quantum-vol/candidates/CHAMPION_db12_cb17_sb28_pb27_rb28_np10.kmb",
    output_label: str = "q003_r1_champ",
):
    print(f"Assembling submission: {output_label}")
    print(f"  Champion: {champion_path}")
    res = assemble_submission.remote(
        champion_path=champion_path,
        output_label=output_label,
    )
    print("\n=== Assembly Result ===")
    for k, v in res.items():
        print(f"  {k}: {v}")

    # Save manifest locally
    out = Path("experiments/q005-submissions")
    out.mkdir(parents=True, exist_ok=True)
    manifest = out / f"{output_label}_manifest.json"
    manifest.write_text(json.dumps(res, indent=2))
    print(f"\nManifest saved to {manifest}")
    print(f"\nTo download the zip from Modal volume and submit to Kaggle:")
    print(f"  modal volume get {VOLUME_NAME} submissions/{output_label}.zip /tmp/{output_label}.zip")
    print(f"  kaggle competitions submit -c google-verifiable-quantum-circuit-compilation \\")
    print(f"    -f /tmp/{output_label}.zip -m 'Round 1 champion: {output_label}'")
