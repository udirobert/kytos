# Kytos — Code organization & stack

Started: **2026-08-22**. Updated for the post-season workspace on
**2026-12-15**. This is the layout and framework decision record. It answers
two questions: (1) how is the repository organized, (2) what goes in the
"backend" vs the **Observatory** frontend, and with which stacks. Some early
Milestone 0 details remain historical; where they conflict with current code,
the implementation and `frontend/README.md` are authoritative.

See [`observatory.md`](observatory.md) for the visual build-in-public plan.

---

## 1. Principles

Drawn from `NOTES.md §4` and the existing repo:

1. **Build the surfaces that earn trust early.** The Observatory (visual
   experiment tracker + critique loop) shipped on day 1 of the 2026 season and
   remains the program surface. Inference API serving (elcaro) remains
   deferred.
2. **Deterministic core, LLM narration only.** Numbers and charts come from code;
   any human-facing prose is rendered *from* a facts JSON (`matcha`), never
   independently. Partner APIs enrich around facts — they never invent metrics.
3. **Visual and engaging by design.** fal-generated hero imagery and share cards
   are first-class artifacts, not logos. The run page is the demo surface.
4. **One responsibility per package.** The backend is a single importable
   package (`src/kytos/`) split by concern, so any piece can be tested and
   swapped without entangling the rest.
5. **Provenance on everything.** Every artifact path + config + seed + code hash
   in a `meta.json` (see `docs/run-protocol.md`).
6. **Any data this project consumes is untrusted.** Parse defensively; never
   let an external file drive code execution.

---

## 2. Repository layout (monorepo, package-per-concern)

```
kytos/
├── README.md              # concise entry point → docs/  (no deep detail here)
├── docs/                  # ALL prose lives here (this repo's "knowledge base")
│   ├── vcc-two-track-strategy.md # HISTORICAL 2026 validation-first gates
│   ├── vcc-2027-program.md     # ACTIVE post-season readiness program
│   ├── engine-v2-plan.md       # ACTIVE engine-v2 status board
│   ├── observatory.md         # build-in-public surface: visual UX, partner tech
│   ├── competitive-landscape.md  # problem, evidence, wedge, adjacent projects
│   ├── architecture.md        # model-stack ADR (Layer A/B, gates)
│   ├── code-organization.md   # THIS FILE
│   ├── release-infrastructure.md # GitHub / HF / Kaggle / VPS artifact map
│   ├── phase0-environment.md  # declared packages + install
│   ├── run-protocol.md        # run-IDs, meta.json, facts.json, provenance
│   ├── security.md            # secrets policy + caveats
│   ├── signature-content-impasse.md # dated decision record (revised 2026-09-22)
│   ├── kNNN-*.md              # dated design/retro docs — read their status banners
│   ├── milestone-0-worksplit.md, demo-script.md, build-in-public.md, venice-dev.md, vcc-2026-chronicle-plan.md
│   ├── cleveland/             # GQAI docs (separate workstream — cNNN-* runs)
│   └── chronicle/             # short-pack scripts, context layer, glossary, manifest
│
├── src/kytos/             # the backend — one importable package
│   ├── data/            # corpus loaders + the gene-space alignment layer
│   ├── features/        # context conditioning (basal-derived features: mean, var, rank, sparsity)
│   ├── models/          # Layer A (gene-level transfer) + Layer B (single-cell sampler)
│   ├── eval/            # scorer/eval wrappers, facts.json assembly, metrics
│   ├── audit/           # biological sanity layer (deterministic rules)
│   └── serve/           # deferred thin-API placeholder — elcaro pattern
│
├── src/cleveland/        # GQAI workstream (separate namespace — docs/cleveland/)
├── qollab/               # self-contained Qollab quantum-allostery follow-on source
│
├── frontend/             # Observatory — static site generator & design system
│   ├── build.py          # static generator → dist/
│   ├── observatory/      # Python engine, data loaders, Plotly charts, Jinja renderer
│   │   ├── templates.py  # Jinja2 environment config
│   │   └── templates/    # base.html, page layouts, component partials (matrix, journey, disclosure, agent_trace)
│   ├── static/           # CSS (glassmorphism), site.js, vessel3d.js (Three.js WebGL)
│   └── dist/             # generated deploy artifact; gitignored locally
│
├── tools/                # dev + enrichment tooling + Modal runners (~179 Python files)
│   ├── scan_secrets.py   # pre-commit secrets scanner (~120 lines, pattern-based)
│   ├── render_narrative.py   # OpenAI (prod) or Venice (dev): facts → narrative/report.md
│   ├── check_narrative.py    # deterministic: digest grounding check → verification/
│   ├── enrich_literature.py  # Tavily: audit flags → literature/
│   ├── pioneer_ner.py        # Pioneer GLiNER2 biomedical entity extraction (LoRA fine-tuned)
│   ├── enrich_newsroom.py    # Tavily: audit flags → newsroom/research.json
│   ├── render_visuals.py     # fal: facts + metrics → visual/hero, share-card
│   ├── render_briefing.py    # fal veed/fabric-1.0: image + audio → visual/briefing.mp4
│   ├── render_anthem.py      # ElevenLabs Music: facts.json → sung sign-off audio
│   ├── holo_audit.py         # Holo VLM: Playwright screenshot → render verification
│   ├── planted_signal.py     # Planted-signal self-test: planted failures → audit rules
│   ├── prep_vcc2025_validation.py  # VCC 2025 validation data preparation
│   ├── build_audit_context.py      # Build audit context from prediction h5ad
│   ├── run_enrichment.sh     # one-shot: audit → facts → all enrichers → refresh
│   ├── modal_*.py            # Modal jobs: build/submit/score runners (~94 files)
│   ├── run_kNNN_*.py         # full-panel builders/submitters (run-ID prefixed)
│   └── track2/               # Track-2 training scripts (conditional MLP, Nebius bootstrap/stage)
│
│   (partner keys: `.env.example` → `.env` at repo root — gitignored;
│    local narration: Venice — see docs/venice-dev.md)
│
├── submission/           # competition harness (the load-bearing contract)
│   ├── script.py         # official inputs → scorer-compatible AnnData
│   └── fixtures/         # smoke-test inputs + committed outputs
│
├── experiments/          # run outputs — artifacts + meta.json per run
│   ├── cleveland/        # GQAI run outputs (cNNN-* IDs)
│   ├── _embargoed/       # tracked historical receipts; 2026 embargo lifted
│   └── README.md         # → points at docs/run-protocol.md
├── data/                 # corpora manifest/staging; raw/ is gitignored
├── chronicle/            # HyperFrames specimen video projects (heavy renders gitignored)
├── broadcast-desk/       # HyperFrames composition project (local scratch, gitignored)
├── notebooks/            # Kaggle smoke notebooks (k004)
├── tests/                # pytest suite (+ tests/cleveland/)
└── AGENTS.md, NOTES.md, netlify.toml, uv.lock, .pre-commit-config.yaml, .ruff.toml, .gitignore
```

