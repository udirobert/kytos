# Engine v2 — active plan (k207 → k210)

Status: **ACTIVE** · Written **2026-11-24** · Owner: udingethe.
Spec parent: [`engine-v2-design.md`](engine-v2-design.md) (layers, §9 milestone
table). This file holds *what we are doing next, why, and what would make us
stop*. Per-run receipts land in `experiments/<run>/`; the run log lives in
`experiments/README.md`. Dated status lives here and in the design §9 table —
nowhere else.

## Why these four, in this order

k201–k206b built the stack and measured the interface. What we still lack, in
order of how much it changes our position:

1. **a real score** — every number we own is delta-space. Nobody can compare
   it to a leaderboard, a podium band, or their own baseline. We hedge in
   every conversation because of it.
2. **a guard on our strongest claim** — the Norman combo row (r ≈ 0.93) comes
   from a self-seeded split where combos share partners. If it is leakage, we
   are advertising a number we cannot defend.
3. **the DE head's missing feature** — `de_prob` earns its place as a weight
   but only reaches AUROC 0.61–0.74 out of context. The design names the gap
   (control expression: unexpressed genes cannot be DE) and it is still not in
   the L1 schema.
4. **breadth** — the one axis where a public-data program can still move a
   lot, and the one most likely to eat a week. Prove the bulk path on a
   single source before committing to it.

## k207 — real cell-level score (the missing measurement)

**Question.** What does our shipped engine actually score on the official six
metrics, on held-out perturbations with real cells and real controls?

**Why now.** This is the only item that converts an uncommittable proxy into a
reportable result, and it is the first thing the BioModelBench operator will
ask for.

**Scope.**

- One context first (`k562`, Replogle22), held-out STATE test genes — the same
  targets k206/k206b reported delta-space numbers on, so the comparison is
  exact.
- Extract per-cell matrices for held-out targets + control cells (public
  source; reuse whatever raw files the k201/k202 harvest already cached on
  `kytos-vcc` before re-downloading anything).
- Predict with the shipped effect (`α · lfc_hat × de_prob`, store
  `bmb-k562-20261124`) through `src/kytos/models/dual_moment.py` unchanged —
  the generator is not the variable under test.
- Score with the pinned cell-eval2 (`5e648335…`, `pdex==0.3.0`) `vcc2026`
  preset on the real held-out cells.

**Gate.** Six official metrics reported for k562 with the DE-count and
reach-curve diagnostics beside them, and a same-protocol run of the *previous*
interface (dense `lfc_cal`, no weight) so the delta→weight gain is measured on
the real scorer rather than the proxy.

**Kill criteria.** If the pipeline cannot produce a `vcc_score`-shaped number
on one public context after two attempts, stop and report what blocked —
per-cell extraction, scorer contract, or memory — rather than widening scope.

**Receipts.** `experiments/k207-cell-score/`; runner
`tools/modal_k207_cell_score.py`.

## k208 — Norman combo split, leave-partner-out

**Question.** Is the combo predictor's r ≈ 0.93 an artefact of partner
overlap in the split?

**Why now.** We currently look strongest exactly where the split is weakest.
The published reference row for `norman19_combo` is 0.598 (additive); we claim
to clear it, and should be able to defend that.

**Scope.** Rebuild the held-out set so no test combo shares a partner with any
training combo of the same gene (group by partner, not by combo), re-fit the
interaction-residual term on the reduced training set, and re-score. Same
predictor, same metric, only the split changes.

**Gate.** A leave-partner-out number reported next to the self-seeded one. The
claim we are allowed to make afterwards is whichever number survives.

**Kill criteria.** None — a negative result is as useful as a positive one
here, and it costs an afternoon.

**Receipts.** `experiments/k208-norman-lpo/`; extends
`tools/modal_bmb_norman.py`.

## k209 — control expression into L1 (the DE head's missing feature)

**Question.** How much of the out-of-context AUROC gap (0.61–0.74 vs 0.796
in-distribution) is the missing "is this gene even expressed here" feature?

**Why now.** The design lists it as a known omission rather than a discovery
task — the cheapest remaining accuracy on the metric family that carries
two-thirds of the score.

**Scope.** Add per-gene control expression for each store's own context to the
L0/L1 schema (a `ctrl_mean` vector per store, already cheap to emit at
harvest), carry it into the L2 feature matrix, and re-run the LOSO training
with and without it. One variable.

**Gate.** Held-out `de_prob` AUROC on the four k206 contexts, with and without
the feature, same folds. Adopt only if the gain is consistent, not one-context.

**Kill criteria.** If the four-context AUROC gain is < 0.01, the feature stays
out and the finding is recorded — the head's limit is label regime, not
features, which redirects k205b toward regime-matched labels.

**Receipts.** `experiments/k209-ctrl-feature/`; touches
`tools/evidence_l0.py`, `tools/modal_k204_meta.py`,
`tools/modal_k205_deset.py`.

## k210 — one bulk source, end to end

**Question.** Does the bulk path actually pool cleanly into L0 with the same
statistic, or is it a separate ETL project wearing a milestone's clothes?

**Why now.** Breadth is the axis where a public-data program still has room,
but the design's §2 bulk corpus (ENCODE, LINCS, PerturbAtlas, KnockTF, ARCHS4)
is the most expensive thing on the roadmap. One source settles the cost.

**Scope.** Exactly one source, chosen for panel-gene coverage against our
existing targets (PerturbAtlas or KnockTF first; LINCS only if compounds
matter, which for a knockdown consensus they do not). Land L0 stores with the
existing schema, run the invariant checks, and measure whether the new source
moves the L1 consensus on covered targets at all.

**Gate.** Stores pass the k201 invariant checks; the source is visible in the
L1 as a distinct `kind`; and the panel-coverage number is recorded. **No
leaderboard or BMB work depends on this** — it is an investment gate, not a
result.

**Kill criteria.** If one source's ETL exceeds a day of agent time without a
landed store, park the axis and say so — the point was to price it, not to
sink a week.

**Receipts.** `experiments/k210-bulk-harvest/`.

## Standing rules (unchanged, apply to all four)

- Pre-declare the prediction in the run's receipt before the run, and record
  the outcome against it, failures included.
- Held-out means held out: fit on visible/training targets, never on the rows
  being scored (k206's α mistake is the standing example).
- Proxy metrics are labelled as proxies. `delta_space_*` never becomes a
  `vcc_score` by proximity.
- Any context-fit constant ships with the receipt that justifies it, or not at
  all.

## Status board

| run | question | state | gate met |
|---|---|---|---|
| k207 | real cell-level six-metric score on k562 | **done** — pds 0.689 shipped / 0.735 dense on 40 targets; DE family median ≈ 0 | met: six metrics reported |
| k207b | is the shipped amplitude right? | **done** — no: α=0.0414 was ~2 orders too small; `s≈2–4` weighted is the operating point, `de_prob` weighting confirmed better than dense | met: amplitude sweep |
| k207c | do the numbers survive a random sample + second context? | **next** | — |
| k208 | is the Norman combo r=0.93 leakage? | queued | — |
| k209 | control expression for `de_prob` | queued | — |
| k210 | price one bulk source | queued | — |
| BMB | operator token + task package | **outreach sent 2026-11-24**; follow-ups 2026-12-01 / 2026-12-08 | — |
