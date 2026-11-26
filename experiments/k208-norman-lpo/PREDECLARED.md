# k208 — Norman combo split: is r ≈ 0.93 leakage?

Written **2026-11-26, before the run.** (k207c and k207d were filed late or not
at all; this one is on the record first.)

## The claim under test

We report roughly `r ≈ 0.93` on the `norman19_combo` predictor against a
**self-seeded** split: 25% of combos held out at random, everything else in
training. The published additive reference row is 0.598. The self-seeded
construction has a structural property worth naming: because genes recur across
combos, a held-out combo `(A, B)` almost always has training combos containing
`A` and containing `B` — which is exactly the evidence the interaction term
reads. So the split may be handing the model its own answer.

## Design

`lpo_eval` in `tools/modal_bmb_norman.py`, on the existing harvest
`/kytos-vol/bmb-norman/combo-20261123/stats.npz` (no re-harvest, no new data).

For each of 5 seeds:

1. Draw test combos until `≈25%` of combos are held out, adding both partners of
   every test combo to a reserved gene set `P`.
2. `train_lpo` = combos disjoint from `P` — i.e. **no training combo shares a
   partner with any test combo**.
3. `train_leaky` = all non-test combos (the current construction).
4. Score every test combo three ways: additive (`d_A + d_B`, split-independent),
   interaction with `train_lpo`, interaction with `train_leaky`.

Also run the plain self-seeded split once, to reproduce the headline number on
the same store.

## Predictions

**P1 (pair set barely matters for additive).** Additive `r` on the
partner-disjoint test set is within ±0.10 of additive `r` on a random holdout —
the additive baseline reads only measured singles, so the split cannot help it.
*Falsified if* the two additive numbers differ by more than 0.10.

**P2 (the interaction gain is real only with partner evidence).** Interaction
with `train_leaky` beats additive by **≥ 0.10** median `r` on the same test
combos.
*Falsified if the leaky gain is < 0.05.*

**P3 (with partners held out, the interaction term is exactly the additive
term).** Under `train_lpo` neither partner of any test combo appears in any
training combo, so no residual exists for either and the predictor collapses to
additive — bit-identically (`max |pred_lpo − pred_additive| = 0.0`), not merely
approximately.
*Falsified if any test combo retains residual evidence* (`max |diff| > 1e-12`).

**P4 (the honest split is expensive).** Holding out 25% of combos with disjoint
partners removes **≥ 40%** of the remaining combos from training (genes recur
across many combos), so `train_lpo` is materially smaller than `train_leaky`.
*Falsified if* training retains more than 60% of the non-test combos.

**What each outcome means.** If P2 and P3 hold, the `r ≈ 0.93` headline is a
partner-overlap artefact: the defensible number for a genuinely unseen pair is
the additive one, and the claim we make to the operator must be additive-only
with the split stated. If P3 is falsified (residuals survive), there is real
transferable interaction structure and the claim gets stronger, not weaker.