**What lives where:** `submission/`, `tools/`, `experiments/`, `data/` stay
top-level (external-contract-facing). `src/kytos/` is the scientific backend;
`frontend/` is the Observatory; enrichment lives in `tools/` and writes back
into `experiments/<run-id>/`.

---

## 3. Backend — stack

The "backend" is the thing that computes. In the post-season program it is
still the pipeline/tooling layer rather than a web service; `src/kytos/serve/`
remains a deferred placeholder for any future thin API. **One language, one
env manager, one test runner.**

| Layer | Stack | Phase |
|---|---|---|
| Runtime / env | Python 3.12 + `uv` (3.14 lacks torch wheels) | now |
| Data & arrays | `numpy`, `scipy`, `pandas`, `polars`, `anndata`, `h5py/hdf5plugin` | now |
| Single-cell | `scanpy`, `scvi-tools` | now |
| Modeling | `torch` (existing model/eval stack; new training only through program gates) | now |
| Eval | `cell-eval2`/`vcc2026` pinned @`5e64833` v0.16.0 (contract smoke-tested; real scoring on Modal); legacy `cell-eval` 0.8.2/`pdex` for historical checks | now |
| Tests | `pytest` | now |
| Lint/format/secrets | `ruff` + `tools/scan_secrets.py` via pre-commit | now |
| **API serving** | **FastAPI + uvicorn + pydantic** | **deferred; no active service** |

**Do not add** to the backend by default: Docker/Kubernetes, message queues, a
database, or an ORM. A `experiments/` directory plus frozen CSVs is the durable
store unless a future program gate explicitly changes that contract.

---

## 4. Observatory frontend — stack

The Observatory is the **visual, engaging** human-facing surface. It renders
from committed artifacts only; enrichment runs at build time and commits outputs.

### Pages

| Page | Current role |
|---|---|
| Home | Program state, best official result, active deadlines, and the cross-workstream program board |
| About | Program context, evidence framing, and comparison with adjacent projects |
| Runs | Chronological cross-namespace ledger, grouped into explicit workstream chapters with run cards and score visualization |
| Run detail | Provenance-first experiment receipt: metrics, audit flags, narrative/literature when present, verification, media, and immutable artifact links |
| Quantum | Cleveland/GQAI hardware-measurement exhibit when c008 artifacts are present |
| Shorts | HyperFrames/chronicle publication pages when their manifests exist |

### Stack

| Layer | Stack | Status |
|---|---|---|
| Static generator | Python `frontend/build.py` → HTML | shipped |
| **3D vessel** | **Three.js r169** (import map, jsDelivr CDN) — `frontend/static/vessel3d.js` | **shipped — core to UX** |
| Charts | Plotly (from committed CSVs) | shipped |
| Post-processing | UnrealBloomPass, EffectComposer (Three.js addons) | shipped |
| Narration | OpenAI (prod) or **Venice** (local dev) via `render_narrative.py` | shipped |
| Literature | Tavily via `tools/enrich_literature.py` | shipped |
| **Visuals** | **fal via `tools/render_visuals.py`** | shipped |
| Interactive SPA | React + Vite | only if a page needs it later |

