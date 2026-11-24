"""q014 step 2 — gate-level liveness of the public artifacts, from `.kmx` text.

`km.Circuit` exposes no gate iterator (only `register_data`, `num_qubits`,
`operation_statistics`, `reaction_depth`, `to_file`), but `to_file(..., format=
'kmx')` writes a plain-text instruction list that round-trips exactly:

    CX q28 q8
    CCX q22 q6 q29
    HMR q22 b0
    PUSH_CONDITION if b0

Verified on invsqrt: 523 KB `.kmb` -> 720 KB `.kmx`, `num_qubits` 37 both ways
and `operation_statistics` identical. That is enough to answer the only
question that matters for Q:

    Q = circuit.num_qubits = max qubit index + 1

so Q is reducible *for free* in exactly two ways, neither of which changes a
single gate or any correctness property:

    1. a qubit index that no instruction touches  (pure padding), and
    2. allocation fragmentation: the peak number of qubits live simultane-
       ously is below the index range, so a permutation of the annotation
       (relabel) compresses the range without changing the circuit.

Both are qubit-permutation isomorphisms. On dqi the payoff is +0.0246 geomean
per qubit (703 Toffolis/shot of slack); on invsqrt it is +0.2986 per qubit (45
C-units). Anything left after (1) and (2) is real workspace and needs an
algorithmic change.

Live interval per qubit is [first instruction that touches it, last one]; the
sweep is over those 2N endpoints.
"""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path

import modal

APP_NAME = "kytos-quantum-liveness"
VOLUME_NAME = "kytos-quantum"
MOUNT_PATH = "/quantum-vol"

quantum_vol = modal.Volume.from_name(VOLUME_NAME)

quantum_image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("build-essential")
    .pip_install("kickmix", "numpy", "scipy")
)

app = modal.App(APP_NAME)

Q_RE = re.compile(rb"q(\d+)")
# The benchmark's own registers, so scratch can be named per qubit.
MANDATORY = {"invsqrt": 22, "dqi": 840}


def _liveness(kmx: Path) -> dict:
    first: dict[int, int] = {}
    last: dict[int, int] = {}
    n_instr = 0
    with kmx.open("rb") as fh:
        for i, line in enumerate(fh):
            qs = Q_RE.findall(line)
            if not qs:
                continue
            n_instr += 1
            for b in qs:
                q = int(b)
                if q not in first:
                    first[q] = i
                last[q] = i
    return {"n_instructions": n_instr, "first": first, "last": last}


@app.function(
    image=quantum_image,
    volumes={MOUNT_PATH: quantum_vol},
    cpu=8.0,
    memory=32768,
    timeout=10800,
)
def analyse(tasks: list[str] | None = None) -> dict:
    import kickmix as km

    pub = Path(MOUNT_PATH) / "public"
    tasks = tasks or ["invsqrt", "dqi"]
    out: dict = {}

    for tag in tasks:
        rec: dict = {}
        src = pub / f"{tag}.kmb"
        if not src.exists():
            out[tag] = {"error": "missing"}
            continue
        circuit = km.Circuit.from_file(str(src))
        nq = int(circuit.num_qubits)
        stats = circuit.operation_statistics()
        rec["num_qubits"] = nq
        rec["num_instructions_static"] = int(stats.num_instructions)
        rec["num_toffoli_like_static"] = int(stats.num_toffoli_like)
        rec["num_t_like_static"] = int(stats.num_t_like)
        rec["reaction_depth"] = int(circuit.reaction_depth())
        rec["mandatory_qubits"] = MANDATORY.get(tag)

        kmx = Path(f"/tmp/{tag}.kmx")
        t0 = time.time()
        circuit.to_file(str(kmx), format="kmx")
        rec["kmx_bytes"] = os.path.getsize(kmx)
        rec["kmx_write_sec"] = round(time.time() - t0, 1)

        liv = _liveness(kmx)
        first, last = liv["first"], liv["last"]
        touched = sorted(first)
        rec["n_instructions_parsed"] = liv["n_instructions"]
        rec["distinct_qubits_touched"] = len(touched)
        rec["index_range"] = [touched[0], touched[-1]]

        # (1) pure padding: indices in [0, nq) that no instruction touches
        missing = [q for q in range(nq) if q not in first]
        rec["untouched_qubits"] = missing
        rec["untouched_count"] = len(missing)

        # (2) fragmentation: peak simultaneously-live vs index range
        events: list[tuple[int, int]] = []
        for q in touched:
            events.append((first[q], 1))
            events.append((last[q] + 1, -1))
        events.sort()
        live = peak = 0
        peak_at = -1
        for pos, d in events:
            live += d
            if live > peak:
                peak, peak_at = live, pos
        rec["peak_live"] = peak
        rec["peak_at"] = peak_at
        rec["fragmentation"] = len(touched) - peak
        rec["achievable_qubits"] = peak
        rec["free_qubit_cut"] = nq - peak

        # per-qubit intervals, sorted by lifetime, so real workspace is visible
        intervals = sorted(
            (
                {"q": q, "first": first[q], "last": last[q], "span": last[q] - first[q]}
                for q in touched
            ),
            key=lambda r: -r["span"],
        )
        rec["intervals"] = intervals
        rec["longest_span"] = intervals[0]["span"] if intervals else 0
        rec["n_full_span"] = sum(1 for r in intervals if r["first"] == 0)

        out[tag] = rec
        print(
            f"[{tag}] Q={nq} touched={len(touched)} peak_live={peak} "
            f"free_cut={nq - peak} untouched={len(missing)} "
            f"instr={liv['n_instructions']}",
            flush=True,
        )

    run_dir = Path(MOUNT_PATH) / "runs/liveness"
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / f"liveness_{int(time.time())}.json").write_text(json.dumps(out, indent=2))
    quantum_vol.commit()
    return out


@app.local_entrypoint()
def main():
    res = analyse.remote()
    out = Path("experiments/q014-qubit-audit")
    out.mkdir(parents=True, exist_ok=True)
    (out / "liveness.json").write_text(json.dumps(res, indent=2))
    for tag, r in res.items():
        if "error" in r:
            print(f"[{tag}] {r['error']}")
            continue
        print(
            f"\n[{tag}] Q={r['num_qubits']} static instr={r['num_instructions_static']} "
            f"toffoli={r['num_toffoli_like_static']}"
        )
        print(
            f"  touched {r['distinct_qubits_touched']} of {r['num_qubits']}, "
            f"untouched {r['untouched_count']} {r['untouched_qubits'][:20]}"
        )
        print(
            f"  peak live {r['peak_live']} => FREE CUT {r['free_qubit_cut']} qubits "
            f"(Q {r['num_qubits']} -> {r['achievable_qubits']})"
        )
        print(f"  fragmentation {r['fragmentation']}, longest span {r['longest_span']} instr")
