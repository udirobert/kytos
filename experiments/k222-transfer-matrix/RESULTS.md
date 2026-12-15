# k222 — normalized cross-context transfer matrix

Date 2026-12-15. Predictions and the pre-compute normalized-matrix amendment are in
`PREDECLARED.md`; the donor-store audit is in `STORES-AUDIT.md`. Machine-readable
analysis is in `remote-results/matrix-analysis.json`.

## Outcome

**The pooled donor is not uniformly better than single-cell-line donors.** The
predeclared aggregate readout is split: pooled `u-2p0` wins clearly in jurkat and
hepg2, but a single donor ties or exceeds it in k562 and rpe1.

- **P1 — falsified.** Pooled beat the best panel single donor by at least 0.04 in
  only **2 of 4 rows** (jurkat +0.0744, hepg2 +0.0938), not the required 3. In
  k562, jurkat was effectively tied with pooled (**0.2475 vs 0.2470**); in rpe1,
  hepg2 exceeded pooled (**0.3488 vs 0.3337**). The filed “within 0.01” phrase is
  ambiguous for donors that exceed pooled; either way, the primary quantitative
  claim did not hold.
- **P2 — held.** k562 was the top panel single donor in **2 of 3** required rows:
  jurkat and hepg2. hepg2 was top in rpe1.
- **P3 — falsified.** The unrelated controls did not sit at least 0.05 below
  pooled in every row. hct116 was only **0.0201** below pooled in hepg2, **0.0446**
  below in rpe1, and **0.0485** below in k562; hek293t was **0.0470** below in
  k562. Jurkat was the only row where both negative controls cleared the 0.05
  separation.

The scientific picture is narrower and more useful than “transfer is generic”:
panel-line donors often have the strongest direction channels, while unrelated
controls can remain close on the aggregate because their magnitude/error channels
are less catastrophic. The large open problem is cross-context magnitude and
expression calibration, not whether any directional transfer exists.

## What actually ran

Amendment A1 was implemented as filed: dense interface, amplitude **`s = 2.0`**
in every target context, one coverage-selected `lfc_kind` per donor, and
target-wise donor scaling to the target-context pooled-L1 raw `lfc_hat` L2 norm
over shared finite genes. Diagonal donor-equals-target cells were skipped.

Donor construction selected:

| donor | selected kind | stores | union coverage | note |
|---|---|---:|---:|---|
| k562 | `log1p-sc` | 7 selected, 4 contributed union rows | 520/520 | inverse-variance pooled |
| rpe1 | `norm-mean-diff` | 1 | 520/520 | `replogle22rpe1-raw` |
| jurkat | `log1p-norm-mean` | 1 | 507/520 | `nadig24-jurkat`; `datlinger17-jurkat` excluded |
| hepg2 | `log1p-norm-mean` | 1 | 497/520 | `nadig24-hepg2` |
| hek293t | `log1p-sc` | 1 | 495/520 | xatlas-style single-cell store |
| hct116 | `log1p-sc` | 1 | 496/520 | xatlas-style single-cell store |

All 20 filed off-diagonal scoring cells completed with `status=ok` and
`returncode=0`; scored target coverage was **139–150 of 150**, with no cell below
the 50-target under-coverage threshold and no donor-scaling failures. Median
scaling overlap ranged from roughly 8k shared finite genes for panel donors to
16k–17k for the xatlas negative controls.

Provenance and cost caveat: the first matrix invocation was an accidental
40-target pilot (`matrix-run-n40-pilot.log`, app `ap-MUVfhVZCP7LUR9rbqWYcj4`)
caused by the runner's historical default. It is preserved for provenance but is
**not evidence** and is not analyzed here. The runner now hard-fixes the filed
matrix at 150 targets per row. The filed run is app
`ap-LsnYWyBouqTFtiA4nZCXCF`; donor construction is app
`ap-o3oFgetLRLOSCp5V5PPJCa`. App-attributed Modal cost was **$1.252652 in credits**
across donor construction ($0.019621), the excluded pilot ($0.320530), and the filed matrix
($0.912501).

## Anchored matrix

`policy` is the filed schema-v2 local policy mean. `signed` is the diagnostic
unclamped signed-span mean. The remaining columns are signed spans by channel;
negative values are below the context floor. Rows are ranked by policy mean.

