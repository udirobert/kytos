# k211 — can we make the engine emit confidently-signed DE genes?

Written **2026-11-26, before the run.**

## The problem this attacks

On the VCC 2026 panel our DE family was `fid` 0.0355, `reach` 0.0718, `jaccard`
0.0015 — the winner needed roughly 0.3–0.5 on those. That is the whole gap
(0.138 vs 0.440). On our own held-out harness the same engine does far better
(k562 random-150, `w-4`: `fid` 0.434, `reach` 0.294, `jaccard` 0.147), so the
mechanism to fix is not "the generator" in the abstract — it is that the effect
vector spreads a small response over thousands of genes with varying confidence,
and the scorer only credits genes that individually cross significance.

## Two knobs, both in the effect, neither touching the generator

1. **Evidence sharpening** `γ`: `effect = s · lfc_hat · de_prob^γ`. At `γ = 1`
   (shipped) a gene with `de_prob = 0.3` keeps 30% of its effect. At `γ = 3` it
   keeps 2.7% — the response concentrates on genes the L2 head believes in.
2. **Mass-preserving sparsification** `K`: keep the top `K` genes by
   `|lfc_hat · de_prob|`, zero the rest, then rescale the kept entries so
   `Σ|effect|` is unchanged. Total perturbation magnitude is held fixed while
   the number of genes carrying it falls — the opposite of the k206 hard-zero
   failure, which dropped 99.9% of the effect and produced NaN.

## Design

Cell-level, pinned `vcc2026` scorer, 150 random held-out targets, k562 at the
calibrated `s = 4`. 8 arms: `base` (γ1, K0 = exactly `w-4`), `g2`, `g3`,
`k500`, `k200`, `k50`, `g3k200`, `g3k50`. Needs a new `--stage de` in
`tools/modal_k207_cell_score.py`.

## Predictions

**P1 (determinism).** `base` reproduces k207c `w-4` exactly: `pds` 0.87517,
`fid` 0.43373, `reach` 0.29400, `jaccard` 0.14712. The pipeline was already
shown bit-deterministic across containers.
*Falsified by any difference at 5 decimals.*

**P2 (we are precision-limited, not recall-limited).** `k200` raises `jaccard`
by **≥ 0.03** over `base` while `reach` falls by **≤ 0.03**. `jaccard` punishes
a diffuse predicted set quadratically, so a precision problem shows up as a
large jaccard gain for a small recall cost.
*Falsified if the jaccard gain is < 0.01 or reach falls by more than 0.05.*

**P3 (sharpening helps direction).** `fid` rises monotonically with `γ`:
`g3 > g2 > base`.
*Falsified if either `g2` or `g3` is at or below `base`.*

**P4 (there is a floor, not a monotone win).** `k50` is worse than `k200` on
both `jaccard` and `reach` — real DE sets are 40–350 genes, so 50 confident
genes cannot cover them.
*Falsified if `k50 ≥ k200` on `jaccard`.*

**P5 (no channel is wrecked).** Every arm keeps `mse ≤ 0.02`, and `k200` holds
`pds` within 0.02 of `base`.
*Falsified otherwise.*

**Decision rule.** If P2 and P3 hold, the shipped recipe becomes
`effect = s · lfc_hat · de_prob^γ*` with `K*` from this table, and the k207f
store refit carries a second, DE-family-fitted exponent instead of γ = 1
(chosen now on the metric that actually carries a third of the score, not on a
delta-space Pearson). If they do not hold, the DE family is limited by the
signature content itself and the next move is a new source (k210), not a knob.
