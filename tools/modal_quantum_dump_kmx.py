"""q021 — put the invsqrt circuits in readable text form for dissection.

invsqrt is the only task where a qubit is worth +0.30 geomean, the mandatory
register is 22 qubits, and the shipped champion uses 37 (15 scratch). The
corpus spans Q*C products of 60,928 (ours, 37q) through 78,678 (62q), i.e. the
field has paid qubits for gates but never gone below 37 qubits - the 22-36 band
is unexplored. Breakeven for a 30-qubit design is C <= 2,031.95 (+23% gates).

`Circuit` has no gate iterator, but `.to_file(format='kmx')` writes the
instruction list as text and round-trips exactly (q014), so the dissectable form
is a 720 KB text file for the champion. This run emits the kmx of the champion
and of the two nearest rival layouts (39q/1452 and 62q for the cheap-C extreme)
onto the volume for local reading.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import modal

APP_NAME = "kytos-quantum-dump-kmx"
VOLUME_NAME = "kytos-quantum"
MOUNT_PATH = "/quantum-vol"

quantum_vol = modal.Volume.from_name(VOLUME_NAME)

quantum_image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("build-essential")
    .pip_install("kickmix", "numpy", "scipy")
)

app = modal.App(APP_NAME)


@app.function(
    image=quantum_image,
    volumes={MOUNT_PATH: quantum_vol},
    cpu=4.0,
    memory=16384,
    timeout=3600,
)
def dump() -> dict:
    import kickmix as km

    pub = Path(MOUNT_PATH) / "public"
    cand = Path(MOUNT_PATH) / "candidates"
    outdir = cand / "kmx"
    outdir.mkdir(parents=True, exist_ok=True)
    out: dict = {}

    srcs = {
        "champion37": pub / "invsqrt.kmb",
        "rival39": cand / "invsqrt_tony_0023.kmb",
        "parent62": pub / "invsqrt_parent.kmb",
    }
    for tag, src in srcs.items():
        rec: dict = {"src": str(src), "exists": src.exists()}
        if not src.exists():
            out[tag] = rec
            continue
        c = km.Circuit.from_file(str(src))
        st = c.operation_statistics()
        rec.update(
            {
                "bytes_kmb": src.stat().st_size,
                "num_qubits": int(c.num_qubits),
                "instructions": int(st.num_instructions),
                "toffoli": int(st.num_toffoli_like),
                "t_like": int(st.num_t_like),
                "reaction_depth": int(c.reaction_depth()),
                "register_data": str(c.register_data)[:200],
            }
        )
        dst = outdir / f"invsqrt_{tag}.kmx"
        t0 = time.time()
        c.to_file(str(dst), format="kmx")
        rec["kmx_bytes"] = dst.stat().st_size
        rec["sec"] = round(time.time() - t0, 1)
        out[tag] = rec
        print(
            f"{tag}: Q={rec['num_qubits']} instr={rec['instructions']} "
            f"T={rec['toffoli']} t={rec['t_like']} kmx={rec['kmx_bytes']}B",
            flush=True,
        )

    quantum_vol.commit()
    return out


@app.local_entrypoint()
def main():
    res = dump.remote()
    Path("experiments/q021-invsqrt-dissect").mkdir(parents=True, exist_ok=True)
    Path("experiments/q021-invsqrt-dissect/dump.json").write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=1))
