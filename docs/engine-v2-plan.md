# Engine v2 — active plan (k207 → k210)

Status: **ACTIVE** · Written **2026-11-24** · status annotations updated **2026-12-15** · Owner: udingethe.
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

## k207c — the random sample (done 2026-11-26)

**Question.** Do k207's six-metric numbers survive a sample that is not the
alphabet?

**Gate (recorded as a status-board question, not a numeric pre-declaration —
thinner than the standing rule allows).** Same scorer, same generator, only the
sample changes, and the k207b ordering (`w` > `u` on `pds`) must survive for the
interface claim to stand.

**Outcome.** Sample: 150 random (seeded) held-out k562 targets. `pds` 0.842
(`u`, s=2) … **0.875** (`w`, s=4) — up ~0.10 from the alphabetical 40, so every
k207/k207b `pds` was an understatement. `w` beats `u` on `pds` (+0.022…+0.053)
and `jaccard` (+0.028…+0.103) at every amplitude; `u` keeps `fid`/`reach` below
s=8 and converges there. Operating point confirmed at **s ≈ 4 weighted**.
Receipts: `experiments/k207-cell-score/sweep-random/`.

**Still open.** The second context. A count-domain amplitude does not transfer
across contexts (delta-space α spans 0.041 → 1.75), so each context needs its
own sweep before any α is refit into a shipped store.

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
| k207c | do the numbers survive a random sample? | **done** — yes, and the alphabet cost us 0.10 `pds`: 150 random targets give 0.842 (dense s=2) … **0.875 (weighted s=4)**; `w` beats `u` on `pds` and `jaccard` at every amplitude | met: random sample |
| k207d | second context (rpe1) | **done 2026-11-26** — pds **0.892** at weighted `s=1` (grid low edge); `w` beats `u` by +0.065…+0.087; α does NOT predict the count-domain amplitude (3 of 5 predictions falsified) | met: second context |
| k207e | rpe1 low grid (bracket the peak) | **done 2026-11-26** — peak is interior at weighted `s ≈ 1` (0.8876/0.8896/**0.8919**/0.8903 at 0.25/0.5/1/2); dense `pds` is amplitude-flat so the +0.06 `w` gap is structural; rpe1 `mse` floor 0.024 is baseline, not effect; 4 overlapping arms reproduced bit-identically | met: bracket |
| k207f | per-context count-domain α refit into the shipped stores | **next** — k562 `s=4`, rpe1 `s=1`, both with receipts | — |
| k208 | is the Norman combo r=0.93 leakage? | **done 2026-11-26** — no: additive alone is 0.940, the interaction term adds +0.005 leaky and **exactly 0** with partners held out, and a **target-free constant scores 0.871**. The 0.93 is a shared response, not a combo model | met: leave-partner-out |
| k211 | can the DE family be bought with shaping knobs? | **done 2026-11-26** — no: γ and top-K reproduce the k038 frontier, both structural predictions falsified. Read from the pinned scorer's `docs/metrics.md`: `fid` is a correct-sign **yield** over `max(|pred|, N_conf)` and `reach` is the deepest p_adj prefix with running directional purity ≥ 0.9 (zero below it) — both read the **sign of the head**, which magnitude cannot move | met: 8 arms |
| k212 | does cross-source sign unanimity buy head purity? | **done 2026-11-26** — partially, and only in combination: **unanimity + a 300-gene cut posts `fid` 0.5168** (best ever, +0.083) but costs nmae 1.90, mse 0.031, jaccard 0.066 | met: 6 arms |
| k213 | the `context_mean` floor for every cell-level metric | **done 2026-11-26** — we have **two live channels, not six**: `pds` 0.875 vs floor 0.526, `fid` 0.434→0.517 vs floor **0.0**, `reach` 0.294 vs 0.086; `jaccard` is **at the floor** (0.14712 vs 0.14667 null), `nmae` at no-skill (1.012 vs 1.003), `mse` **worse than the floor** (0.0093 vs 0.0060) | met: floor measured |
| k214 | the scaled span (floor → replicate) | **done 2026-11-26** — ceiling measured (replicate: `fid` 0.7625, `reach` 0.9452, `pds` 0.9301). **`a90k300` ships**: `fid` span 0.678 vs base 0.569, reconstructed vcc2026 average **0.2909 vs 0.2796**, because `score_agg_metrics` clamps each channel at ≥ 0 so its below-floor jaccard/nmae/mse cost nothing | met: anchors tracked |
| k215 | the same recipe on rpe1 (its own amplitude) | **done 2026-11-26** — 5/5 predictions held: `fid` **0.071 → 0.183** (+156%), `pds` +0.007, `reach` +0.027. The gate replicates. **Best `K` is context-sized** (300 k562 / 150 rpe1), matching each context's DE count | met: second context |
| k216 | rpe1 anchors (`context_mean` floor + replicate ceiling) | **done 2026-11-26** — `jaccard` floor 0.0134 (not 0.147: the k562 floor was a k562 fact), `mse` above floor here. **Corrected k215: `K = 300` wins both contexts once anchored** (rpe1 0.2675 vs 0.2593; k562 0.2909 vs 0.2652) | met: second anchor set |
| k218 | third context (jurkat) prep + amplitude + anchors | **done 2026-11-26** — **`s=4` weighted, 0.3382 anchored**: jurkat tracks k562's operating point, not rpe1's, and scores above both. Gene axis had to be promoted from `var['gene_name']` (positional index gave a silent 0/8,882 overlap). Ungated `fid` is already 0.5996 unweighted, so the gate's headroom is smaller here | met: third anchor set |
| k219 | does the k212 sign gate still pay where the baseline is sign-accurate? | **done 2026-11-26 — NO, and the reason is new**: `a90k300` lifts jurkat `fid` 0.359→0.513 (+43%) but the anchored mean **falls 0.3382→0.3074** because the top-K cut pushes a **live** jaccard channel (0.338 of span) below its floor. k214's ship verdict was k562-shaped (k562's jaccard is dead, so the cut was free) | met: third context |
| k220 | fourth context (hepg2) amplitude + anchors | **done 2026-11-26** — `s=4` again (`u-4.0` 0.3282 / `w-4.0` 0.3266, a tie), pds flat in amplitude for the 8th time, and **ungated `w-4.0` fid 0.4712** falsifies the 'weak baseline' framing: hepg2 is sign-accurate like jurkat | met: fourth anchor set |
| k222 | P1 transfer matrix (per-cell-line donors from L0) | **built, blocked** — the store audit found all four `bmb-<ctx>` L1 stores are the *same* 25-source pool with a 1-9 target mask, so the matrix's source axis had to move to the L0 evidence layer. `donor_build`/`matrix` stages written and lint-clean; the Modal workspace hit its spend limit before any arm ran, so every k222 prediction is uncompiled | — |
| k223 | execution rehearsal ×3 (program: execution) | **done 2026-11-26** — `tools/rehearse_submission.py` drives the shipped generator on a synthetic panel and checks 11 contract properties, byte-identically three times (digest `6cc9884b…`); five tampered artifacts are rejected, including a control-only output and a dropped index. `vcc prep`/scoring/upload remain unrerehearsed and the receipt says so | met: rehearsal ×3 |
| k217 | the sign head (program P2) | **spec written 2026-11-26** — `docs/engine-v2-sign-head.md`: features from the stores we already ship (agreement, `de_prob`, cross-donor sign consistency, self-gene flag, basal), LOSO by context, Gate A delta-space AUC ≥0.65 in ≥3 folds **and** ≥0.60 excluding the self-gene, Gate B wired `fid`+`reach` +0.05 in ≥2 contexts. `reach` (~0.72 of span unearned in every context) is the primary target, not `fid` | next: Gate A on Modal CPU when the spend cap lifts |
| k208b | mean-delta null floor for every delta-space Pearson we quote | **next** — same harness, one extra arm; the BMB bundle numbers 0.212/0.118/0.240/0.215 are unanchored until this lands | — |
| k209 | control expression for `de_prob` | queued | — |
| k210 | price one bulk source | queued | — |
| BMB | operator token + task package | **blocked externally** — outreach sent 2026-11-24; public fallback issue #72 opened the same day; one Gmail follow-up recorded 2026-12-01; no reply/token/package recorded as of 2026-12-15 | — |
