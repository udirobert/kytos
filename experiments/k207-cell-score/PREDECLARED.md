# k207 — real cell-level score: pre-declared predictions

Written **2026-11-24**, BEFORE the run. Plan entry: `docs/engine-v2-plan.md`.

## Question

What does the shipped engine score on the official six `vcc2026` metrics when
scored by cell-eval2 against **real held-out cells** — not the delta-space
proxies every previous number has been?

## Protocol

- Context: `k562`, Replogle22 GWPS (figshare `35775507`), the same store the
  k201/k206 numbers came from.
- Held-out targets: the STATE test genes (`data/exclusions/bmb/state_test_k562.txt`,
  968 genes), of which the first `N` (default 40, then scaled) that have cells
  in the raw file.
- Controls: real NTC cells from the same file, subsampled.
- Prediction: shipped effect `α · lfc_hat × de_prob` from
  `k205-deset/bmb-k562-20261124`, pushed through `src/kytos/models/dual_moment.py`
  unchanged, 400 cells/target, seeded.
- Scorer: pinned cell-eval2 `5e648335…` with `pdex==0.3.0`, `vcc2026` preset,
  `cell-eval2 run -ap pred -ar real --preset vcc2026`.
- Second arm, same protocol: dense `lfc_hat` with no `de_prob` weight and α=1 —
  the pre-k206 interface — so the interface's gain is measured on the real
  scorer, not inferred from the proxy.

## Predictions

| # | claim | falsified if |
|---|---|---|
| P1 | the pipeline produces all six official metrics without a contract error | any preset/contract error that survives one fix |
| P2 | `pds` lands in 0.45–0.65 — the borrowed-signature transfer regime we measured in VCC 2026 (0.60), since this is the same mechanism on a different line | `pds` < 0.30 or > 0.75 |
| P3 | the weighted arm (`× de_prob`) beats the dense arm on `pds` | dense ≥ weighted by more than noise |
| P4 | the weighted arm beats dense on the DE-family metrics (`jaccard`, `reach`) more than on `pds` | the DE-family delta is smaller than the `pds` delta |
| P5 | we over-call DE: predicted DE count median lands above the measured count | predicted ≤ measured |

P2 is the load-bearing one: if a real scorer puts us outside the transfer
band, the delta-space proxies were flattering us in a way that changes what we
tell the operator.

## Kill criteria

If two attempts cannot produce a scorable pair (contract error, memory, or
extraction), record exactly what blocked and stop — do not widen to other
contexts to look for a friendlier one.

## Notes

- This scores a *subset* of held-out targets, so it is a readable estimate of
  the regime, not a leaderboard entry. The receipt will state `n`.
- The VCC 2026 column in `docs/vcc-postmortem.md` (pds 0.60, mse 0.015, nmae
  0.105, fid 0.035, reach 0.072, jac 0.0015) is the comparison we actually
  have; different panel and different cells, so treat it as a band, not a
  target.

---

# k207b — amplitude sweep (pre-declared 2026-11-24, before the run)

k207's dense arm beat the shipped arm on the real scorer, and the prime
suspect is scale: the shipped slice is `α · lfc_hat · de_prob` with α = 0.0414,
a ~24× shrink fitted in delta space. Sweep the generator amplitude directly,
on the same 40 targets, same cells, same seeds:

    effect = s · lfc_hat            (unweighted)
    effect = s · lfc_hat · de_prob  (weighted)
    s ∈ {0.0625, 0.25, 0.5, 1, 2, 4, 8, 16}

Reference points already measured: `s=1` unweighted = dense; `s≈0.0414`
weighted = shipped.

| # | claim | falsified if |
|---|---|---|
| Q1 | fidelity and reach rise with `s` up to ~4–8, then fall (over-calling) | monotone through 16, or peak at s ≤ 1 |
| Q2 | `expr_mse_unbiased` rises monotonically with `s` | no trend |
| Q3 | `pds_cosine` peaks around s ≈ 1–2 | peak at s ≤ 0.25 or ≥ 8 |
| Q4 | at comparable DE-call volume, weighted beats unweighted on `jaccard` | unweighted ≥ weighted at matched reach |
| Q5 | the shipped point is dominated by some `s ∈ [1, 8]` weighted point on pds+fidelity together | shipped is on the frontier |

If Q5 holds, the fix is to re-fit the amplitude in the count domain (a
one-parameter refit against this harness), and k206's interface survives with
a different α. If Q4 fails, `de_prob` gets demoted to a ranking prior only —
it stays useful for the `de_genes` column and stops scaling `expr`.
