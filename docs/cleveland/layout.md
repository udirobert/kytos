# Cleveland — layout & environment

**Approved 2026-09-15.** Phase 1 implemented under this tree.
Mirrors the pre–Milestone 0 environment gate used for VCC work.

---

## Directory structure

Namespaces stay under `cleveland/` so VCC and GQAI never share modules,
data paths, or experiment IDs.

```
docs/cleveland/
  README.md              # challenge brief, approach, phases
  layout.md              # this file — env + tree
  run-protocol.md        # cleveland meta/facts schemas
  architecture.md        # CTQW / CTRW / coarse-grain ADR

src/cleveland/
  __init__.py
  targets.py             # PDB IDs, chains, active-site defs
  pipeline.py            # Phase 1 orchestration
  pdb/                   # fetch + catalytic-domain parse
  graph/                 # contact graph (ENM weights), coarse-grain
  walk/                  # classical CTRW (+ CTQW stub later)
  eval/                  # Spearman gate, hit-list ranking, audit flags
  io/                    # meta.json / facts.json writers

data/cleveland/
  README.md              # manifest: PDB IDs, chains, active-site defs
  raw/                   # gitignored — PDB downloads

experiments/cleveland/
  README.md
  c001-ctrw-full-vs-coarse/
    meta.json / facts.json / config.json / codehash
    metrics/ audit/ reproduce/

tests/cleveland/
  test_contact_graph.py

tools/run_cleveland_c001.py
```

**Current exceptions to the original sketch:** Qiskit/Qiskit Aer packaging now
exists through `c006`, and the Observatory has a dedicated `/quantum/` exhibit
for the `c008` hardware receipt. There is still no per-run Cleveland namespace
integration in the main runs ledger, and the VCC harness is unchanged.
Braket/Classiq remain unadopted here.

### Run-ID convention

| Prefix | Challenge |
|---|---|
| `kNNN-*` | Virtual Cell Challenge (existing) |
| `cNNN-*` | Cleveland / GQAI |

First classical baseline: `c001-ctrw-full-vs-coarse` (Phase 1 gate **all pass**).

---

## Python environment

**`.venv-cleveland`** is a task-specific environment. As of the 2026-12 disk
cleanup it is absent locally by default; recreate it from the committed freeze
file:

```bash
uv venv --python 3.12 .venv-cleveland
uv pip install --python .venv-cleveland/bin/python \
  -r docs/cleveland/requirements-freeze.txt
uv pip install --python .venv-cleveland/bin/python -e . --no-deps
```

The freeze includes the historical runtime (`numpy`, `scipy`, `networkx`,
BioPython, scikit-learn, pytest) plus Qiskit/Qiskit Aer for the c006 packaging
work. The editable `kytos` install is installed with `--no-deps` because the
freeze already carries the task-lane dependencies.

Do **not** install torch/scanpy into `.venv-cleveland`. Do **not** install
Qiskit into `.venv` / `.venv-science`. Qiskit lives only in `.venv-cleveland`
for `c006` packaging.

No hard ABI conflict with the VCC stack — the split is operational hygiene
against Phase 2 SDK bloat on an 8 GB Mac.

---

## Secrets

| Var | Where | Notes |
|---|---|---|
| `MOTH_API_KEY` | `.env` only (gitignored) | Placeholder in `.env.example` |
| `MOTH_API_BASE_URL` | `.env` / example | default `https://api.mothquantum.com` |

Scanner: `tools/scan_secrets.py` matches `\bmoth_[A-Za-z0-9]{16,}\b`.
