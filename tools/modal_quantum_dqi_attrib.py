"""q016b — attribute dqi's 312,254 CCX: are they a repeated block, or unique?

The dqi score is R * Q^2 * T with T = 316,131 Toffolis/shot, and the whole
remaining headroom is that T. A rewrite needs a target, so this run asks the
question that decides whether one exists:

    if the CCX (control, control, target) triples REPEAT - the same triple
    appearing once per EEA iteration - then the circuit is a periodic
    unrolling and the unit of work is small enough to reason about;

    if almost every triple is unique, the arithmetic is a single straight-line
    dataflow and any rewrite is a whole-circuit recompile, not a surgical edit.

Three measurements, all from one streaming pass over the .kmx:

    distinct vs total CCX triples   repeats => periodicity, and the period size
    run structure (gap <= 8)        do ANDs cluster into multiplier-sized trees
    spatial buckets (1M lines)      which stage of the pipeline owns the gates
"""

from __future__ import annotations

import json
import time
from collections import Counter
from pathlib import Path

import modal

APP_NAME = "kytos-quantum-dqi-attrib"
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
QTOK = b"q"


@app.function(
    image=quantum_image,
    volumes={MOUNT_PATH: quantum_vol},
    cpu=8.0,
    memory=32768,
    timeout=10800,
)
def attrib(bucket_lines: int = 500_000) -> dict:
    import kickmix as km

    src = Path(MOUNT_PATH) / "public/dqi.kmb"
    circuit = km.Circuit.from_file(str(src))
    stats = circuit.operation_statistics()
    kmx = Path("/tmp/dqi.kmx")
    if not kmx.exists():
        circuit.to_file(str(kmx), format="kmx")

    triples: Counter[tuple[int, ...]] = Counter()
    buckets: Counter[int] = Counter()
    run_lengths: Counter[int] = Counter()
    pos = 0
    run = 0
    prev_t = -10
    lines = 0

    with kmx.open("rb") as fh:
        for raw in fh:
            tok = raw.split(b" ", 1)[0].strip()
            if not tok:
                continue
            lines += 1
            if tok in TOFFOLI:
                buckets[lines // bucket_lines] += 1
                qs = tuple(int(x[1:]) for x in raw.split() if x.startswith(QTOK))
                triples[qs] += 1
                if lines - prev_t <= 8:
                    run += 1
                else:
                    if run:
                        run_lengths[run] += 1
                    run = 1
                prev_t = lines
                pos += 1
    if run:
        run_lengths[run] += 1

    out = {
        "num_qubits": int(circuit.num_qubits),
        "static_toffoli": int(stats.num_toffoli_like),
        "kmx_lines": lines,
        "ccx_total": pos,
        "distinct_triples": len(triples),
        "repeat_factor": round(pos / max(1, len(triples)), 3),
        "top_triples": [{"qubits": list(t), "count": c} for t, c in triples.most_common(20)],
        "count_histogram": dict(Counter(triples.values()).most_common(20)),
        "run_length_histogram": {str(k): v for k, v in run_lengths.most_common(20)},
        "buckets": {str(k * bucket_lines): v for k, v in sorted(buckets.items())},
    }
    run_dir = Path(MOUNT_PATH) / "runs/dqi_attrib"
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / f"attrib_{int(time.time())}.json").write_text(json.dumps(out, indent=2))
    quantum_vol.commit()
    print(f"ccx={pos} distinct={len(triples)} factor={out['repeat_factor']}", flush=True)
    return out


@app.local_entrypoint()
def main():
    res = attrib.remote()
    out = Path("experiments/q016-dqi-map")
    out.mkdir(parents=True, exist_ok=True)
    (out / "attrib.json").write_text(json.dumps(res, indent=2))
    print(json.dumps({k: v for k, v in res.items() if k != "buckets"}, indent=1)[:2500])
    print("\nbuckets (line_start: ccx):")
    for k, v in res["buckets"].items():
        print(f"  {int(k):>10,}  {v:>7,}")
