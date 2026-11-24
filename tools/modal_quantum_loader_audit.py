"""q015 — what is inside a shipped ANGLE loader, and is any of it removable?

q013 measured the shipped dfthcsos loaders at ~224 Toffolis per circuit against
the platform's own reference generator's 1,217 (= L-2, plain unary iteration
over A=1,219 addresses). The chemistry closure (q012/q014) pins every *parameter*
of the cost model, so the loaders are the last place a submission still has
freedom: the verifier counts the simulator's own Toffoli count for the ANGLE
family, so the circuit design is ours to change.

The bar to matter: T_angles is 6,714 of T_total 13,214 (51%), and matching the
leaderboard leader needs 9.15% off T_total = 1,209 Toffolis = 90 per circuit
(224 -> 134). A QROAM split of a 1,219-address table with a b-bit output floors
at ceil(1219/2^k) + (2^k-1)*b, which for b=7 is 182 at k=4 - above that bar, so
this run asks the prior question: how is the shipped 224 actually built, and how
much of it is addressing overhead rather than payload?

Reads one ANGLE circuit, histogram by opcode, and locates the Toffolis so the
QROAM structure (number of groups, group size) can be read off the gate order
instead of guessed.
"""

from __future__ import annotations

import json
import os
import re
import time
from collections import Counter
from pathlib import Path

import modal

APP_NAME = "kytos-quantum-loader-audit"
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


@app.function(
    image=quantum_image,
    volumes={MOUNT_PATH: quantum_vol},
    cpu=4.0,
    memory=16384,
    timeout=3600,
)
def audit() -> dict:
    import kickmix as km

    pub = Path(MOUNT_PATH) / "public"
    out: dict = {}
    files = sorted((p for p in pub.glob("angle_k_*.kmb")), key=lambda q: int(q.stem.split("_")[-1]))
    out["n_circuits"] = len(files)

    for p in files:
        circuit = km.Circuit.from_file(str(p))
        stats = circuit.operation_statistics()
        kmx = Path(f"/tmp/{p.stem}.kmx")
        circuit.to_file(str(kmx), format="kmx")
        ops: Counter[str] = Counter()
        toffoli_pos: list[int] = []
        qubits_seen: set[int] = set()
        lines = 0
        with kmx.open("rb") as fh:
            for i, raw in enumerate(fh):
                tok = raw.split(b" ", 1)[0].strip()
                if not tok:
                    continue
                lines += 1
                name = tok.decode()
                ops[name] += 1
                if name in ("CCX", "CCZ", "CSWAP"):
                    toffoli_pos.append(i)
                for b in Q_RE.findall(raw):
                    qubits_seen.add(int(b))
        gaps = [b - a for a, b in zip(toffoli_pos, toffoli_pos[1:])] if len(toffoli_pos) > 1 else []
        out[p.stem] = {
            "bytes": os.path.getsize(p),
            "num_qubits": int(circuit.num_qubits),
            "static_toffoli": int(stats.num_toffoli_like),
            "static_t_like": int(stats.num_t_like),
            "static_instructions": int(stats.num_instructions),
            "kmx_lines": lines,
            "opcode_histogram": dict(ops.most_common()),
            "n_toffoli_sites": len(toffoli_pos),
            "first_toffoli_line": toffoli_pos[0] if toffoli_pos else None,
            "last_toffoli_line": toffoli_pos[-1] if toffoli_pos else None,
            "gap_histogram": dict(Counter(gaps).most_common(12)),
            "distinct_qubits": len(qubits_seen),
        }
        print(
            f"{p.stem}: Q={circuit.num_qubits} T={stats.num_toffoli_like} "
            f"instr={stats.num_instructions} ops={dict(ops.most_common(6))}",
            flush=True,
        )
        if len(out) > 3:
            break

    run_dir = Path(MOUNT_PATH) / "runs/loader_audit"
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / f"loader_{int(time.time())}.json").write_text(json.dumps(out, indent=2))
    quantum_vol.commit()
    return out


@app.local_entrypoint()
def main():
    res = audit.remote()
    out = Path("experiments/q015-loader-audit")
    out.mkdir(parents=True, exist_ok=True)
    (out / "audit.json").write_text(json.dumps(res, indent=2))
    for k, v in res.items():
        if k == "n_circuits":
            print(f"circuits: {v}")
            continue
        print(f"\n[{k}] Q={v['num_qubits']} T={v['static_toffoli']} lines={v['kmx_lines']}")
        print(f"  ops: {v['opcode_histogram']}")
        print(
            f"  toffoli sites {v['n_toffoli_sites']} lines "
            f"{v['first_toffoli_line']}..{v['last_toffoli_line']}"
        )
        print(f"  gap histogram: {v['gap_histogram']}")
