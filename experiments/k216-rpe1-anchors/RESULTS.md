# k216 — rpe1's anchors, and two generalisations that do not survive them

> **Correction (k224, 2026-12-15):** the aggregate means below used schema-v1 expression/clamp semantics. `K=300` remains better than `K=150` within gated rpe1 arms (**0.2820 vs 0.2533**), but “`K=300` ships for both” is withdrawn. Current spans are in `experiments/anchors/rpe1-cell-vcc2026.json`.


Measurement run (2026-11-26, no hypotheses; `measurement_only`). Same 150 random
rpe1 targets as k207d/k215, same pinned scorer. Receipts:
[`result-null.json`](result-null.json), [`result-replicate.json`](result-replicate.json);
anchors at [`experiments/anchors/rpe1-cell-vcc2026.json`](../anchors/rpe1-cell-vcc2026.json).

| metric | floor (`context_mean`) | ceiling (replicate) | span |
|---|---|---|---|
| `pds_cosine` | 0.4796 | 0.9256 | 0.446 |
| `fid` | 0.00003 | 0.8214 | 0.821 |
| `reach` | 0.0915 | 0.9854 | 0.894 |
| `jaccard` | **0.0134** | 0.3647 | 0.351 |
| `nmae` | 0.9762 | 0.4931 | 0.483 |
| `mse` | 0.02598 | −0.00113 | 0.0271 |

## Anchored ranking of k215's arms

| arm | mean of six (clamped ≥ 0) | `pds` | `fid` | `reach` | `jaccard` | `nmae` | `mse` |
|---|---|---|---|---|---|---|---|
| **a90k300** | **0.2675** | 0.940 | 0.223 | 0.173 | 0.211 | +0.059 | −0.018 |
| a90k150 | 0.2593 | 0.942 | **0.251** | 0.160 | 0.204 | −0.059 | −0.098 |
| a90 | 0.2412 | 0.945 | 0.087 | 0.156 | 0.145 | +0.071 | +0.042 |
| a75 | 0.2402 | 0.946 | 0.087 | 0.147 | 0.148 | +0.071 | +0.042 |
| base | 0.2359 | 0.924 | 0.087 | 0.142 | 0.149 | +0.071 | +0.042 |

## Correction 1 — `K` is not context-sized after all; `K = 300` wins both

k215 concluded "the best `K` is context-sized, 300 on k562 but 150 on rpe1",
from **raw** `fid` (rpe1 0.206 at K=150 vs 0.183 at K=300). Anchored, that
reverses: **a90k300 0.2675 > a90k150 0.2593**, because the smaller cut pushes
`nmae` (1.005 vs floor 0.976) and `mse` (0.0286 vs floor 0.0260) *below their
floors*, where they contribute nothing, while also giving up `reach` and
`jaccard` span. On k562 the same comparison is 0.2909 vs 0.2652, so **`K = 300`
is the best measured point in both contexts.**

That is rule 1 of the readiness program violated in miniature — I ranked on a
raw channel one step before its anchors existed, and the ranking flipped. The
raw ordering is real and stays in k215's record; the *shipped* conclusion is
`K = 300` for both, and `K` joins amplitude as something to be fitted **only
against the span**, never against a single raw metric.

## Correction 2 — two of k213's verdicts were k562 facts, not metric properties

- **`jaccard` is not dead everywhere.** k562's floor is 0.1467 and ours sat at
  0.1471, so the channel looked like chance. rpe1's floor is **0.0134** (its
  reference DE sets are ~5× smaller) and our arms reach **0.211 of span** —
  a live channel. "jaccard measures chance overlap" is true of the k562 cell
  count, not of the metric.
- **`mse` is not below the floor everywhere.** k562 base `mse` sits at −0.515
  of span (worse than predicting controls); **rpe1 base is +0.042** (better).
  The expression deficit is a k562 generator fit, not a universal property.

Both corrections make the same point as k208 and k214: **a metric's meaning is
its anchors in that context.** Floors must be measured per context, and no
verdict about a channel travels without one.

## Where the headroom now is

| channel | k562 span | rpe1 span | comment |
|---|---|---|---|
| `pds` | 0.847 | 0.940 | nearly saturated; little left |
| `fid` | 0.678 | 0.223 | **the largest gap in the project** |
| `reach` | 0.221 | 0.173 | weak in both |
| `jaccard` | 0.0 (clamped) | 0.211 | context-dependent |
| `nmae` | 0.0 | 0.059 | dead-to-marginal |
| `mse` | 0.0 | 0.042 | dead-to-marginal |

**`fid` is the only channel with a large, measured, addressable gap in both
contexts** — 0.32 of span on k562, 0.60 on rpe1. That is precisely what a
sign-correctness head (program P2) targets, and it is now the top of the list.