| target | donor | n | policy | signed | pds | fid | reach | jac | nmae | mse |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| k562 | jurkat | 142 | 0.2475 | 0.0804 | 0.720 | 0.766 | 0.341 | -0.487 | 0.144 | -1.002 |
| k562 | hepg2 | 141 | 0.2323 | 0.0692 | 0.731 | 0.732 | 0.303 | -0.508 | 0.135 | -0.979 |
| k562 | hek293t | 139 | 0.2000 | 0.0549 | 0.704 | 0.654 | 0.194 | -0.457 | 0.106 | -0.871 |
| k562 | hct116 | 140 | 0.1985 | 0.0342 | 0.639 | 0.686 | 0.219 | -0.458 | 0.105 | -0.986 |
| k562 | rpe1 | 150 | -0.1500 | -2.0300 | 0.019 | 0.659 | 0.172 | -0.558 | -1.193 | -11.280 |
| rpe1 | hepg2 | 141 | 0.3488 | 0.3488 | 0.704 | 0.518 | 0.278 | 0.214 | 0.193 | 0.187 |
| rpe1 | k562 | 150 | 0.3150 | 0.3150 | 0.710 | 0.475 | 0.205 | 0.219 | 0.169 | 0.111 |
| rpe1 | jurkat | 148 | 0.3072 | 0.3072 | 0.731 | 0.514 | 0.174 | 0.204 | 0.158 | 0.062 |
| rpe1 | hct116 | 143 | 0.2891 | 0.2891 | 0.700 | 0.436 | 0.123 | 0.229 | 0.163 | 0.082 |
| rpe1 | hek293t | 143 | 0.2193 | 0.2193 | 0.607 | 0.378 | 0.051 | 0.165 | 0.092 | 0.023 |
| jurkat | k562 | 150 | 0.2607 | -0.0229 | 0.760 | 0.694 | 0.332 | -0.055 | -0.167 | -1.702 |
| jurkat | hct116 | 145 | 0.2597 | 0.2597 | 0.609 | 0.613 | 0.168 | -0.031 | 0.151 | 0.047 |
| jurkat | hek293t | 145 | 0.2244 | 0.2244 | 0.621 | 0.517 | 0.151 | -0.087 | 0.125 | 0.018 |
| jurkat | hepg2 | 142 | 0.2029 | -0.1549 | 0.726 | 0.643 | 0.193 | -0.199 | -0.146 | -2.147 |
| jurkat | rpe1 | 150 | 0.0712 | -0.4231 | 0.109 | 0.648 | 0.224 | -0.209 | -0.345 | -2.966 |
| hepg2 | hct116 | 145 | 0.2851 | 0.2851 | 0.730 | 0.663 | 0.147 | -0.019 | 0.178 | 0.011 |
| hepg2 | hek293t | 144 | 0.2296 | 0.2156 | 0.595 | 0.646 | 0.112 | -0.070 | 0.094 | -0.084 |
| hepg2 | k562 | 150 | 0.2113 | -0.0448 | 0.866 | 0.745 | 0.224 | 0.043 | -0.610 | -1.537 |
| hepg2 | jurkat | 145 | 0.1895 | -0.0859 | 0.784 | 0.754 | 0.209 | -0.020 | -0.590 | -1.653 |
| hepg2 | rpe1 | 150 | 0.0849 | -0.4443 | 0.168 | 0.724 | 0.133 | -0.016 | -0.499 | -3.175 |

Pooled dense `u-2p0` references: k562 **0.2470**, rpe1 **0.3337**, jurkat
**0.3352**, hepg2 **0.3052**.

## Interpretation

1. **Directional transfer is real.** k562 into hepg2 reaches spans of 0.866
   `pds`, 0.745 `fid`, and 0.224 `reach`; k562 into jurkat reaches 0.760/0.694/
   0.332. jurkat and hepg2 donors are similarly strong into k562. This is much
   better evidence of cross-context pattern transfer than the pre-matrix pooled
   measurements could provide.
2. **The aggregate winner is not always the best directional donor.** In jurkat
   and hepg2, hct116 stays close in policy mean because its `nmae` and expression
   spans remain near zero or positive, while the panel donors' magnitude/error
   channels go deeply negative. On a direction-only diagnostic (mean of
   `pds`/`fid`/`reach`, not the filed score), the panel donors are ahead: k562 is
   first in jurkat and hepg2, jurkat/hepg2 are first in k562, and hepg2 is first
   in rpe1.
3. **rpe1 is a poor out-of-context donor under this interface.** It is bottom in
   every row where it donates, with especially severe expression-error spans into
   k562 (-11.280), jurkat (-2.966), and hepg2 (-3.175). That is a donor-quality /
   unit-calibration result, not evidence about rpe1 as a target context.
4. **k562 is the best general panel donor so far, but not a sufficient recipe.**
   P2 held exactly at its threshold. k562's direction channels transfer well, but
   its negative `nmae`/expression spans in jurkat and hepg2 leave a large part of
   the score unused.
5. **The main engine gap has shifted.** The matrix does not say “single donors are
   enough”; it says directional evidence can transfer while count-space magnitude
   calibration fails. That strengthens the case for context-aware amplitude /
   magnitude calibration and sign-head work rather than simply adding more pooled
   evidence.

## Caveats

- The filed normalization is a pattern-transfer instrument, not a claim that raw
  donor units are comparable. Weak donor vectors can be amplified when matched to
  the pooled-reference norm; scaling factors ranged widely, with maxima above 30
  for some k562-donor targets in jurkat/hepg2 rows. The policy was fixed before
  compute and the receipts record all factor summaries.
- Donor coverage is high but not identical across cells. The pooled reference is
  the already measured aggregate `u-2p0` arm, not a rescoring on each donor's
  exact target intersection. Small margins — especially k562's 0.0005 tie and
  rpe1's 0.0151 hepg2 advantage — should not be over-read as statistically precise
  differences. The binary predeclared outcomes use the filed aggregate rule.
- The expression channel's scaled policy is clamped at zero, so deeply negative
  expression spans do not further reduce `policy_mean`. The signed means and
  per-channel spans above are therefore essential context.
- The diagonal is absent by design; this matrix measures cross-context transfer,
  not in-context single-donor performance.
