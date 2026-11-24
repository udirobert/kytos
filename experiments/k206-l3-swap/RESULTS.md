# k206 — L3 interface swap: results

Measured **2026-11-24** against [`PREDECLARED.md`](PREDECLARED.md).
Machine-readable: [`facts.json`](facts.json); per-context arm dumps:
[`k562.json`](k562.json) · [`rpe1.json`](rpe1.json) ·
[`jurkat.json`](jurkat.json) · [`hepg2.json`](hepg2.json).
Tool: `tools/modal_k206_l3_swap.py` (Modal CPU, `MODAL_PROFILE=thepapajams`).

## Setup

Two evidence sources scored on identical held-out targets, both masked so no
same-context evidence reaches them:

| source | store | what it is |
|---|---|---|
| `cal` | `k205-deset/bmb-<ctx>-20261123` | **L2 output as shipped**: EB-shrunk `lfc_cal` |
| `hat` | `k204-meta/bmb-<ctx>-20261123` | L1 consensus `lfc_hat`, unshrunk |

`de_prob` is the L2 head for every arm. Held-out sets are the STATE test
splits (968 / 1061 / 1084 / 945 targets; the counts match BMB's test-half
rows), truth is the same context's L0 store. cell-eval 0.8.2 `minimal`
profile on a 300-target subsample per context; numpy DE metrics on the full
set; `alpha` (amplitude) is fit on **visible** targets only.

## Headline (median per-target Pearson on held-out targets)

| ctx | `cal` shipped | `hat` consensus | `hat_soft` = consensus×de_prob | shipped→best |
|---|---|---|---|---|
| k562 | 0.100 | 0.151 | **0.215** | +0.115 |
| rpe1 | 0.059 | 0.099 | **0.120** | +0.061 |
| jurkat | 0.156 | 0.206 | **0.244** | +0.088 |
| hepg2 | 0.142 | 0.187 | **0.222** | +0.080 |

Same ordering on DE-set precision@30 (fraction of the predicted top-30 that
are truly DE at q<0.05): `hat_soft` 0.271 / 0.393 / 0.306 / 0.330 vs `cal`
0.165 / 0.270 / 0.194 / 0.216 — +0.11 to +0.15 absolute.

Both effects are **consistent across all four contexts**, which is what makes
them believable rather than harness noise:

1. **The L2 EB shrinker is a regression.** `lfc_cal` is *worse than the raw
   consensus it shrinks* on every direction metric, in every context
   (+0.040…+0.051 Pearson, +0.05…+0.08 top-30 precision lost). As written
   (λ = per-target gene variance / (that + se²)) the shrinker mostly encodes
   the scale of the target's own dispersion, not how noisy the consensus is.
2. **`de_prob` as a multiplier is a real gain** (+0.022…+0.063 Pearson,
   +0.05…+0.07 top-30 precision over the same source), also in every context.

So the winning interface is `lfc_hat × de_prob` — a **soft weight**, not the
hard DE-set zeroing §7 specifies.

## Predictions vs outcome

| # | verdict | evidence |
|---|---|---|
| H1 hard gating raises `de_overlap50` | **falsified** | gate@0.64 is below dense on overlap and top-30 precision in all four contexts (k562 0.006 vs 0.016 / 0.176 vs 0.218) |
| H2 hard gating costs `pearson_delta` | **confirmed, worse than predicted** | thr ≥ 0.64 returns NaN from cell-eval (degenerate vector); thr 0.70/0.80 keep 1–2 nonzero genes per target |
| H3 `disc` flat-to-up under gating | **untestable here — harness defect** | `disc` is scale-dependent in this delta-space harness (0.655 → 0.500 for the identical ranking after an α rescale), so it cannot arbitrate arms at different amplitudes |
| H4 α > 1 (consensus under-shoots) | **falsified in direction** | α = 0.033 / 0.022 / 0.022 for `hat` in k562 / jurkat / hepg2 → the consensus is ~30–50× *over*-scaled vs measured deltas; only rpe1 (different store units) gives 3.6. The mae half held: −38% (0.0260 → 0.0159) |
| H5 soft gate is the best compromise | **confirmed, and it is the winner outright** | best arm on Pearson *and* top-30 precision in all four contexts |
| H6 count calibration lands 22–44 | **predicate was wrong, not the arm** | measured regime on these held-out targets is 69 / 522 / 113 / 183 DE genes per target at q<0.05. The 22–44 band is the 400-cell VCC pseudobulk regime, not this one |

## Two things the design doc gets wrong

- **§7 "non-DE genes get zeroed cleanly."** Zeroing is what loses signal.
  The measured interface keeps every gene and *weights* it by `de_prob`.
  A DE-set is not the right hand-off between L2 and L3.
- **§5 `lfc_cal`.** The shrinker must be refit (or dropped) before it ships;
  as built it costs more than it buys. `lfc_hat × de_prob` is the current best
  calibrated-effect definition.

## First honest out-of-context number for the L2 head

`de_prob` AUROC against the held-out targets' own q<0.05 calls:
**0.613 (k562) · 0.669 (rpe1) · 0.738 (jurkat) · 0.726 (hepg2)** vs 0.796
measured in-distribution at training time. The head transfers — but k562, the
one context with a same-context label store (dropped for compliance), loses
the most. Ranked-DE prediction from other lineages is real but weak, which is
consistent with it being useful as a weight and useless as a hard gate.

## Correction (2026-11-24, from k206b)

The α values above were fitted on **held-out** rows — the harness passed the
eval rows into the amplitude fit, so the `mae` improvements are optimistic and
the amplitudes themselves are not shippable. Every Pearson and DE-precision
number here is scale-invariant and stands unchanged. Honest visible-fit
amplitudes: 0.0414 / 1.745 / 0.0205 / 0.0240 (k562 / rpe1 / jurkat / hepg2),
measured in `experiments/k206b-l3-store/`.

## Next

- k206b: refit `lfc_cal` as `lfc_hat × de_prob` with a per-context amplitude α
  fit on visible targets; re-run this harness as the acceptance test.
- Feed `hat_soft` slices into `tools/bmb/build_evidence.py` + `predict.py`, and
  re-run `tools/modal_bmb_devscore.py` so the bundle carries the winning arm.
- Norman combos are unaffected (separate additive path).
