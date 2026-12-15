# Observatory substantiation — claims, stats, and UI placement

Status: **ACTIVE maintainer crib sheet** · Owner: udingethe · Started: 2026-08-22 · Updated: 2026-12-15

Curated evidence for the About page, home-page program copy, and external
explanations of why the Observatory exists. **Use Tier 1 (Arc/official)
first.** Tier 2 is supporting literature. The rendered page remains the
product surface; this file is the source discipline behind it.

Companions: [`competitive-landscape.md`](competitive-landscape.md) (strategy),
[`observatory.md`](observatory.md) (product), [`vcc-postmortem.md`](vcc-postmortem.md)
(final 2026 record).

---

## Anchor claim

> Arc asks for people who know when a model is wrong for **biological rather
> than numerical reasons** — but the public challenge surface is still scores
> and rankings. The Observatory publishes scrutiny, provenance, and failure
> modes alongside every run.

Post-season extension: the same discipline now applies outside the 2026
challenge — engine-v2 measurements, quantum hardware receipts, VQCC analysis,
and standing-benchmark work all publish as receipts rather than unsupported
claims.

---

## Tier 1 — Arc / official (cite in UI)

| Stat | Value | Source / note |
|------|-------|---------------|
| 2026 registrants | **5,441** | [`vcc-postmortem.md`](vcc-postmortem.md), from the 2026 wrap-up |
| 2026 teams | **1,469** | Same |
| 2026 validation submissions | **26,827** | Same |
| 2026 final entries | **805** | Same |
| Kytos final result | **+0.1380135889**, rank **312/805** | `experiments/k043-final-sagr-dm/final_result.json` |
| Winning score | **0.4399** | Arc final results / postmortem |
| 2026 scoring | **Six-metric aggregate** | [VCC 2026](https://arcinstitute.org/news/virtual-cell-challenge-2026) |
| Metric scale | **0 = mean-response baseline**, **1 = replicate** | [cell-eval2 / vcc2026](https://pypi.org/project/cell-eval2/) |
| Public build window | **78 days** — Aug 20 → Nov 5, 2026 | Challenge timeline; concluded |
| 2025 registrants | **5,000+** from **114 countries** | [2025 wrap-up](https://arcinstitute.org/news/virtual-cell-challenge-2025-wrap-up) |
| Perturb-seq QC | ~**1,000** cells/perturbation; **>50k** UMIs/cell; **83%** cells >80% knockdown | [Behind the data](https://arcinstitute.org/news/behind-the-data-virtual-cell-challenge) |

### Approved phrases (user-facing)

- *"Six metrics because one score wasn't enough — we publish what the leaderboard can't."*
- *"The final entry scored +0.138 on the hidden test panel, rank 312 of 805 — and the receipt shows which channels carried it."*
- *"Scores come from the official challenge scorer; audit flags and provenance are separate and reproducible."*
- *"The Observatory is now a program-wide ledger: validation, official final, proxy, and hardware measurements are labeled rather than blended."*

Do **not** describe k043's official hidden-test result as a validation score.
The UI label is `official final · hidden test panel`.

---

## Tier 2 — Literature (About → Sources only, or one clause max)

| Claim | Source |
|-------|--------|
| Deep perturbation models don't consistently beat linear baselines | [Nature Methods 2025](https://www.nature.com/articles/s41592-025-02772-6) |
| scFMs don't consistently beat simpler baselines under shift | [Genome Biology 2025](https://link.springer.com/article/10.1186/s13059-025-03574-x) |
| Different metrics → different rankings; global ≠ perturbation-specific | [VC benchmark 2026](https://arxiv.org/html/2604.27646v1) |
| Common metrics misrepresent performance; DL often below simple baselines | [bioRxiv 2026.02.14](https://www.biorxiv.org/content/10.64898/2026.02.14.705879v1) |
| Evaluation protocols vary → incomparable conclusions | [scPertEval](https://www.biorxiv.org/content/10.64898/2026.07.23.740433v1.full.pdf) |

---

## Live examples — use current receipts, not k001 mock numbers

The old k001 Milestone 0 example used mock/probe metrics and should no longer
be quoted as evidence. Prefer one of these current examples:

| Example | What it proves |
|---------|----------------|
| **k043-final-sagr-dm** | Official hidden-test measurement integrated after the season without rewriting the frozen submission receipt; validation and final are explicitly labeled. |
| **k223-execution-rehearsal** | Submission execution can be rehearsed end-to-end with fail-closed tamper checks before spending real slots. |
| **k207c–k216 engine-v2 anchors** | Cell-level metrics are only interpretable against per-context floors/ceilings; no universal amplitude or recipe. |
| **c008-moth-qpu-tomography** | Hardware receipts can be published with the negative/decoherence result intact rather than marketing only positive correlation. |

---

## UI placement map

| Location | What to show | Density rule |
|----------|--------------|--------------|
| **Home** | Best official result, latest publication, active deadlines, program board | Lead with one official number; no citation wall |
| **Runs index** | Chronological receipts grouped by workstream; score chart labels measurement class | One line per run; official final marked `†` |
| **Run detail** | This run only: metrics, flags, provenance, artifacts, measurement label | Provenance first; no literature dump |
| **About** | Why the Observatory, official-vs-Observatory comparison, program continuation | Short evidence strip + collapsible sources |
| **Quantum** | Hardware-measurement receipts and caveats | Same receipt discipline as virtual-cell runs |

---

## What not to claim

- We replace the official scorer or leaderboard.
- We outperform STATE/GEARS/other predictors without a direct scored comparison.
- Audit flags are ground truth — they are deterministic sanity checks,
  published for critique.
- Proxy or validation measurements are official hidden-test results.
- A positive correlation fragment implies quantum advantage or validated biology.

---

## Maintenance

- If `final_result.json` changes or another post-season result is retrieved,
  update the Tier 1 table and the run registry together.
- If a run's measurement class changes (`proxy`, validation, official final,
  hardware receipt), update the UI copy before reusing it externally.
- Keep k001/k002-era examples clearly labeled as Milestone 0/probe artifacts.
- Refresh field-size numbers only from the postmortem or an Arc primary source.
