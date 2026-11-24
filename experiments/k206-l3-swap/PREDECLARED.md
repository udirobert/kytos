# k206 — L3 interface swap: pre-declared predictions

Written **2026-11-24**, BEFORE the run. Engine-v2 design §7 changes what the
generator consumes: `(lfc_cal, de_prob)` per gene instead of a dense delta,
with non-DE genes zeroed. This run measures that swap on held-out targets
where we have measured ground truth, using cell-eval 0.8.2's own metric
implementations (the harness BMB's `vcc_score` is built from).

Source stores (all masked, no same-context evidence for the held-out genes):
`k205-deset/bmb-<ctx>-20261123` (L2 calibrated effects) against
`k201-evidence/<ctx L0 store>` measured `lfc`. Held-out lists:
`data/exclusions/bmb/state_test_<ctx>.txt` (the public STATE test splits,
which match BMB's per-dataset test-half row counts).

Harness: 300-target held-out subsample (seed 0) through cell-eval 0.8.2
`minimal` profile; numpy DE-overlap on the **full** held-out set; one
`dense_full` cell-eval arm on the full set as a drift check against the
2026-11-23 dev table (k562 .154 / rpe1 .098 / jurkat .200 / hepg2 .175
median `pearson_delta`).

`alpha` = per-context scalar `sum(p·t)/sum(p·p)` fit on **visible**
(non-held-out) targets only, so each arm is scored at its best honest
amplitude and `mae` stops being dominated by the store-unit mismatch.

## Predictions

| # | Claim | Falsified if |
|---|---|---|
| H1 | Hard gating raises `de_overlap50`: gate-at-0.64 / top30 / top40 all beat dense by **+2 to +8 points** (dense ≈ 0.11–0.16 today) | every gated arm is ≤ dense + 1 pt |
| H2 | Hard gating **costs** cell-eval `pearson_delta` at thr ≥ 0.70 (>95% of genes zeroed flattens the vector) | `pearson_delta` at gate80 ≥ dense |
| H3 | `discrimination_score_l1` is flat-to-up under gating (+0.00 to +0.03) — it ranks, so removing low-probability noise should not hurt | disc falls > 0.02 below dense on every gated arm |
| H4 | Visible-fit `alpha` > 1 on k562 and jurkat (the consensus under-shoots the measured scale), and `mae` drops ≥ 30% vs the no-alpha dense arm | alpha ≤ 1, or mae moves < 10% |
| H5 | The **soft** gate (`lfc_cal × de_prob`) is the best compromise: within 1 pt of the best hard gate on `de_overlap50`, and no worse than dense on `pearson_delta` | soft is dominated on both axes by some hard gate |
| H6 | `gatecal` (threshold chosen on visible targets to hit median 30 DE genes) lands `n_nonzero_median` in 22–44 on the held-out set for all four contexts | any context misses the band |

H6 is the design's §8 interim sanity target (predicted DE-count median near
the measured 22–44 regime). If it holds, the DE-count calibration transfers
across targets in the same context — which is exactly what the caller of this
layer needs.

## Decision rule

- If H1 and H3 hold and H2 costs < 0.02 `pearson_delta`, ship the gated
  interface (best arm by `de_overlap50` subject to `pearson_delta` not
  collapsing) and record the chosen threshold per context.
- If H1 fails, the DE-set problem is not addressable by zeroing the delta at
  any threshold on this evidence — the L3 swap is a **null** at the interface
  level and the DE-set work stays in L2 (features, labels, regime) rather
  than in the generator.
- Either way no official score is spent: this is a dev harness.

## Revision note (recorded after the fact, before publishing results)

A first pass (10 arms: dense / α / soft / gate@0.55,0.64,0.70,0.80 /
regime-calibrated gate / top-30 / top-40, single `lfc_cal` source) exposed two
harness defects, so the scored run is the second pass and this document was
not edited: (a) cell-eval's `discrimination_score_l1` is amplitude dependent in
delta space, so arms at different α are not comparable on it; (b) DE overlap
against truth's own top-50 by |lfc| is not a DE measure at all when a context
has hundreds of true DE genes. The shipped harness therefore scores **two
sources** (`lfc_cal` and `lfc_hat`) × six arms, uses **q<0.05 measured DE sets**
for precision/recall, and adds the held-out `de_prob` AUROC. H6's predicate
(the 22–44 band) turned out to be the wrong reference for these datasets; the
measured per-context regime is reported instead. Predictions above are
unchanged.