**Default:** custom static generator + **real-time 3D vessel** + Plotly + fal
hero/share assets per run.

### Frontend file layout

```
frontend/
├── build.py                # static generator → dist/ (with content-hash cache-busting)
├── observatory/
│   ├── render.py           # HTML rendering — home, about, runs index, run detail, quantum
│   ├── data.py             # loads facts.json, metrics, narrative, literature, NER
│   ├── charts.py           # Plotly score visualization
│   ├── meta.py             # <head> tags, SEO, social, import map for Three.js
│   ├── runs.py             # RunSummary, discovery, ordering, final_result integration, workstreams
│   ├── sharecard.py        # per-run Open Graph card renderer
│   ├── shorts.py           # HyperFrames/chronicle publication loader/renderer
│   ├── templates.py        # Jinja2 environment
│   └── templates/          # base, pages, and component partials
├── static/
│   ├── vessel3d.js         # Three.js κύτος vessel — 3D scene
│   ├── site.js             # Plotly, UI behavior, scroll reveal, SVG fallback
│   ├── style.css           # responsive design system
│   ├── favicon.svg         # κύτος vessel icon
│   ├── og-image.png        # social share image
│   ├── site.webmanifest    # PWA manifest
│   └── apple-touch-icon.png
└── dist/                   # generated output; gitignored, rebuilt by Netlify
```

### Partner technology map (hackathon + ongoing)

| Partner | Integration point | Hard rule |
|---|---|---|
| **OpenAI** | `tools/render_narrative.py` (prod) + TTS for briefings | Output must cite `facts.json` fields |
| **Venice** | Same script when `NARRATION_PROVIDER=venice` — **local dev only** | Private inference; see [`venice-dev.md`](venice-dev.md) |
| **Tavily** | `tools/enrich_literature.py` → `literature/*.json` | Empty on failure; never blocks build |
| **fal** | `tools/render_visuals.py` → `visual/hero.png`, `share-card.png` | Gen media for engagement; not metric source |
| **fal + VEED** | `tools/render_briefing.py` → `visual/briefing.mp4` via `veed/fabric-1.0` | Image + audio → talking video; core demo moment |
| **Three.js** | `frontend/static/vessel3d.js` — 3D vessel instrument | Renders from `facts.json` only; SVG fallback if WebGL unavailable |
| **Holo VLM** | `tools/holo_audit.py` — independent render verification | Playwright screenshots + VLM diff vs `facts.json`; degrades to skip without `HAI_API_KEY` |

Optional: Pioneer (critique classification) — post-Milestone 0.

Problem / wedge / adjacent projects: [`competitive-landscape.md`](competitive-landscape.md).

### Visual design

The current visual system is the implementation in `frontend/static/style.css`
plus the page summaries above. The Milestone 0 direction — full-bleed vessel
imagery, editorial typography, and glassmorphism evidence panels inspired by
[cell-architecture-studio](https://github.com/cclank/cell-architecture-studio)
and [plant-dna](https://github.com/thebuggeddev/plant-dna) — remains the
historical design reference rather than a literal current-layout contract.
Historical spec: [`observatory.md §3`](observatory.md#3-experience-design--visual-first).

### Frontend rules (hard)

1. Render **only** from committed run artifacts: `facts.json`, `meta.json`,
   optional `final_result.json`, CSVs/JSON evidence files, and committed
   `visual/` / verification media. No live LLM or fal calls in the browser.
2. Pre-render enrichment; static `frontend/dist/` must build with zero API keys.
3. Every narrative sentence links to its source fact field.
4. fal / Fabric media are **first-class** — briefing on run detail, hero + share card.
5. The 3D vessel renders from the same `facts.json` data — zero API calls at view time.

---

## 5. Dependency & build hygiene

- **uv** is the single tool for env + package resolution. Declare deps in
  `pyproject.toml` (root) as the source of truth.
- **Node toolchain is absent by design** at repo root. If a page needs React,
  it gets its own `frontend/package.json` — never at root.
- Partner API keys live in env / local secrets only (see `docs/security.md`).
- Ruff + secrets scan on every commit. No CI yet — hooks are the local gate.

---

## 6. Open questions to resolve as we go

1. ~~Deploy target for `frontend/dist/`~~ → **Netlify** (`netlify.toml`)
2. MkDocs vs all-in-one Python generator for Observatory layout — decide Milestone 0.
3. fal model for hero still vs Fabric source frame (same image or separate).
4. Interactive UMAP on run detail — emit JSON from Layer B before Phase 2 ends.
5. Post-challenge serving (elcaro / x402) — decide after Nov 5.
