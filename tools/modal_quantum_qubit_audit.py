"""q014 — where do the qubits go? Mandatory vs removable, per public artifact.

The cost models (confirmed against our own q009 measurements, see q010/q014):

    invsqrt   S = Q * C,              C = Toffolis + T/4
    dqi       S = R(eps) * Q^2 * T
    dfthcsos  S = lambda_eff * Q * T

Every one of them is linear or quadratic in Q, so a qubit is the expensive unit.
This run asks the prior question for the two artifacts we have never
decomposed: how much of each artifact's Q is *mandated by the benchmark's own
register list*, and how much is scratch?

    invsqrt   x register width 2*n_p+2 = 22 qubits are mandatory.
    dqi       S0..S{n-1} at width b = 70*12 = 840 qubits are mandatory
              (E0..E{m-1} are classical MBUC bits, not qubits).

Anything above that is the design's own scratch, and scratch is where the score
is: at the measured plateau +0.2986 geomean per invsqrt qubit (45 C-units) and
+0.0246 per dqi qubit (703 Toffolis/shot). For reference, the field's current
frontier release bought +0.0003.

If a circuit's `num_qubits` exceeds the peak number of qubits live at any point
in its gate list, the excess is *allocation fragmentation* and can be relabelled
away at exactly zero cost in gates and zero risk to correctness. That is the
free term this run looks for. The script therefore introspects the kickmix
`Circuit` binding for whatever gate iterator it exposes rather than assuming one.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

import modal

APP_NAME = "kytos-quantum-qubit-audit"
VOLUME_NAME = "kytos-quantum"
MOUNT_PATH = "/quantum-vol"

quantum_vol = modal.Volume.from_name(VOLUME_NAME)

quantum_image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("build-essential")
    .pip_install("kickmix", "numpy", "scipy")
)

app = modal.App(APP_NAME)


def _iter_gates(circuit):
    """Return (gate_list, how) for whatever iteration the binding offers.

    kickmix is a pybind11 module; the gate sequence may be exposed as an
    attribute, a method, or only as a serialised form. Try the cheap ones first
    and never assume a shape.
    """
    tried: dict[str, str] = {}

    # 1. plain attributes that look like a sequence of gates
    for name in ("gates", "operations", "ops", "gate_list", "instructions"):
        if not hasattr(circuit, name):
            continue
        val = getattr(circuit, name)
        try:
            seq = list(val() if callable(val) else val)
        except Exception as exc:  # noqa: BLE001 - discovery, any failure is data
            tried[name] = f"call failed: {type(exc).__name__}: {exc}"
            continue
        tried[name] = f"ok: {len(seq)} items"
        if seq:
            return seq, name, tried
        tried[name] += " (empty)"

    # 2. any zero-argument method whose name suggests export
    for name in dir(circuit):
        if name.startswith("_") or name in tried:
            continue
        if not any(k in name for k in ("gate", "oper", "op_", "instruct", "layer", "circuit")):
            continue
        val = getattr(circuit, name)
        if not callable(val):
            continue
        try:
            out = val()
        except Exception as exc:  # noqa: BLE001
            tried[name] = f"call failed: {type(exc).__name__}"
            continue
        tried[name] = f"returned {type(out).__name__}"
        try:
            seq = list(out)
        except TypeError:
            continue
        if seq and seq[0] is not None:
            tried[name] = f"ok: {len(seq)} items of {type(seq[0]).__name__}"
            return seq, name, tried

    return [], None, tried


def _gate_qubits(gate) -> list[int] | None:
    """Extract the qubit indices a gate touches, from whatever the binding gives."""
    for name in ("qubits", "targets", "controls", "control", "target", "qargs", "operands"):
        if hasattr(gate, name):
            val = getattr(gate, name)
            try:
                seq = list(val() if callable(val) else val)
            except Exception:  # noqa: BLE001
                continue
            out = []
            for item in seq:
                out.append(int(getattr(item, "index", item)))
            return out
    # tuple/dict shapes
    if isinstance(gate, dict):
        for key in ("qubits", "targets", "qargs"):
            if key in gate:
                return [int(getattr(q, "index", q)) for q in gate[key]]
    if isinstance(gate, (tuple, list)):
        flat: list[int] = []
        for item in gate:
            if isinstance(item, (int,)):
                flat.append(int(item))
            elif hasattr(item, "index"):
                flat.append(int(item.index))
        return flat or None
    return None


@app.function(
    image=quantum_image,
    volumes={MOUNT_PATH: quantum_vol},
    cpu=8.0,
    memory=32768,
    timeout=10800,
)
def audit() -> dict:
    import kickmix as km

    pub = Path(MOUNT_PATH) / "public"
    out: dict = {"started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}

    targets = {
        # name: (path, mandatory qubits, why)
        "invsqrt": (pub / "invsqrt.kmb", 22, "x register, width 2*n_p+2"),
        "dqi": (pub / "dqi.kmb", 840, "S0..S69 at width b=12"),
    }

    for tag, (path, mandatory, why) in targets.items():
        rec: dict = {"path": str(path), "mandatory_qubits": mandatory, "mandatory_why": why}
        if not path.exists():
            rec["error"] = "missing"
            out[tag] = rec
            continue
        rec["bytes"] = os.path.getsize(path)
        t0 = time.time()
        try:
            circuit = km.Circuit.from_file(str(path))
        except Exception as exc:  # noqa: BLE001
            rec["error"] = f"load failed: {type(exc).__name__}: {exc}"
            out[tag] = rec
            continue
        rec["load_sec"] = round(time.time() - t0, 1)
        rec["num_qubits"] = int(circuit.num_qubits)
        rec["scratch_qubits"] = int(circuit.num_qubits) - mandatory

        # register structure: which qubits are the benchmark's own
        try:
            regs = circuit.register_data
            regs = regs() if callable(regs) else regs
            rec["registers"] = str(regs)[:4000]
        except Exception as exc:  # noqa: BLE001
            rec["registers_error"] = f"{type(exc).__name__}: {exc}"

        try:
            rec["api"] = [a for a in dir(circuit) if not a.startswith("_")]
        except Exception as exc:  # noqa: BLE001
            rec["api"] = [f"error: {exc}"]

        try:
            rec["reaction_depth"] = int(circuit.reaction_depth())
        except Exception as exc:  # noqa: BLE001
            rec["reaction_depth_error"] = str(exc)[:200]

        gates, how, tried = _iter_gates(circuit)
        rec["gate_iteration"] = {"how": how, "tried": tried, "n": len(gates)}
        if not gates:
            out[tag] = rec
            continue

        sample = []
        for g in gates[:5]:
            sample.append(f"{type(g).__name__}: {str(g)[:200]}")
        rec["gate_sample"] = sample

        # liveness: first and last use per qubit, then peak simultaneous
        first: dict[int, int] = {}
        last: dict[int, int] = {}
        unknown = 0
        for i, g in enumerate(gates):
            qs = _gate_qubits(g)
            if not qs:
                unknown += 1
                continue
            for q in qs:
                if q not in first:
                    first[q] = i
                last[q] = i
        rec["gates_without_qubits"] = unknown
        if not first:
            out[tag] = rec
            continue

        used = sorted(first)
        rec["distinct_qubits_touched"] = len(used)
        rec["qubit_index_min"] = used[0]
        rec["qubit_index_max"] = used[-1]

        events: list[tuple[int, int]] = []
        for q in used:
            events.append((first[q], +1))
            events.append((last[q] + 1, -1))
        events.sort()
        live = 0
        peak = 0
        peak_at = -1
        for pos, delta in events:
            live += delta
            if live > peak:
                peak = live
                peak_at = pos
        rec["peak_live_qubits"] = peak
        rec["peak_at_gate"] = peak_at
        rec["fragmentation"] = int(circuit.num_qubits) - peak
        rec["fragmentation_frac"] = round(
            (int(circuit.num_qubits) - peak) / int(circuit.num_qubits), 4
        )
        out[tag] = rec
        print(json.dumps({k: v for k, v in rec.items() if k != "api"}, indent=1)[:3000], flush=True)

    quantum_vol.commit()
    run_dir = Path(MOUNT_PATH) / "runs/qubit_audit"
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / f"audit_{int(time.time())}.json").write_text(json.dumps(out, indent=2))
    quantum_vol.commit()
    return out


@app.local_entrypoint()
def main():
    res = audit.remote()
    out = Path("experiments/q014-qubit-audit")
    out.mkdir(parents=True, exist_ok=True)
    (out / "audit.json").write_text(json.dumps(res, indent=2))
    for tag in ("invsqrt", "dqi"):
        r = res.get(tag) or {}
        print(
            f"\n[{tag}] Q={r.get('num_qubits')} mandatory={r.get('mandatory_qubits')} "
            f"scratch={r.get('scratch_qubits')}"
        )
        if "peak_live_qubits" in r:
            print(
                f"  peak live {r['peak_live_qubits']} (at gate {r['peak_at_gate']}) "
                f"=> fragmentation {r['fragmentation']} ({r['fragmentation_frac']:.2%})"
            )
            print(
                f"  distinct touched {r['distinct_qubits_touched']}, "
                f"indices {r['qubit_index_min']}..{r['qubit_index_max']}, "
                f"gates without qubits {r['gates_without_qubits']}"
            )
            print(f"  iteration via {r['gate_iteration']['how']}")
        else:
            print(f"  {json.dumps(r)[:600]}")
