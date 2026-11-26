# k208 — the Norman `r ≈ 0.93` is not leakage. It is mostly a shared response.

Run **2026-11-26**. Tool: `tools/modal_bmb_norman.py --stage lpo` (new
`lpo_eval`), on the existing harvest
`/kytos-vol/bmb-norman/combo-20261123/stats.npz` — no re-harvest, no new data.
Pre-declaration: [`PREDECLARED.md`](PREDECLARED.md) (filed **before** the run).
Receipt: [`lpo_eval.json`](lpo_eval.json) (5 seeds, per-seed rows included).

Store: 228 targets, **127 combos** over **70 partner genes**, both partners
measured as singles for all 127, 18,533-gene axis.

## Design

Leave-partner-out: draw ~25% of combos as test, reserve **both partners** of
every test combo, and build the training set from combos that touch **no**
reserved gene — so no training combo shares a partner with any test combo.
Scored against the current construction (`train_leaky` = all non-test combos)
on the same test combos, plus three null arms.

## Numbers (median over 5 seeds, min–max)

| arm | median `r` | range |
|---|---|---|
| **additive** `d_A + d_B` (partner-disjoint test set) | **0.9396** | 0.9192–0.9415 |
| additive, plain random holdout | 0.9329 | 0.9235–0.9422 |
| interaction, `train_lpo` | 0.9396 | 0.9192–0.9415 |
| interaction, `train_leaky` (the current split) | 0.9373 | 0.9303–0.9463 |
| **mean-delta null** — predict the training average for every combo | **0.8706** | 0.8227–0.8831 |
| single partner only (`d_A`) | 0.8513 | 0.8137–0.8782 |
| shuffled partner (`d_A + d_random`) | 0.8134 | 0.7767–0.8503 |

Budget: 31 test combos per seed; `train_lpo` 10–17 combos vs `train_leaky` 96 —
the disjoint construction keeps **12.5%** of the available training combos.

## Verdicts against the filed predictions

**P1 — additive is split-insensitive — HELD.** 0.9396 (LPO) vs 0.9329 (random),
Δ 0.0067, well inside the ±0.10 band. The additive baseline reads only measured
singles, as predicted.

**P2 — the interaction gain is ≥ 0.10 with partner evidence — FALSIFIED.** The
leaky interaction beats additive by **+0.0048** median (range −0.0025…+0.0159),
an order of magnitude inside the predicted floor. There is no interaction gain
to leak.

**P3 — with partners held out the interaction term *is* the additive term —
HELD, exactly.** `max |pred_lpo − pred_additive| = 0.0` across all 5 seeds and
155 test combos. Not approximately; bit-identically, because neither partner
appears in any training combo, so no residual exists to read.

**P4 — the honest split is expensive — HELD.** Training retains 10.4–17.7% of
the non-test combos. A partner-disjoint 25% test set costs ~85% of the training
pool, because 70 genes carry 127 combos (`PTPN12` alone appears in 12).

## What the 0.93 actually is

**A constant vector scores 0.87.** Predicting the *mean perturbation delta* for
every held-out combo — no target information at all — yields median `r` 0.871.
The additive model adds **+0.069** over that. The real partner is worth
**+0.126** over a shuffled partner (0.940 vs 0.813). So:

- the `r ≈ 0.93` headline and the published additive reference **0.598** are not
  on the same scale — 0.93 here is what this axis gives almost anything, and
  the number that carries information is the *margin over the null*;
- the interaction term (Norman epistasis flavour) contributes **+0.005** at
  best and cannot exist at all for a genuinely unseen pair;
- the honest claim to the operator is **additive-only, +0.07 over a
  mean-delta null, on a stated split** — not "we beat 0.598".

## Consequence for our own reporting

Every delta-space Pearson we have quoted — the BMB devscore bundle numbers
(0.212/0.118/0.240/0.215), the k206 family, the k207 delta comparators — is on
an axis where a target-free constant may score high. **A delta-space Pearson
without its mean-delta null beside it is not a result.** That audit (the null
floor for the BMB devscore metrics, per context) is the natural next run, and it
is cheap: same harness, one extra arm.

## Reproduce

```bash
MODAL_PROFILE=thepapajams modal run tools/modal_bmb_norman.py --stage lpo
MODAL_PROFILE=thepapajams modal volume get kytos-vcc \
  bmb-norman/combo-20261123/lpo_eval.json .
```
