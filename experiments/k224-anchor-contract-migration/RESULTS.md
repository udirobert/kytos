# k224 — metric-contract audit and anchor migration

Date: **2026-12-15** · Status: **measurement-only migration; no new scorer compute**

## What happened

While writing the P0 metric contract, the pinned scorer source showed that two
assumptions embedded in the 2026-11-26 anchor tables were wrong:

1. `expr_mse_unbiased` is a **diagnostic/component**. The scored expression
   member is `expr_mse_unbiased_capped_norm`.
2. The `vcc2026` real-bundle scoring path does **not** clip every scaled member
   at zero. `pds_cosine`, `direction_fidelity_yield_raw`, `direction_reach_raw`,
   and `sig_jaccard` are deliberately unfloored below zero;
   `de_wilcoxon_lfc_nmae` is linear down to −6; only the scored expression member
   is clamped to `[0, 1]`.

The first anchor tables therefore mixed the wrong expression channel with an
invalid zero-clipped aggregate. The jurkat/hepg2 aggregate artifacts had also
lost some negative spans entirely by storing zero in their place.

## What was migrated

No new Modal jobs were run. The original small scorer `result.json` files for
jurkat/hepg2 were recovered from the `kytos-vcc` Modal volume and are now tracked
beside their runs:

- `experiments/k218-jurkat-context/remote-results/`
- `experiments/k219-jurkat-sign-gate/remote-results/`
- `experiments/k220-hepg2-context/remote-results/`
- `experiments/k221-hepg2-anchors/remote-results/`

All four files under `experiments/anchors/` are now schema v2:

- scored expression channel: `expr_mse_unbiased_capped_norm`;
- full-precision signed spans recomputed from the tracked scorer receipts;
- per-arm `signed_span_mean` and `policy_mean`;
- source receipt recorded per arm.

One additional receipt defect was repaired in place: the k562 random-sweep
`result-*.json` convenience `metrics` field exposed the `count` row rather than
the `mean` row. The underlying `agg` rows were correct and are unchanged; the
fixed files say so in `metrics_note`.

## Corrected operating picture

These are **local anchored policy means**, not official hidden-bundle scores.
They apply the pinned member policies to the local context-mean/replicate span.

| context | best amplitude arm in the migrated table | policy mean | previous headline |
|---|---:|---:|---:|
| k562 | `w-2p0` | **0.304291** | `s=4`, gated mean 0.2909 |
| rpe1 | `u-2p0` | **0.333651** | `s=1`, gated mean 0.2675 |
| jurkat | `u-2p0` | **0.335155** | `s=4`, mean 0.3382 |
| hepg2 | `u-2p0` | **0.305198** | `s=4`, mean 0.3282 |

The uniform `s=4`/`s=1` operating-point story is therefore **superseded**. The
amplitude axis must be re-read under the corrected contract; `s=2` is now the
best migrated amplitude reading in every context, though the rpe1 grid is not a
dense bracket around that peak and the interface (`u` versus `w`) is not uniform.

Corrected sign-gate comparisons at the amplitude those arms actually used:

| context | base policy mean | `a90k300` policy mean | verdict |
|---|---:|---:|---|
| k562 (`s=4`) | 0.276945 | **−0.048460** | gate loses |
| rpe1 (`s=1`) | 0.237540 | **0.281953** | gate improves over base, but is below `u-2p0` |
| jurkat (`s=4`) | 0.309057 | **−0.017320** | gate loses |

So the sign gate still has one positive context-specific measurement (rpe1), but
it is not the shipped uniform recipe and is not currently the best rpe1 arm in
the migrated amplitude table.

## Enforcement added

- `docs/metric-contract.md` pins the scorer revision, preset, metric definitions,
  scaling policies, and migration rules.
- `src/kytos/metric_contract.py` carries the dependency-free constants and span
  policy arithmetic.
- `tests/test_metric_contract.py` fails on pin/metric drift.
- `tests/test_anchor_contract.py` enforces anchor coverage, schema-v2 metadata,
  signed-span arithmetic, policy means, source-receipt presence, and exact
  receipt-to-span lineage.
- `tools/check_anchor_lineage.py` recomputes every floor, ceiling, and arm span
  directly from the named scorer receipts.
- `experiments/anchors/k562-golden-arm-vcc2026.json` freezes the k562 base arm's
  scorer output and digest as a regression fixture, not a recipe endorsement.
- `tools/check_golden_arm.py` compares any future rerun against that reference;
  `tests/test_golden_arm_contract.py` proves exact reproduction and detects
  metric/recipe drift.

## Consequences

- k214's `a90k300` ship verdict is withdrawn. It depended on the invalid
  zero-clipped aggregate and the wrong expression channel.
- k216's "`K=300` ships for both" verdict is withdrawn. `K=300` remains better
  than `K=150` within the gated rpe1 arms, but that is a narrower statement and
  not a ship decision.
- k218–k221 aggregate amplitude/gate numbers are superseded by the migrated
  anchors. Their raw receipts remain valid; the old aggregate interpretation was
  not.
- Cross-context amplitude and interface conclusions need a fresh pre-declared
  read before any constant is refit into shipped stores. This migration is the
  corrected measurement substrate, not a new recipe decision.
