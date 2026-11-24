"""q016 — structural map of the shipped dqi decoder, from its gate list.

dqi is the one task whose remaining lever is real engineering: T = 316,131
Toffoli-like gates per shot against 900 qubits, and the artefact is 18x leaner
in gates than the platform's own reference decoder (5,725,110) while using half
the qubits, so it is not derived from that reference and its structure has to be
read rather than assumed.

Value of a cut, at the measured plateau: 1% of dqi T = +0.111 geomean, so the
9.15% needed to match the leader (28,950 Toffolis/shot) is worth +0.98, and even
a 3% cut (+0.33) beats every chemistry axis combined.

`Circuit` exposes no gate iterator and no marks, but `.kmx` is a flat
instruction list, so structure has to be recovered from the data:

    opcode histogram            what the circuit is actually made of
    condition nesting depth     kickmix PUSH_CONDITION / POP_CONDITION brackets
                                unary-iteration and MBUC blocks, so depth-0
                                siblings are the top-level stages and depth-1
                                children are the iterations inside them
    Toffoli sites per block     where the charged gates live

Reed-Solomon decoding is a three-stage pipeline (forward synchronized EEA ->
Chien search / Forney -> reverse EEA), so the depth-0 block list is expected to
show that pipeline and the depth-1 histogram to expose the per-iteration cost.
"""

from __future__ import annotations

import json
import os
import time
from collections import Counter
from pathlib import Path

import modal

APP_NAME = "kytos-quantum-dqi-map"
VOLUME_NAME = "kytos-quantum"
MOUNT_PATH = "/quantum-vol"

quantum_vol = modal.Volume.from_name(VOLUME_NAME)

quantum_image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("build-essential")
    .pip_install("kickmix", "numpy", "scipy")
)

app = modal.App(APP_NAME)

TOFFOLI = {b"CCX", b"CCZ", b"CSWAP"}


@app.function(
    image=quantum_image,
    volumes={MOUNT_PATH: quantum_vol},
    cpu=8.0,
    memory=32768,
    timeout=10800,
)
def dqi_map(max_child_blocks: int = 400) -> dict:
    import kickmix as km

    src = Path(MOUNT_PATH) / "public/dqi.kmb"
    circuit = km.Circuit.from_file(str(src))
    stats = circuit.operation_statistics()
    kmx = Path("/tmp/dqi.kmx")
    t0 = time.time()
    circuit.to_file(str(kmx), format="kmx")
    out: dict = {
        "num_qubits": int(circuit.num_qubits),
        "static_toffoli": int(stats.num_toffoli_like),
        "static_t_like": int(stats.num_t_like),
        "static_instructions": int(stats.num_instructions),
        "kmx_bytes": os.path.getsize(kmx),
        "kmx_write_sec": round(time.time() - t0, 1),
    }

    ops: Counter[str] = Counter()
    toffoli_pos: list[int] = []
    lines = 0
    depth = 0
    # open[i] = [start_line, toffoli_count, children_count]
    open_blocks: list[list[int]] = []
    depth0: list[dict] = []
    depth1_toffoli: Counter[int] = Counter()
    depth1_sizes: Counter[int] = Counter()
    curt_depth_at: dict[int, int] = {}
    max_depth = 0

    with kmx.open("rb") as fh:
        for i, raw in enumerate(fh):
            tok = raw.split(b" ", 1)[0].strip()
            if not tok:
                continue
            lines += 1
            name = tok.decode()
            ops[name] += 1
            is_tof = tok in TOFFOLI
            if is_tof:
                toffoli_pos.append(i)

            if name == "PUSH_CONDITION":
                depth += 1
                max_depth = max(max_depth, depth)
                open_blocks.append([i, 0, 0])
                curt_depth_at[depth] = curt_depth_at.get(depth, 0) + 1
            elif name == "POP_CONDITION":
                if open_blocks:
                    start, tof, kids = open_blocks.pop()
                    span = i - start
                    if depth == 1:
                        depth0.append(
                            {"line": start, "span": span, "toffoli": tof, "children": kids}
                        )
                    elif depth == 2:
                        depth1_toffoli[tof] += 1
                        depth1_sizes[span] += 1
                    if open_blocks:
                        open_blocks[-1][1] += tof
                        open_blocks[-1][2] += 1
                depth = max(0, depth - 1)
            elif is_tof:
                for blk in open_blocks:
                    blk[1] += 1

    out["kmx_lines"] = lines
    out["opcode_histogram"] = dict(ops.most_common(40))
    out["n_toffoli_sites"] = len(toffoli_pos)
    out["max_condition_depth"] = max_depth
    out["depth0_block_count"] = len(depth0)
    out["depth0_blocks"] = depth0[:60]
    out["depth0_toffoli_sum"] = sum(b["toffoli"] for b in depth0)
    out["depth1_block_count"] = sum(depth1_toffoli.values())
    out["depth1_toffoli_histogram"] = {
        str(k): v for k, v in sorted(depth1_toffoli.items(), key=lambda kv: -kv[1])[:25]
    }
    out["depth1_span_histogram"] = {
        str(k): v for k, v in sorted(depth1_sizes.items(), key=lambda kv: -kv[1])[:25]
    }
    out["depth1_samples"] = [
        {"toffoli": k, "count": v}
        for k, v in sorted(depth1_toffoli.items(), key=lambda kv: -kv[0])[:max_child_blocks]
    ]
    gaps = [b - a for a, b in zip(toffoli_pos, toffoli_pos[1:])]
    out["toffoli_gap_histogram"] = {str(k): v for k, v in Counter(gaps).most_common(25)}

    run_dir = Path(MOUNT_PATH) / "runs/dqi_map"
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / f"dqi_map_{int(time.time())}.json").write_text(json.dumps(out, indent=2))
    quantum_vol.commit()
    print(f"lines={lines} depth0={len(depth0)} depth1={out['depth1_block_count']}", flush=True)
    return out


@app.local_entrypoint()
def main():
    res = dqi_map.remote()
    out = Path("experiments/q016-dqi-map")
    out.mkdir(parents=True, exist_ok=True)
    (out / "map.json").write_text(json.dumps(res, indent=2))
    print(
        json.dumps(
            {
                k: v
                for k, v in res.items()
                if k not in ("depth0_blocks", "depth1_samples", "opcode_histogram")
            },
            indent=1,
        )[:3000]
    )
    print("\nopcodes:", json.dumps(res["opcode_histogram"], indent=1))
    print("\ndepth0 blocks:")
    for b in res["depth0_blocks"]:
        print(
            "  line %9d span %9d toffoli %7d children %6d"
            % (b["line"], b["span"], b["toffoli"], b["children"])
        )
