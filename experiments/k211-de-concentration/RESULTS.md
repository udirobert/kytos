# k211 — the DE family is not a shaping problem. It is a *sign-ordering* problem.

Run **2026-11-26**. Tool: `tools/modal_k207_cell_score.py --stage de` (new
`gamma`/`top_k` knobs in `_effect`). Pinned `vcc2026` scorer, k562, **150 random
held-out targets**, amplitude fixed at the calibrated `s = 4`. Pre-declaration:
[`PREDECLARED.md`](PREDECLARED.md) — filed before the run.
Receipts: [`arms/`](arms/) (`result-<arm>.json`, `agg.csv`, `de-facts.json`).

| arm | `pds` | `fid` | `reach` | `jaccard` | `nmae` | `mse` |
|---|---|---|---|---|---|---|
| **base** (γ1, K0) | **0.8752** | **0.4337** | **0.2940** | 0.1471 | 1.012 | 0.00931 |
| γ2 | 0.8788 | 0.2853 | 0.2434 | **0.1748** | 1.000 | 0.00682 |
| γ3 | 0.8647 | 0.1882 | 0.2205 | 0.1589 | 1.001 | 0.00634 |
| K500 | 0.8570 | 0.4352 | 0.2801 | 0.1321 | 1.037 | 0.00891 |
| K200 | 0.8564 | 0.3930 | 0.2494 | 0.1185 | 1.052 | 0.00823 |
| K50 | 0.8692 | 0.3036 | 0.1850 | 0.1015 | 1.058 | 0.00716 |
| γ3+K200 | 0.8566 | 0.1832 | 0.1918 | 0.1564 | 1.011 | 0.00638 |
| γ3+K50 | 0.8533 | 0.1620 | 0.1857 | 0.1565 | 1.019 | 0.00629 |

## Verdicts against the filed predictions

**P1 — determinism — HELD to 16 digits.** `base` reproduced k207c's `w-4` exactly
(`pds 0.8751677852348992`, `fid 0.4337310635924918`, `reach 0.2940034585369543`,
`jac 0.1471170959112293`). Two separate Modal containers, separate calendar
days, identical digits. The harness is now a measuring instrument.

**P2 — "we are precision-limited, so top-200 sparsification buys jaccard" —
FALSIFIED.** K200 moved `jaccard` the wrong way (0.1185 vs 0.1471) *and* cost
reach (0.2494 vs 0.2940). Sparsification is not a win at any K: K500, K200 and
K50 all lose jaccard. Our predicted DE set is **not** too diffuse for this
metric; cutting genes removes credited genes.

**P3 — "fidelity rises monotonically with γ" — FALSIFIED.** It falls:
0.4337 → 0.2853 → 0.1882. Sharpening confidence hurts direction fidelity. γ2 is
the only arm that beats base on anything structural (`jaccard` +0.028, `pds`
+0.004, `mse` −0.0025), and it pays 0.148 `fid` and 0.051 `reach` for it — a
reshuffle along the same anti-correlated frontier we have been stuck on since
k038, not a gain.

**P4 — "there is a floor" — HELD.** K50 (0.1015) < K200 (0.1185) on jaccard.

**P5 — "no channel is wrecked" — HELD.** Every arm keeps `mse ≤ 0.01`; K200's
`pds` is 0.0188 below base, inside the 0.02 band.

## Why the knobs could not work — read from the scorer's own spec

The pinned revision documents the two metrics precisely
(`docs/metrics.md` at `5e648335…`), and neither is a set-overlap quantity:

- **`de_wilcoxon_direction_fidelity_yield_raw`** = correct-sign count ÷
  `max(|pred significant|, N_conf)` — a *yield* over the reference-significant
  budget.
- **`de_wilcoxon_direction_reach_raw`** = `k*`, the **deepest prefix of the
  p_adj-ranked list whose running directional purity stays at or above
  `REACH_PURITY_FLOOR = 0.9`**; it computes **zero** when purity never reaches
  the floor.

So both read **the direction of the head of a ranking**, with a hard purity
gate. Redistributing magnitude — sharpening γ or truncating K — cannot buy that:
truncation shrinks the adjudicable intersection (fewer credited genes, `k`
falls) and sharpening changes which genes dominate without making their *signs*
more reliable. The measured result is exactly what the definitions predict.
The one thing these metrics do reward is a **long run of correctly-signed genes
at the head of the ranking** — up to the `N_conf` budget, which is 40–350 genes
in Replogle, not 18,533.

This also re-reads the VCC 2026 panel result: `reach` 0.0718 with `pds` 0.600 is
not "we called the wrong DE genes", it is "our ranking's head was mostly the
wrong sign within ~7% depth". And it re-reads k206: the interface question was
never about DE sets.

## What follows

The effect's **sign** is the whole DE score, and our signs come from the
borrowed consensus mean. We already own a per-gene, per-target signal that
speaks directly to sign reliability and has never been used for selection — the
L1 store's cross-source `votes_pos` / `votes_neg` / `n_voting`. k212 tests
whether gating on that agreement raises head purity (and therefore `reach` and
`fid`) at fixed amplitude, with `jaccard` conceded as secondary.
