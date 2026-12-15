# Kytos (κύτος, "hollow vessel")

Predict how an **unseen cellular context** responds to CRISPRi perturbation,
from its unperturbed basal state alone. Kytos began as an entry for the
**2026 Virtual Cell Challenge** (Arc Institute; $100K grand prize) and now
continues as an open research program spanning virtual-cell evidence
engineering, quantum computation, and standing model benchmarks.

We build in public via the **Kytos Observatory** — every experiment run
publishes metrics where a benchmark exists, biological or methodological audit
flags, provenance, literature evidence, and reproducibility artifacts for
community scrutiny.

**Live:** [kytosapp.netlify.app](https://kytosapp.netlify.app)

## Current status — post-season program (2026-12-15)

- **VCC 2026 is complete.** Final entry `kytos-k043-final-sagr-dm` scored
  **+0.13801** on the hidden test panel, rank **312/805**. Winning score:
  0.440. Full component analysis: [`docs/vcc-postmortem.md`](docs/vcc-postmortem.md).
- **Engine v2 is the active virtual-cell lane.** The metric contract is pinned
  in [`docs/metric-contract.md`](docs/metric-contract.md), all four context
  anchors are schema v2, and the corrected best local amplitude readings are
  k562 `w-2p0` **0.3043**, rpe1 `u-2p0` **0.3337**, jurkat `u-2p0` **0.3352**,
  and hepg2 `u-2p0` **0.3052** — local policy means, not official hidden-bundle
  scores. The P1 transfer matrix completed on **2026-12-15**: pooled evidence
  is not uniformly superior (P1 falsified), k562 is the top panel donor in two
  rows (P2 held), and negative controls are too close in three rows (P3
  falsified). The next engine gate is magnitude/sign calibration in the learned
  sign-head window through **2027-03-15**:
  [`docs/vcc-2027-program.md`](docs/vcc-2027-program.md).
- **The Observatory is now program-wide.** It orders the public run
  receipts chronologically, separates virtual-cell / quantum-compilation /
  infrastructure workstreams, folds k043's post-season `final_result.json`
  into the rendered record without rewriting the frozen submission receipt,
  and labels official hidden-test versus validation measurements.
- **VQCC/Kaggle is optional but date-bound.** Longest Leader artifacts must be
  public by **2027-01-04**; entry/team deadline **2027-01-13**; final
  submission **2027-01-20**:
  [`docs/kaggle-verifiable-quantum-circuit-compilation.md`](docs/kaggle-verifiable-quantum-circuit-compilation.md).
- **BioModelBench is packaged but externally blocked.** The 1.449 GiB evidence
  cache is reconstructible from the `kytos-vcc` Modal volume and is not kept
  locally by default; the adapter is waiting on an operator token/contract.
  Status: [`docs/biomodelbench.md`](docs/biomodelbench.md).
- **MecCog directness grading is date-bound.** Domain review support is due
  ahead of the **2027-01-15** challenge deadline: [`docs/meccog.md`](docs/meccog.md).
- **Quantum hardware workstreams continue as measurement lanes.** Cleveland /
  GQAI real-hardware receipts and the Qollab follow-on are documented at
  [`docs/cleveland/`](docs/cleveland/) and
  [`docs/qollab-hackathon.md`](docs/qollab-hackathon.md). Exhibit:
  [kytosapp.netlify.app/quantum/](https://kytosapp.netlify.app/quantum/).

Start here:

- [`AGENTS.md`](AGENTS.md) — operating rules, compute limits, latest guardrails
- [`docs/vcc-postmortem.md`](docs/vcc-postmortem.md) — final 2026 component analysis
- [`docs/vcc-2027-program.md`](docs/vcc-2027-program.md) — active readiness program and gates
- [`docs/engine-v2-plan.md`](docs/engine-v2-plan.md) — engine-v2 status board
- [`docs/run-protocol.md`](docs/run-protocol.md) — required experiment record
- [`experiments/README.md`](experiments/README.md) — immutable run registry

## Selected runs

| Run | What | Result/status |
|---|---|---|
| `k003` | Sparse VCC 2026 mean-shift pipeline test | submitted; score -0.948 |
| `k004-real-resampling` | Real control-cell resampling baseline | submitted; score -0.304 |
| `k004-layer-a-b` | Context-conditioned transfer + additive transport | submitted; score -0.149 |
| `k006` | Replogle K562 + Atlas prior | submitted; score -0.021 |
| `k011-x1p7` | Delta-scale transport | submitted; score +0.0596 |
| `k018` | H1 transfer + dual-moment counts for context C | submitted; score +0.0424 |
| `k020` / `k020b` | GEARS-style GNN, raw then norm-matched | submitted; scores -0.114 / -0.098 |
| `k022` | Pipeline audit | synthetic smoke passed; real pilot blocked at preflight |
| `k026` | Multi-lineage consensus deltas | submitted; score +0.0670 |
| `k027` | Consensus deltas + dual-moment generation — validation-phase champion | submitted; validation score +0.1262, rank 308 at publication |
| `k028` | Consensus + dual-moment (wider pooling variant) | submitted; validation score +0.1239, rank 352 at publication |
| `k033` | Trained-signature track (Modal GPU) | **negative Gate B** — no submission |
| `k035` | ctragr gate variant | submitted; +0.1242 — statistical tie, pds↔reach trade |
| `k038` | Tight gate constants + per-target row-norm mass restore | submitted; +0.1254, rank 489 — second tie; gate axis closed |
| `k040` | Sign-agreement-shrunk consensus deltas | submitted; validation score +0.1286 |
| `k043` | Final hidden-panel entry using the k040 recipe | official final +0.13801, rank 312/805 |
| `k207c`–`k207e` (within `k207-cell-score`) | Engine-v2 cell-level amplitude sweeps | raw amplitude/interface evidence; aggregate operating-point inference superseded by k224 |
| `k223` | Submission execution rehearsal | contract passes end-to-end and fails closed on tampering |
| `k224` | Metric-contract audit and anchor migration | schema-v2 anchors, pinned policy tests, and withdrawal of the k214/k216 ship verdicts |
| `c008` | Protein contact-graph coupling maps → tomography on IBM `ibm_fez` | hardware receipts; correlation magnitude survives, direction decoheres |

See [`experiments/README.md`](experiments/README.md) for the full registry,
including proxy labels and interpretation caveats.

## Quick start

```bash
uv sync --python 3.12 --extra dev  # recreate the main Python 3.12 environment
uv run pre-commit install      # secrets + lint hooks on commit
uv run pytest                  # smoke tests

# Submission harness
uv run python submission/script.py --basal <basal> --targets <genes> \
  --gene-order <genelist> --out pred.h5ad --meta meta.json

# Observatory build (enrichment + static site)
cp .env.example .env           # fill partner keys (.env is gitignored)
./tools/run_enrichment.sh      # loads .env; see tools/README.md
uv run python frontend/build.py --experiments experiments/ --out frontend/dist/
```

**Environment:** local virtualenvs and the large BioModelBench evidence cache
are intentionally absent after the 2026-12 disk cleanup.
`uv sync --python 3.12 --extra dev` recreates the minimal test/build
environment; add `--extra obs` for enrichment clients. Task-specific restore
commands are in
[`docs/phase0-environment.md`](docs/phase0-environment.md),
[`tools/bmb/requirements-freeze.txt`](tools/bmb/requirements-freeze.txt), and
[`docs/cleveland/requirements-freeze.txt`](docs/cleveland/requirements-freeze.txt).
Heavy virtual-cell runs require external compute; see [`AGENTS.md`](AGENTS.md).

## Docs

| Doc | What it covers |
|---|---|
| [`docs/vcc-postmortem.md`](docs/vcc-postmortem.md) | Final 2026 component analysis |
| [`docs/vcc-2027-program.md`](docs/vcc-2027-program.md) | Active readiness program, gates, and deadlines |
| [`docs/engine-v2-plan.md`](docs/engine-v2-plan.md) | Engine-v2 status board |
| [`docs/vcc-two-track-strategy.md`](docs/vcc-two-track-strategy.md) | Historical 2026 validation-first strategy |
| [`docs/run-protocol.md`](docs/run-protocol.md) | Run IDs, scientific record, `meta.json`, `facts.json`, post-season results |
| [`docs/architecture.md`](docs/architecture.md) | Historical champion architecture, safeguards, diagnostics, proposals |
| [`experiments/README.md`](experiments/README.md) | Run registry and interpretation reset |
| [`docs/competitive-landscape.md`](docs/competitive-landscape.md) | Problem, evidence, wedge, adjacent projects |
| [`docs/observatory.md`](docs/observatory.md) | Observatory current surface, UX history, partners |
| [`AGENTS.md`](AGENTS.md) | Agent operating rules: compute, secrets, VCC limits |
| [`docs/milestone-0-worksplit.md`](docs/milestone-0-worksplit.md) | Historical Milestone 0 work split |
| [`docs/code-organization.md`](docs/code-organization.md) | Repo layout, backend & frontend stack |
| [`docs/release-infrastructure.md`](docs/release-infrastructure.md) | Artifact platforms and external-compute notes |
| [`docs/phase0-environment.md`](docs/phase0-environment.md) | Declared packages + install |
| [`docs/venice-dev.md`](docs/venice-dev.md) | Local dev narration via Venice AI |
| [`docs/k002-retro.md`](docs/k002-retro.md) | Process notes from the first real legacy eval run |
| [`docs/security.md`](docs/security.md) | Secrets policy + caveats |
| [`docs/demo-script.md`](docs/demo-script.md) | 7-beat pitch script for a 2-min Loom |
| [`NOTES.md`](NOTES.md) | Task, motivation, catalog learnings |
| [`docs/cleveland/`](docs/cleveland/) | **Separate** Cleveland Clinic / GQAI 2026 workstream |
| [`docs/qollab-hackathon.md`](docs/qollab-hackathon.md) | Qollab evidence, research limits, product surface, and IonQ hardware-credit plan |
| [`docs/kaggle-verifiable-quantum-circuit-compilation.md`](docs/kaggle-verifiable-quantum-circuit-compilation.md) | Kaggle plan: Google Quantum AI verifiable circuit compilation via kickmix (entry 2027-01-13, final 2027-01-20) |

## Layout

```
docs/            all prose (knowledge base); docs/cleveland/ is GQAI-only
src/kytos/       backend: data, features, models, eval, audit, serve
src/cleveland/   GQAI allostery pipeline (namespaced; task-specific .venv-cleveland)
submission/      competition harness (official inputs → AnnData)
tools/           dev tooling + Observatory enrichment scripts
experiments/     run outputs, one folder per run-id (cNNN-* under cleveland/)
frontend/        Observatory — static site from facts JSON + visual/
qollab/          self-contained Qollab quantum-allostery demo/source
tests/           pytest suite (tests/cleveland/ for GQAI)
data/            corpora manifest/staging (raw/ gitignored; data/cleveland/raw/ too)
```
