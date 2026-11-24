"""q013 — does shrinking the ANGLE stream width J pay? (dfthcsos)

Q_total = outer_p + inner_p + J*brot + max(outer_temp, inner_temp, ang_temp)
so every unit of J is 7 qubits at brot=7 (Q_total 405 -> 377 at J=1, +0.80
geomean IF T_total held). It cannot hold: the ANGLE family pays its QROM tree
cost once per circuit and the circuit count is ceil(75/J), so

    T_total(J) ~ (75/J) * tau + XOR_share(J),   XOR_share roughly constant

This run measures tau directly on the reference generator
(`verifiers/dfthcsos/example_submission/angle_k_reference_circuit.py`, which is
the only loader builder that ships with the verifiers) at J = 5 and J = 4, and
scores each family with the unmodified official verifier.

Two things to keep straight in the result:

* the shipped loaders are NOT reference-generated (maoxin123's are ~26x leaner:
  224 Toffolis/circuit against a plain QROM tree of ~5900), so absolute scores
  here are not comparable to the 2.511e8 plateaus - only the J scaling is.
* accuracy is untouched by J: the angle words and the factorization are
  identical, J only changes how they are streamed.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import modal

APP_NAME = "kytos-quantum-dfthc-jsweep"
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
    cpu=8.0,
    memory=16384,
    timeout=10800,
)
def sweep(js: list[int] | None = None, brot: int = 7) -> dict:
    comp = Path(MOUNT_PATH) / "comp"
    ver = comp / "verifiers"
    pub = Path(MOUNT_PATH) / "public"
    work = Path("/tmp/jsweep")
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)

    sys.path.insert(0, str(ver))
    sys.path.insert(0, str(ver / "dfthcsos/example_submission"))
    import angle_k_reference_circuit as gen  # noqa: E402
    import kickmix as km  # noqa: E402

    table = pub / "table_prvsiyan.npz"
    words = gen.load_angle_words(table)
    print(f"angle_words shape {words.shape} brot {brot}", flush=True)

    js = js or [5, 4]
    results = {}
    for J in js:
        d = work / f"J{J}"
        d.mkdir(parents=True)
        t0 = time.time()
        fam = gen.build_angle_k_family(words, brot, J)
        for k, circ in enumerate(fam):
            circ.to_file(str(d / f"angle_k_{k}.kmb"), format="kmb")
        shutil.copy2(table, d / "submission.npz")
        build_s = round(time.time() - t0, 1)

        # per-circuit Toffoli-like counts, to separate tree from XOR cost
        per = []
        for p in sorted(d.glob("angle_k_*.kmb"), key=lambda q: int(q.stem.split("_")[-1])):
            st = km.Circuit.from_file(str(p), "kmb").operation_statistics()
            per.append(int(st.num_toffoli_like))
        print(
            f"J={J}: {len(fam)} circuits in {build_s}s, per-circuit {per[:4]}… sum {sum(per)}",
            flush=True,
        )

        env = dict(os.environ, PYTHONPATH=str(ver))
        r = subprocess.run(
            [sys.executable, str(ver / "dfthcsos/verify.py"), str(d)],
            capture_output=True,
            text=True,
            cwd=ver / "dfthcsos",
            env=env,
            timeout=7200,
        )
        out = r.stdout + r.stderr
        payload, dec = None, json.JSONDecoder()
        for i, ch in enumerate(out):
            if ch == "{":
                try:
                    obj, _ = dec.raw_decode(out[i:])
                except json.JSONDecodeError:
                    continue
                if isinstance(obj, dict) and "status" in obj:
                    payload = obj
        res = payload or {}
        rsc = res.get("resources") or {}
        print(
            f"  -> {res.get('status')} score {res.get('score')} "
            f"Q {rsc.get('qubits')} T {rsc.get('toffoli')} "
            f"inner_t {rsc.get('inner_state_prep_temporary_qubits')}",
            flush=True,
        )
        results[str(J)] = {
            "n_circuits": len(fam),
            "build_sec": build_s,
            "per_circuit_toffoli": per,
            "per_circuit_sum": sum(per),
            "status": res.get("status"),
            "score": res.get("score"),
            "qubits": rsc.get("qubits"),
            "toffoli": rsc.get("toffoli"),
            "angles_toffoli": rsc.get("angles_toffoli"),
            "angles_qubits": rsc.get("angles_qubits"),
            "angles_persistent": rsc.get("angles_persistent_qubits"),
            "angles_selection": rsc.get("angles_selection_qubits"),
            "inner_temp": rsc.get("inner_state_prep_temporary_qubits"),
            "lambda_eff": res.get("lambda_eff"),
            "tail": out.strip().splitlines()[-6:] if payload is None else [],
        }
        quantum_vol.commit()

    out_dir = Path(MOUNT_PATH) / "runs/jsweep"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"jsweep_{int(time.time())}.json").write_text(json.dumps(results, indent=2))
    quantum_vol.commit()
    return results


@app.local_entrypoint()
def main(js: str = "5,4"):
    res = sweep.remote(js=[int(x) for x in js.split(",") if x])
    out = Path("experiments/q013-dfthc-j-sweep")
    out.mkdir(parents=True, exist_ok=True)
    (out / "sweep.json").write_text(json.dumps(res, indent=2))
    print("\n=== J SWEEP (reference loader design) ===")
    print(f"{'J':>2} {'circ':>5} {'T_total':>9} {'Q_total':>8} {'score':>13}")
    for J, v in sorted(res.items(), key=lambda kv: -int(kv[0])):
        print(
            f"{J:>2} {v['n_circuits']:5d} {str(v['toffoli']):>9} {str(v['qubits']):>8} "
            f"{str(v['score']):>13}"
        )
