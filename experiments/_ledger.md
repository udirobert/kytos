# Pre-registration ledger

Rule 2 of `docs/vcc-2027-program.md`: every run carries numeric, falsifiable
predictions filed **before** the compute starts, and the hit rate is published
rather than optimised. `tools/check_preregistered.py --all` audits the mechanics;
this file records the honest history, including the misses at the start of the
week that created the rule.

**Run coverage.** During the 2026-11-24 → 2026-11-26 reset, 7 of 10 runs filed a
prediction before launching (70%): two filed nothing (`k207c`, `k207e`), one
filed after the run had started (`k207d`). Every run from `k208` onward,
including sealed-mechanism k217/k225, is compliant and enforced by the checker in
`tests/test_preregistered.py`.

**Prediction hit rate.** 56 predictions across those runs: **32 held, 22
falsified, 2 half, 0 pending**. That is a 57% hit rate counting every filed
prediction, which is what a program of real hypotheses looks like — the failure
mode this ledger guards against is not a low hit rate, it is an unstated one, or
predictions quietly rewritten after the result. *(Totals recomputed 2026-12-15 after k225.)*

| run | filed | predictions | held | falsified | note |
|---|---|---|---|---|---|
| k207-cell-score (k207) | before | 5 | 2 | 3 | P2 (pds 0.45–0.65) falsified upward; P3/P4 falsified |
| (same file, k207b) | before | 5 | 3 | 2 | amplitude sweep; Q3 ("dense interface wins") was the wrong reading |
| k207c (random sample) | **none** | 0 | — | — | gate existed only as a status-board question |
| k207d (rpe1) | **late** | 5 | 2 | 3 | filed after launch, before results; α→amplitude inference falsified |
| k207e (rpe1 low grid) | **none** | 0 | — | — | bracket extension, no predictions filed |
| k208-norman-lpo | before | 4 | 3 | 1 | P2 (interaction gain ≥0.10) falsified: +0.005 |
| k211-de-concentration | before | 5 | 3 | 2 | sparsification and γ monotonicity both falsified |
| k212-de-sign-gate | before | 4 | 2 | 1 + 1 half | P5 demoted to a note by the checker, not given an invented falsifier |
| k213-cell-anchors | measurement | — | — | — | `measurement_only`: asserts nothing, measures the floor |
| k214-scaled-span | before | 4 | 2 | 2 | P2 (pds ceiling ≥0.95) and P4 (floor channels stay put) falsified |
| k215-rpe1-sign-gate | before | 5 | 5 | 0 | second-context replication of the gate; `K` reading later corrected by k216 |
| k216-rpe1-anchors | measurement | — | — | — | `measurement_only`: measures rpe1's floor and ceiling; asserts nothing |
| k218-jurkat-context | before | 3 | 1 | 2 | P1 (interior pds peak) and P3 (fid < 0.15 ungated) falsified: jurkat's own signal is already sign-accurate |
| k219-jurkat-sign-gate | before | 3 | 1 | 1 (+1 half) | P1 falsified by 0.005; P2 half-testable (no k300-alone arm); schema-v1 anchored loss 0.031, strengthened by k224 |
| k220-hepg2-context | before | 3 | 2 | 1 | P3 falsified: ungated fid 0.4712, so hepg2 is sign-accurate like jurkat |
| k221-hepg2-anchors | measurement | — | — | — | `measurement_only`: floor and ceiling for the fourth context |
| k222-transfer-matrix | before | 3 | 1 | 2 | P1/P3 falsified, P2 held exactly at threshold; pooled superiority is context-dependent and negative controls are too close |
| k223-execution-rehearsal | measurement | — | — | — | `measurement_only`: rehearses the artifact contract and determinism (11/11 checks, ×3 identical) |
| k224-anchor-contract-migration | measurement | — | — | — | `measurement_only`: migrates existing receipts to schema v2; no new compute or mechanism claim |
| k217-sign-head Gate A | before, sealed | 3 | 3 | 0 | P1/P2/P3 all held in 4/4 folds; Gate A passed, but downstream Gate B is separately gated |
| k225-sign-head-gate-b | before, sealed | 4 | 2 | 2 | P1/P2 falsified in 0/4 contexts and Gate B failed; P3/P4 diagnostics held but cannot rescue the primary fixed wiring |

## What the record says about us

- **The falsifications are the useful ones.** Every mechanism we discarded this
  week — hard DE zeroing, the EB shrinker, sparsification, γ sharpening, the
  α→amplitude inference, the Norman interaction, the jaccard axis, and now the
  first fixed sign-head wiring — was killed by a prediction that failed, not by
  an opinion.
- **The two runs with no predictions produced the least usable evidence.**
  `k207c` and `k207e` still yielded results, but nothing in them can be scored
  against an expectation, which is exactly the gap the rule closes.
- **A recipe's value is a function of the context and the scoring contract, not
  of the recipe alone.** k214's `a90k300` ship verdict is withdrawn: it depended
  on the wrong expression member and an invalid zero clip. k219's qualitative
  jurkat defeat survives and is stronger under schema v2. The corrected position
  is narrower — the gate is positive in rpe1 over its same-amplitude base,
  negative in k562/jurkat, and not the best rpe1 arm.
- **One prediction was mislabelled rather than wrong.** `k212`'s "P5" carried no
  falsifier; the checker caught it after the run and it was demoted to a note
  instead of being retrofitted with a criterion. That is the intended behaviour:
  record the error, do not launder it.
