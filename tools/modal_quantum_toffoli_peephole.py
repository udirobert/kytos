"""q024 — a sound Toffoli-parity peephole pass on the dqi circuit.

The plateau's v12 release bought +0.0004 by removing nine Toffolis per shot from
this circuit ("zero-test gates whose control is implied by the others"). That is a
semantic argument about the enclosing branch. Before attempting semantics, this
runs the purely *sound* half and measures the yield:

    CCX(a,b;c), CCZ(a,b,c) and CSWAP(a,b;c) are self-inverse, and they commute
    with every gate that touches none of their qubits. So two occurrences of the
    same gate, with no intervening instruction touching any of its qubits and
    with the condition stack in the same state at both points, compose to the
    identity and can both be deleted.

That rule needs no knowledge of the algorithm and cannot break correctness. The
condition-stack requirement is what makes it sound under MBUC: a PUSH or POP
between the two occurrences changes whether they execute at all.

Verification is the competition's own unmodified verifier, so the yield is
measured in Toffolis per shot, not argued. Value: 1% of dqi T is +0.111 geomean,
and the plateau band sits 9 Toffolis above us (33.17067 vs our 33.17029).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import modal

APP_NAME = "kytos-quantum-toffoli-peephole"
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
    timeout=14400,
)
def peephole(verify_candidate: bool = True) -> dict:
    import kickmix as km

    pub = Path(MOUNT_PATH) / "public"
    work = Path(MOUNT_PATH) / "candidates"
    work.mkdir(parents=True, exist_ok=True)
    src_kmb = pub / "dqi.kmb"
    src_kmx = work / "dqi.kmx"
    out: dict = {}

    # 1. materialise the text form once (1.3 GB), kept on the volume between runs
    if not src_kmx.exists():
        t0 = time.time()
        c = km.Circuit.from_file(str(src_kmb))
        c.to_file(str(src_kmx), format="kmx")
        quantum_vol.commit()
        out["kmx_generation_sec"] = round(time.time() - t0, 1)
    out["kmx_bytes"] = src_kmx.stat().st_size

    # 2. sound parity pass, in two sweeps: pass 1 identifies cancelling pairs,
    #    pass 2 writes the file without them. A pair must delete BOTH of its
    #    occurrences, so the decision cannot be made in a single streaming write.
    dst_kmx = work / "dqi_peep.kmx"
    pending: dict[tuple[bytes, bytes], int] = {}
    last_touch: dict[bytes, int] = {}
    drop: set[int] = set()
    kept_tof = 0
    lines_in = 0
    cancelled_pairs: list[list[str]] = []
    t0 = time.time()

    with src_kmx.open("rb") as fin:
        for i, raw in enumerate(fin):
            lines_in += 1
            parts = raw.split()
            if not parts:
                continue
            tok = parts[0]
            if tok in (b"PUSH_CONDITION", b"POP_CONDITION"):
                pending.clear()  # a branch boundary invalidates every pair
                continue
            qs = tuple(sorted(x for x in parts[1:] if x.startswith(b"q")))
            if not qs:
                continue
            if tok in TOFFOLI:
                key = (tok, qs)
                prev = pending.get(key)
                # sound iff nothing since the first occurrence touched any of its
                # qubits: the first occurrence set all three to `prev` itself.
                if prev is not None and all(last_touch.get(q, -1) == prev for q in qs):
                    drop.add(prev)
                    drop.add(i)
                    del pending[key]
                    if len(cancelled_pairs) < 20:
                        cancelled_pairs.append([tok.decode(), b" ".join(qs).decode()])
                else:
                    pending[key] = i
                    kept_tof += 1
            for q in qs:
                last_touch[q] = i

    lines_out = 0
    with src_kmx.open("rb") as fin, dst_kmx.open("wb") as fout:
        for i, raw in enumerate(fin):
            if i in drop:
                continue
            fout.write(raw)
            lines_out += 1

    removed_pairs = len(drop) // 2
    out.update(
        {
            "lines_in": lines_in,
            "lines_out": lines_out,
            "toffoli_kept": kept_tof,
            "toffoli_pairs_removed": removed_pairs,
            "toffolis_removed": len(drop),
            "pass_sec": round(time.time() - t0, 1),
            "examples": cancelled_pairs,
        }
    )
    removed = len(drop)

    # 3. rebuild and verify if anything was removed
    if removed:
        cand = work / "dqi_peep.kmb"
        t0 = time.time()
        c2 = km.Circuit.from_file(str(dst_kmx), format="kmx")
        c2.to_file(str(cand), format="kmb")
        st = c2.operation_statistics()
        out["candidate"] = {
            "num_qubits": int(c2.num_qubits),
            "static_toffoli": int(st.num_toffoli_like),
            "build_sec": round(time.time() - t0, 1),
        }
        if verify_candidate:
            comp = Path(MOUNT_PATH) / "comp"
            ver = comp / "verifiers/dqi/verify_submission_dqi.py"
            env = dict(os.environ)
            env["PYTHONPATH"] = str(comp / "verifiers")
            t0 = time.time()
            res = subprocess.run(
                [sys.executable, str(ver), str(cand)],
                capture_output=True,
                text=True,
                cwd=ver.parent,
                env=env,
                timeout=10800,
            )
            text = res.stdout + res.stderr
            payload = None
            dec = json.JSONDecoder()
            for i, ch in enumerate(text):
                if ch == "{":
                    try:
                        obj, _ = dec.raw_decode(text[i:])
                    except json.JSONDecodeError:
                        continue
                    if isinstance(obj, dict) and "status" in obj:
                        payload = obj
            out["verify"] = {
                "rc": res.returncode,
                "sec": round(time.time() - t0, 1),
                "payload": payload,
                "tail": text.strip().splitlines()[-12:] if payload is None else [],
            }
    quantum_vol.commit()
    return out


@app.local_entrypoint()
def main():
    res = peephole.remote()
    out = Path("experiments/q024-dqi-peephole")
    out.mkdir(parents=True, exist_ok=True)
    (out / "peephole.json").write_text(json.dumps(res, indent=2))
    print(json.dumps({k: v for k, v in res.items() if k != "verify"}, indent=1)[:2000])
    v = res.get("verify")
    if v:
        p = v["payload"] or {}
        print("\nOFFICIAL dqi VERIFY")
        for k in (
            "status",
            "score",
            "num_qubits",
            "toffoli_count",
            "max_toffoli_count",
            "repetition_factor",
            "reason",
        ):
            if k in p:
                print(f"   {k} = {p[k]}")
        if p.get("score"):
            ours = 305041647011.3978
            r = ours / float(p["score"])
            print(
                f"\n   shipped dqi {ours:,.1f} -> candidate {float(p['score']):,.1f}"
                f"  ratio x{r:.6f}  geomean -> {33.17029 * r ** (1 / 3):.5f}"
            )
