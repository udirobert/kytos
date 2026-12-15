# Cleveland experiments

Run-IDs use the `cNNN-*` prefix (VCC keeps `kNNN-*`).

| Run | What |
|---|---|
| `c001-ctrw-full-vs-coarse` | Phase 1 classical CTRW + Spearman gate; myosin ρ=0.823 tightest |
| `c002-ctqw-coarse` | Phase 2 exact CTQW on coarse graphs + classical compare |
| `c003-ctqw-compression-audit` | Full vs coarse CTQW; myosin compression preserves known-site signal |
| `c004-randomization` | Phase 3 edge-rewire z-scores (not significant) |
| `c005-signal-sweep` | H×T×resolution grid + null on winners (n.s.; better ranks) |
| `c006-circuit-packaging` | Qiskit statevector packaging fidelity 1.0; Braket/Classiq exports |
| `c007-topology-levers` | Cutoff/neighbors/multiscale/residual/distal sweep; myosin best=3 |
| `c008-moth-qpu-tomography` | Moth `graph-v1` emu/QPU receipt on IBM `ibm_fez`; magnitude survives, direction decoheres |

`.venv-cleveland` is absent locally by default after the 2026-12 cleanup;
recreate it as documented in
[`docs/cleveland/layout.md`](../../docs/cleveland/layout.md#python-environment)
before rerunning the local `c001`–`c007` scripts:

```bash
.venv-cleveland/bin/python tools/run_cleveland_c00{1..7}.py
```

`c008` was a Moth/IBM API measurement lane; its payload generators, exact
baselines, analysis scripts, and engine client live in its own `reproduce/`
directory rather than the `run_cleveland_c00*` sequence.

Method report: [`docs/cleveland/method-report.md`](../../docs/cleveland/method-report.md).

Artifacts follow `docs/cleveland/run-protocol.md`.
