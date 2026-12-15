# Metric contract — pinned cell-eval2 `vcc2026`

Status: **ACTIVE contract** · Written **2026-12-15** · Owner: udingethe

This is the metric contract the engine optimizes. It exists because two useful
truths are easy to mix up: the metric value emitted by `cell-eval2 run`, and the
scaled member score produced when that value is compared with a measured
baseline/replicate bundle. Optimizing or aggregating the wrong one is a recipe
change, not a presentation detail.

## Pin

| item | pinned value |
|---|---|
| scorer | `cell-eval2` |
| repository | `https://github.com/ArcInstitute/cell-eval2` |
| revision | `5e64833518a6603a0301cbe28185d49c30f4a986` |
| package version at the pin | `0.16.0` |
| CPU DE backend used in Kytos runs | `pdex==0.3.0` |
| preset | `vcc2026` |
| canonical local constants | `src/kytos/metric_contract.py` |
| executable smoke harness | `tools/check_cell_eval2_contract.py` |

The upstream definitions are read at the pin, not at moving `main`:

- [`docs/vcc2026_metrics/vcc2026-metrics-brief.md`](https://github.com/ArcInstitute/cell-eval2/blob/5e64833518a6603a0301cbe28185d49c30f4a986/docs/vcc2026_metrics/vcc2026-metrics-brief.md)
- [`docs/metrics.md`](https://github.com/ArcInstitute/cell-eval2/blob/5e64833518a6603a0301cbe28185d49c30f4a986/docs/metrics.md)
- [`src/cell_eval2/configs/vcc2026.yaml`](https://github.com/ArcInstitute/cell-eval2/blob/5e64833518a6603a0301cbe28185d49c30f4a986/src/cell_eval2/configs/vcc2026.yaml)
- [`src/cell_eval2/catalog.py`](https://github.com/ArcInstitute/cell-eval2/blob/5e64833518a6603a0301cbe28185d49c30f4a986/src/cell_eval2/catalog.py)

Changing the scorer revision, preset, DE backend, or any definition below is a
contract change. The change must update this file, `src/kytos/metric_contract.py`,
the contract tests, and the affected anchors in the same commit series.

## Input and preset invariants

A submission artifact is raw integer counts: non-negative, integral, finite, and
no cell total above `10^6`. The library-side reference comparison uses the
measured control group on both sides. Under the preset:

| parameter | value |
|---|---:|
| control label | `non-targeting` |
| `control_source` | `real` |
| per-cell DE normalization `target_sum` | `1,000,000` |
| expression comparator `bulk_target_sum` | `50,000` |
| low-expression gate | mean control expression > 5 CPM |
| DE test | two-sided Wilcoxon rank-sum |
| fold change | arithmetic-mean log2 fold change, `epsilon = 1e-9` |
| multiple testing | Benjamini-Hochberg within each perturbation |
| significance threshold | `p_adj < 0.05` |
| `REACH_PURITY_FLOOR` | `0.9` |
| `de_wilcoxon_lfc_nmae` minimum gate | 10 genes |
| PDS rank denominator | `n - 1` |
| PDS tie policy | midrank |
| PDS target-gene exclusion | all panel target genes |

Target-gene exclusion is split: `pds_cosine` removes every panel target gene
from the common feature space; the DE metrics remove the current perturbation's
own target gene.

Portal constraints can be stricter than library constraints. In particular, the
2026 portal path required exactly 400 cells per perturbation and no submitted
control cells even though the library can score other shapes. A run receipt must
state which contract it exercised.

## The six scored members

### 1. `pds_cosine` — perturbation discrimination

Counts are summed over each perturbation's cells, normalized to
`bulk_target_sum`, log1p-transformed, and expressed as an effect against the
measured control profile. For perturbation `p`, the predicted effect
`hat_delta_p` is compared by cosine distance with every measured effect
`delta_q`, after all panel target genes are removed:

```math
d_{p,q} = 1 - cos(hat_delta_p, delta_q)
```

The rank of the correct match uses the number of strictly closer competitors
plus the midrank of ties. With `n` non-control perturbations:

```math
PDS_p = 1 - rank_p / (n - 1)
```

The panel value is the mean over perturbations. Range `[0, 1]`, higher better.
A zero or shared-profile prediction scores 0.5 under midrank ties. Direct
self-knockdown is not PDS signal because all panel target genes are excluded.

### 2. `expr_mse_unbiased_capped_norm` — expression error

This is a panel-level ratio, not a per-perturbation mean. Counts are first
turned into the same bulk log-normalized profiles used for PDS. A delete-one
jackknife estimates sampling noise in the prediction, reference, and control.
The capped numerator is approximately:

```math
N_p = (||hat_b_p - b_p||^2 - rho * min(hat_C_p, C_p) - C_p) / G_p
```

and the reference-only denominator is:

```math
D_p = (||b_p - b_ctrl||^2 - C_p - C_ctrl) / G_p
```

The scored value is:

```math
sum_p N_p / sum_p D_p
```

Lower is better; perfect agreement is 0 and control-like no-skill is
approximately 1. The value emitted by `run` can exceed 1. The cap on the
prediction-side noise credit is load-bearing; do not replace this member with
the uncapped diagnostic.

`expr_mse_unbiased`, `expr_mse_unbiased_capped`, `expr_distance_unbiased`, and
`expr_real_mass_ratio` are diagnostics/components. They are emitted so the
derived metric can be audited, but they are **not scored members**. In
particular, `expr_mse_unbiased` must not be relabeled as the official expression
score.

### 3. `de_wilcoxon_direction_fidelity_yield_raw` — directional yield

For perturbation `p`, let:

- `n_real` be the number of reference-significant genes;
- `n_pred` be the number of submission-significant, reference-adjudicable genes;
- `k` be the number of those submission calls whose sign agrees with the
  reference.

Both counts exclude the perturbation's own target gene. Then:

```math
F_p = k / max(n_pred, n_real)
```

Equivalently, this is directional precision multiplied by coverage capped at 1.
The context value is the mean over perturbations where it is defined. Range
`[0, 1]`, higher better. A gene the submission calls but leaves without a
direction remains in `n_pred` and counts as a miss. If both sides call nothing,
the perturbation is undefined and dropped from the mean.

### 4. `de_wilcoxon_direction_reach_raw` — directional ranking depth

The pool is the reference-significant genes for perturbation `p`, excluding the
target gene. Those genes are ordered by the submission's own confidence:
significant calls first, then ascending predicted adjusted p-value, ascending
p-value, descending `|lfc|`, and gene name. Counting only adjudicable genes, let
`P(k)` be the fraction of the first `k` whose signs agree. Then:

```math
k* = max{k : P(k) >= 0.9}
R_p = k* / n_real
```

“Deepest” is literal: purity is not monotone, so a prefix that dips below 0.9
and later recovers can count at the deeper crossing. If no prefix clears the
floor, `k* = 0`. The context value is the mean over perturbations with a
non-empty reference pool. Range `[0, 1]`, higher better.

### 5. `de_wilcoxon_sig_jaccard` — significant-set agreement

With `R_p` the reference significant set and `hat_R_p` the prediction's, both
after the common expression filter, per-perturbation FDR correction, and target
gene exclusion:

```math
J_p = |R_p intersection hat_R_p| / |R_p union hat_R_p|
```

The context value is the mean over perturbations. Range `[0, 1]`, higher
better. An empty union is defined as 1: agreement that nothing responded is
still agreement. Read this metric beside predicted significant counts so the
empty-set convention cannot hide an abstaining model.

### 6. `de_wilcoxon_lfc_nmae` — fold-change magnitude error

The gate `S_p` is the reference's significant set for perturbation `p`,
restricted to finite reference log2 fold changes and excluding the target gene:

```math
NMAE_p = sum_g |hat_lfc_pg - lfc_pg| / sum_g |lfc_pg|
```

A gated gene missing from the prediction, or carrying a null/non-finite
predicted fold change, is read as predicted zero. A perturbation is scored only
when the gate has at least 10 genes; the gate is reference-side only, so the
omission set is identical for every submission. Lower is better, no upper
bound. Perfection is 0 and a zero-everywhere prediction is 1.

## Scaling is a second contract

For a measured baseline value `b`, measured replicate value `r`, and submission
value `u`, the anchored member score is:

```math
s = (u - b) / (r - b)
```

after the measured replicate value replaces the policy's catalog anchor. For
higher-is-better metrics this is immediate; for lower-is-better metrics the
official ``1 - (u-r)/(b-r)`` form algebraically reduces to the same span. Zero
means baseline-like; one means replicate-like. The context score is the
equal-weight mean of exactly the six member scores; a missing scored member is
an error, never a smaller denominator. Fixture-level tests pin this arithmetic
against the `score_one` semantics without requiring the large scorer bundle.

The scoring policies are not interchangeable:

| member | scaled-score policy |
|---|---|
| `expr_mse_unbiased_capped_norm` | lower is better; clamped to `[0, 1]` |
| `de_wilcoxon_lfc_nmae` | lower is better; linear, floored at `-6` |
| `pds_cosine` | higher is better; **unfloored below zero** |
| `de_wilcoxon_direction_fidelity_yield_raw` | higher is better; **unfloored below zero** |
| `de_wilcoxon_direction_reach_raw` | higher is better; **unfloored below zero** |
| `de_wilcoxon_sig_jaccard` | higher is better; **unfloored below zero** |

The four unfloored bounded metrics can contribute negative member scores. They
are structurally `[0, 1]` as raw metrics, so their worst-value sentinel is the
score that `u = 0` earns, not a hard zero clip. `compat.score_agg_metrics` has a
legacy hard-coded `max(0, score)` behavior for the frozen v1 path; it is **not**
the contract for the `vcc2026` `score_metrics`/real-bundle path.

Therefore:

1. an internal arm table must preserve signed spans;
2. a clipped-at-zero mean may be shown as a visualization aid only;
3. a clipped mean must never be called an official, reconstructed, or expected
   `vcc2026` score;
4. any recipe decision depending on “below-floor channels cost nothing” is
   invalid for the four unfloored members. Only the expression-error member has
   the documented `[0, 1]` scaled-score clamp; `de_wilcoxon_lfc_nmae` bottoms at
   `-6`, and the other four members have no zero floor.

## Internal Kytos anchors versus official bundles

Kytos's cell-level anchors use:

- floor: the `context_mean` arm measured on the same target sample;
- ceiling: a split-half replicate measured on the same target sample.

They are deliberately not the hidden official competition bundle. They are a
local instrument for comparing recipes on public data. Signed spans are
primary. When a schema-v2 anchor reports `policy_mean`, that number applies the
same member policies to the local spans: expression clamped to `[0, 1]`,
`lfc_nmae` floored at `-6`, and the four bounded members left unfloored. It is
still a local instrument number, not a claim about the hidden official bundle.

Migration state as of 2026-12-15: all four context anchors are schema v2. Their
expression channel is the scored `expr_mse_unbiased_capped_norm`; their spans
were recomputed at full precision directly from scorer receipts; and each arm
carries both `signed_span_mean` and `policy_mean`. The jurkat/hepg2 scorer
`result.json` files were recovered from the `kytos-vcc` Modal volume and are now
tracked beside their runs, so no context depends on the old lossy aggregate
tables. The earlier schema-v1 artifacts used the diagnostic `expr_mse_unbiased`
channel and, in some downstream text, an invalid zero-clipped aggregate; those
values remain in git history as provenance only.

Do not infer the capped expression metric from the uncapped diagnostic. New
anchors must store the scored member directly and must preserve signed spans.

## Enforcement

The lightweight tests enforce the parts that do not require the large scorer
environment:

- the pinned revision/version/member list is consistent across the contract,
  library constants, smoke harness, Modal runner, and anchors;
- all four current context anchors exist and cover the six internal channels;
- anchor keys are canonical or explicitly mapped;
- every schema-v2 arm names an existing source scorer receipt;
- `tools/check_anchor_lineage.py` recomputes every endpoint and arm span from
  those receipts;
- signed spans are used for downstream comparisons where they are recoverable;
- `policy_mean` requires exactly the six scored members and refuses diagnostics;
- fixture-level replicate-scale arithmetic matches the pinned `score_one` core;
- the k562 golden arm receipts still agree with the stored k562 spans;
- a change to the expression-metric naming is loud rather than silently treated
  as scored.

The executable end-to-end contract smoke remains
`tools/check_cell_eval2_contract.py`. It requires a pinned `cell-eval2`
installation and is intentionally environment-gated; passing it proves that the
pinned scorer executes on that machine, not that local and production DE backends
are numerically interchangeable.
