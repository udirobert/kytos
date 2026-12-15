# Kytos Observatory — frontend

Static site generator for Kytos's public research record. It renders committed
`experiments/*/facts.json`, `meta.json`, optional `final_result.json`, and
committed `visual/`, `narrative/`, `literature/`, and verification artifacts —
with no runtime API calls in the browser.

**Product and UX history:** [`docs/observatory.md`](../docs/observatory.md)
**Repository layout:** [`docs/code-organization.md`](../docs/code-organization.md)

## Current surface (2026-12-15)

- **Home** — current program state, best official result, active deadlines,
  and a program board across virtual-cell, VQCC, quantum hardware, and
  standing-benchmark workstreams.
- **Runs** — chronological public ledger. Runs are grouped by workstream
  rather than requiring adjacent run IDs; all `qNNN` VQCC receipts form one
  quantum-compilation chapter even when interleaved with virtual-cell runs.
- **Run detail** — provenance-first receipt: headline metrics, audit flags,
  literature/narrative when present, media, verification artifacts, and the
  measurement label (`proxy`, validation, official final, etc.).
- **Quantum** — Cleveland/GQAI hardware-measurement exhibit when the c008
  artifacts are present.
- **Shorts** — HyperFrames/chronicle publications when their manifests exist.

The public ledger is not “latest run ID wins.” Discovery uses
`meta.created_at`, then `meta.created`, then `facts.created`, with the run ID
as a stable tiebreak. That preserves chronological ordering across the `kNNN`,
`qNNN`, `bmb-*`, and infrastructure namespaces.

## Official post-season results

`experiments/<run-id>/final_result.json` is additive evidence for results
published after a frozen receipt. `frontend/observatory/runs.py` folds missing
or null values from that file into the in-memory render copy only; it never
rewrites the frozen `facts.json` or `meta.json`. The canonical example is
`k043-final-sagr-dm`, whose official hidden-test result is rendered as
`official final · hidden test panel` rather than being mixed silently with
validation measurements.

## Build locally

After recreating the main Python environment:

```bash
uv sync --python 3.12 --extra dev
uv run python frontend/build.py --experiments experiments/ --out frontend/dist/
uv run python -m http.server 8080 --directory frontend/dist/
```

`frontend/dist/` is generated and gitignored. The build prints the number of
discovered run receipts (69 as of the 2026-12-15 record refresh).

For a lightweight documentation or renderer check while the ~1.2 GiB main
environment is absent, the render-only path needs only the small Netlify
dependencies:

```bash
uv run --no-project --with jinja2 --with pillow \
  python frontend/build.py --experiments experiments/ --out /tmp/kytos-dist

uv run --no-project --with pytest --with jinja2 --with pillow \
  python -m pytest -q tests/test_build.py tests/test_observatory_runs.py
```

The first command does not exercise the scientific Python stack; use the main
environment for the full test suite.

The generator also emits per-page `<title>` and metadata, Open Graph / Twitter
cards, canonical URLs, `robots.txt`, `sitemap.xml`, `feed.xml`, per-run share
cards when Pillow is available, and a small deploy copy of verification
screenshots. Static assets live in `frontend/static/`. Set `KYTOS_SITE_URL`
(or rely on Netlify's `URL` environment variable) so canonical and sitemap
links use the production domain.

## Deploy

**Live site:** [kytosapp.netlify.app](https://kytosapp.netlify.app)

Netlify reads [`netlify.toml`](../netlify.toml). The deploy command installs
the small render-only dependencies (`jinja2` and `pillow`) and then runs:

```bash
python3 frontend/build.py --experiments experiments --out frontend/dist
```

Pushes to `main` trigger production deploys when the Netlify site is linked to
the repository; local builds do not deploy anything.

## Optional enrichment

Enrichment is pre-rendered and committed into experiment directories. It is not
required for the static site to build, and missing partner keys must not block
the renderer. Install the optional clients first with
`uv sync --python 3.12 --extra dev --extra obs` when using these tools.

```bash
uv run python tools/render_narrative.py   --run experiments/<run-id>
uv run python tools/enrich_literature.py  --run experiments/<run-id>
uv run python tools/render_visuals.py     --run experiments/<run-id>
uv run python tools/render_briefing.py    --run experiments/<run-id>
```
