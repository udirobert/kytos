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
s=8 and converges there. **Correction (k224):** these raw-metric observations
stand, but “`s ≈ 4` weighted is the operating point” is superseded; the
corrected schema-v2 k562 amplitude leader is `w-2p0`.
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
| k207b | is the shipped amplitude right? | **done; aggregate inference superseded by k224** — α=0.0414 was far too small for count-domain generation and `de_prob` weighting beat dense on raw `pds`; do not quote `s≈2–4` as a settled operating point without the schema-v2 read | met: raw amplitude sweep |
| k207c | do the numbers survive a random sample? | **done** — yes, and the alphabet cost us 0.10 raw `pds`: 150 random targets give 0.842 (dense s=2) … **0.875 (weighted s=4)**; `w` beats `u` on raw `pds`/`jaccard` at every amplitude. k224 supersedes the aggregate operating-point inference | met: random sample |
| k207d | second context (rpe1) | **done 2026-11-26** — pds **0.892** at weighted `s=1` (grid low edge); `w` beats `u` by +0.065…+0.087; α does NOT predict the count-domain amplitude (3 of 5 predictions falsified) | met: second context |
| k207e | rpe1 low grid (bracket the peak) | **done 2026-11-26; aggregate inference superseded by k224** — raw `pds` peak is interior at weighted `s ≈ 1`; dense `pds` is amplitude-flat so the +0.06 `w` gap is structural; rpe1 expression cost is baseline, not effect; 4 overlapping arms reproduced bit-identically | met: raw bracket |
| k207f | per-context count-domain α/amplitude refit into the shipped stores | **re-opened by k224** — the migrated anchors make `w-2p0` the best corrected k562 amplitude reading and `u-2p0` the best corrected reading in rpe1/jurkat/hepg2. Do **not** refit the previous `s=4`/`s=1` story into stores; any refit now needs a fresh pre-declared amplitude/interface decision under the metric contract | blocked pending re-read |
| k208 | is the Norman combo r=0.93 leakage? | **done 2026-11-26** — no: additive alone is 0.940, the interaction term adds +0.005 leaky and **exactly 0** with partners held out, and a **target-free constant scores 0.871**. The 0.93 is a shared response, not a combo model | met: leave-partner-out |
| k211 | can the DE family be bought with shaping knobs? | **done 2026-11-26** — no: γ and top-K reproduce the k038 frontier, both structural predictions falsified. Read from the pinned scorer's `docs/metrics.md`: `fid` is a correct-sign **yield** over `max(|pred|, N_conf)` and `reach` is the deepest p_adj prefix with running directional purity ≥ 0.9 (zero below it) — both read the **sign of the head**, which magnitude cannot move | met: 8 arms |
| k212 | does cross-source sign unanimity buy head purity? | **done 2026-11-26** — partially, and only in combination: **unanimity + a 300-gene cut posts `fid` 0.5168** (best ever, +0.083) but costs nmae 1.90, mse 0.031, jaccard 0.066 | met: 6 arms |
| k213 | the `context_mean` floor for every cell-level metric | **done 2026-11-26** — we have **two live channels, not six**: `pds` 0.875 vs floor 0.526, `fid` 0.434→0.517 vs floor **0.0**, `reach` 0.294 vs 0.086; `jaccard` is **at the floor** (0.14712 vs 0.14667 null), `nmae` at no-skill (1.012 vs 1.003), `mse` **worse than the floor** (0.0093 vs 0.0060) | met: floor measured |
| k214 | the scaled span (floor → replicate) | **done 2026-11-26; ship verdict withdrawn 2026-12-15 (k224)** — ceiling measured, but the original aggregation used diagnostic `expr_mse_unbiased` and an invalid zero clip. Corrected schema-v2 k562 means: base **0.2769**, `a90k300` **−0.0485**; `a90` is only +0.0003 over base. The gate does **not** ship on k562 | anchors tracked; conclusion superseded |
| k215 | the same recipe on rpe1 (its own amplitude) | **done 2026-11-26** — 5/5 predictions held and the raw `fid` replication remains true. Corrected schema-v2 means: `a90k300` **0.2820** vs same-amplitude base **0.2375**, so the gate is positive in rpe1; however ungated `u-2p0` is better still at **0.3337**, so it is not the current best rpe1 arm | met; ship inference superseded |
| k216 | rpe1 anchors (`context_mean` floor + replicate ceiling) | **done 2026-11-26; aggregate corrected 2026-12-15 (k224)** — `K=300` remains better than `K=150` within gated rpe1 arms (0.2820 vs 0.2533), but “`K=300` ships for both” is withdrawn: both gated k562 arms lose badly under the corrected contract | met; ship inference superseded |
| k218 | third context (jurkat) prep + amplitude + anchors | **done 2026-11-26; aggregate corrected 2026-12-15 (k224)** — prep/axis findings stand. Corrected schema-v2 amplitude best is **`u-2p0` 0.3352**, not `w-4p0` (0.3091). Raw result receipts recovered from Modal and tracked | met; amplitude conclusion superseded |
| k219 | does the k212 sign gate still pay where the baseline is sign-accurate? | **done 2026-11-26 — NO, strengthened by k224** — `a90k300` lifts jurkat `fid` but the corrected policy mean **falls 0.3091 → −0.0173**. The old clipped means (0.3382→0.3074) are historical schema-v1 numbers, not scorer expectations | met: third context |
| k220 | fourth context (hepg2) amplitude + anchors | **done 2026-11-26; aggregate corrected 2026-12-15 (k224)** — raw `fid` findings stand, but corrected schema-v2 amplitude best is **`u-2p0` 0.3052**; `w-4p0` is 0.2711 and `u-4p0` 0.2064. The three-of-four `s=4` story is withdrawn | met; amplitude conclusion superseded |
| k222 | P1 transfer matrix (per-cell-line donors from L0) | **done 2026-12-15** — all 20 off-diagonal cells completed at dense `s=2` with 139–150 targets. **P1 falsified** (pooled clears best panel single in only jurkat/hepg2), **P2 held** (k562 top panel donor into jurkat/hepg2), **P3 falsified** (negative controls too close in three rows). Directional transfer is real, but cross-context magnitude/expression calibration is the exposed gap | met; next is magnitude calibration + the separate Gate B filing |
| k223 | execution rehearsal ×3 (program: execution) | **done 2026-11-26** — `tools/rehearse_submission.py` drives the shipped generator on a synthetic panel and checks 11 contract properties, byte-identically three times (digest `6cc9884b…`); five tampered artifacts are rejected, including a control-only output and a dropped index. `vcc prep`/scoring/upload remain unrerehearsed and the receipt says so | met: rehearsal ×3 |
| k224 | metric contract + anchor migration | **done 2026-12-15, no new compute** — pinned contract written; all four anchors migrated to schema v2 with signed spans/policy means; k562 golden-arm reference and drift tests added. Corrected best amplitude readings: k562 `w-2p0` **0.3043**, rpe1/jurkat/hepg2 `u-2p0` **0.3337/0.3352/0.3052**. k214/k216 ship verdicts withdrawn | met: contract + anchors + golden reference |
| k217 | sign-head Gate A (program P2a) | **done 2026-12-15 — Gate A passed** — primary significant-subset LOSO AUC **0.7304/0.7577/0.7739/0.7709** in k562/rpe1/jurkat/hepg2; self-gene-excluded AUC **0.7301/0.7575/0.7737/0.7707**; P1/P2/P3 all held in 4/4 folds. This establishes cross-context sign discrimination only. Gate B/P2b is **not** authorised until its own predeclaration freezes the wiring arms, amplitude/interface choice, and cost bound | met: Gate A; next is a separate Gate B filing |
| k225 | sign-head Gate B / P2b wired downstream gate | **done 2026-12-15 — Gate B failed decisively** — all 16 arms scored 150/150 targets. **P1 falsified** (0/4 contexts improved both `fid` and `reach` by ≥0.05; reach fell 0.2129–0.2687 everywhere) and **P2 falsified** (0/4 contexts avoided a >0.02 policy-mean loss; losses 0.3590–0.5399). P3/P4 diagnostics held but cannot rescue the primary. The fixed sign-wiring axis is killed; future use requires a new calibration/interface predeclaration | met: wired downstream decision |
| k208b | mean-delta null floor for every delta-space Pearson we quote | **next** — same harness, one extra arm; the BMB bundle numbers 0.212/0.118/0.240/0.215 are unanchored until this lands | — |
| k209 | control expression for `de_prob` | queued | — |
| k210 | price one bulk source | queued | — |
| BMB | operator token + task package | **blocked externally** — outreach sent 2026-11-24; public fallback issue #72 opened the same day; one Gmail follow-up recorded 2026-12-01; no reply/token/package recorded as of 2026-12-15 | — |
