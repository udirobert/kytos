# Pre-registration ledger

Rule 2 of `docs/vcc-2027-program.md`: every run carries numeric, falsifiable
predictions filed **before** the compute starts, and the hit rate is published
rather than optimised. `tools/check_preregistered.py --all` audits the mechanics;
this file records the honest history, including the misses at the start of the
week that created the rule.

**Run coverage.** 7 of the 10 runs between 2026-11-24 and 2026-11-26 filed a
prediction before launching (70%): two filed nothing (`k207c`, `k207e`), one
filed after the run had started (`k207d`). Every run from `k208` onward is
compliant and enforced by the checker in `tests/test_preregistered.py`.

**Prediction hit rate.** 32 predictions across those runs: **15 held, 15
falsified, 1 half, 1 pending**. That is a 50% hit rate, which is what a program
of real hypotheses looks like — the failure mode this ledger guards against is
not a low hit rate, it is an unstated one, or predictions quietly rewritten
after the result.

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
| k215-rpe1-sign-gate | before | 5 | pending | pending | second-context replication of the gate |

## What the record says about us

- **The falsifications are the useful ones.** Every mechanism we discarded this
  week — hard DE zeroing, the EB shrinker, sparsification, γ sharpening, the
  α→amplitude inference, the Norman interaction, the jaccard axis — was killed
  by a prediction that failed, not by an opinion.
- **The two runs with no predictions produced the least usable evidence.**
  `k207c` and `k207e` still yielded results, but nothing in them can be scored
  against an expectation, which is exactly the gap the rule closes.
- **One prediction was mislabelled rather than wrong.** `k212`'s "P5" carried no
  falsifier; the checker caught it after the run and it was demoted to a note
  instead of being retrofitted with a criterion. That is the intended behaviour:
  record the error, do not launder it.
