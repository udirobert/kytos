# VCC strategy — validation first

Status: **CONCLUDED 2026-11-19 — see `docs/vcc-postmortem.md`** · Updated **2026-12-15** · Owner: udingethe

This file is now the **historical 2026 validation-first strategy record**, not
the active forward plan. (The filename is older still — it predates the
validation-first pivot; the two-track plan survives only as the appendix
below.) The active post-season program is
[`vcc-2027-program.md`](vcc-2027-program.md) with its engine status board in
[`engine-v2-plan.md`](engine-v2-plan.md). Historical scores and run notes stay
in `experiments/README.md`; older strategy/runbook documents are appendices
only and must not be used to select the next experiment without checking their
validity caveats. References below to material being embargoed are
time-of-writing records; the 2026 embargo was lifted after the Nov 19 reveal.

## Final historical state

- **Final phase: CONCLUDED (winners announced Nov 19).** The Oct-22 drop
  landed contexts D/E/F, panel `vcc2026-test-1`, 300 targets (171 new vs
  validation), same 18,533-gene axis. `kytos-k043-final-sagr-dm` (entry
  `Ov4qNbLHMb1dRRyqxDn8`) shipped the k040 recipe rebuilt on the final panel —
  final-panel `consensus_w_ctr_sagr` from the genome-wide k034 extracts + k036
  stats, champion dual-moment generator unchanged, packaged/submitted with
  `vcc-cli==0.3.0`. Published hidden-test result: **overall +0.1380135889,
  rank 312/805** (winner +0.4399); component analysis is in
  [`vcc-postmortem.md`](vcc-postmortem.md) and
  `experiments/k043-final-sagr-dm/final_result.json`. The challenger path was
  closed before submission: the k039-audited public screens covered none of the
  171 new targets eligibly (the 72-hit RPE1 set is CRISPRa). Tool:
  `tools/modal_k043_final_sagr.py`; runbook: `docs/final-phase-runbook.md`.
- **Best recorded validation submission:** `kytos-k040-sagr-dm`, overall
  **+0.1286** (entry `0CfRKgZPxSFzOh59fAXN`, 2026-10-12) — the k027
  champion generator unchanged, delta source = `consensus_w_ctr_sagr`
  (weighted consensus with per-gene sign-agreement shrinkage from the
  k036 X-Atlas per-sample stats). That delta set is the Oct-22 ship
  recipe because its agreement stats exist genome-wide, covering
  unseen-panel targets no other variant can. Prior best:
  `kytos-k027-consensus-dm`, overall
  **+0.1262**, rank **308 of 1088** at capture (entry `fN4wjAp9BUEvHtGWk0az`,
  2026-09-22; the board has since grown past 1,290 — rank drifts) —
  consensus deltas + dual-moment count generation — champion until k040
  (details below).
  **Confirmed stable 2026-10-03:** `kytos-k037-k027-rescore` resubmitted that
  bundle byte-identically and reproduced **+0.12617** (Δ3e-5 over 11 days),
  so scoring/panel/anchors do not drift and cross-date comparisons are valid.
  That probe also captured k027's six components for the first time — the
  canonical per-component baseline (see the k035 correction below).
  Supersedes
  `kytos-k026-consensus-w-ctr` (+0.0670, rank 512) and
  `kytos-k011-ds-x1p7` (+0.059575, rank 486 at its snapshot, entry
  `dZk0Sca5UtJluzzfUdMf`). Treat all ranks and thresholds as dated
  snapshots; refresh them before using them for planning.
- **Objective:** make comparisons trustworthy before choosing the next model
  change. We are not assuming that more architecture complexity is the missing
  ingredient.
- **Completed lever (2026-09-28): k033 trained-signature track — negative.** A
  State Transition model trained on the Replogle genome-wide K562 Perturb-seq
  bundle (272/300 panel-target coverage) was the first *learned* signature
  source; all prior submissions, including k027, ship transplanted
  mean-shift signatures, which the k022 paired-panel audit showed reach
  roughly half of measured in-context transfer. It trained to 40k steps,
  emitted learned deltas through `tools/modal_k033_delta_calibrate.py`, and
  went through cell-eval2 Gate B round 10 (ST-only / ST-raw / ST×consensus-blend
  arms + drift control). **All three ST arms lost to the drift control** — the
  learned signature did not recover per-target direction as well as the
  transplanted consensus mean, and no blend beat the reference. No submission
  slot was spent. Implementation-specific (one model class/corpus), not a
  class-wide falsification. Status and infra notes: `AGENTS.md` §4 (`k033`).
- **Completed levers (2026-10-12): three more axes closed; ship recipe
  set.** (a) k039 public-source audit — no processed public knockdown
  corpus covers the panel in a missing lineage (essential-library wall;
  the one nominal hit is CRISPRa). (b) k041 LOLO source-mixing — oracle
  bound says selection > blending, but basal similarity does not predict
  which source transfers, so nothing to condition on; learned-delta axis
  closed at rung 1. (c) k042 dual-moment response heterogeneity — scalar
  amplitude / escape-mixture / measured-dispersion arms all below the
  promotion margin; the bulk-vs-cell reconciliation already saturates
  useful heterogeneity. The method class is fully explored: the Oct-22
  play is executing the k040 build path on the final panel, not further
  mechanism search. Details: `AGENTS.md` §4 (`k039`–`k042`),
  `docs/k039-…`, `docs/k041-…`.
- **Implementation progress:** strict prediction-artifact metadata, baseline
  backfill for uncovered targets/contexts, no-op parity and A-only context
  isolation are verified on synthetic fixtures. Full-panel parity is not yet
  verified.
- **Gate A (axis): RESOLVED 2026-09-21.** The three Atlas-only labels are
  `make_unique` duplicate-symbol artifacts with no stable IDs and distinct
  expression profiles; they are dropped under an explicit recorded-drop rule
  (`--allow-axis-drop`, >50-label mismatch still blocks). Audit report:
  `experiments/k022-pipeline-audit/axis-20260921-01/axis_report.json`.
- **Gate B (scorer): pinned + smoke-tested 2026-09-21.** The historical
  `.venv-eval2` held `cell-eval2` 0.16.0 @`5e64833` + `pdex`; it is optional
  and absent locally by default now, while the same pin runs on Modal. The full
  `run → baseline → prep-real-bundle → score` path passed on a synthetic
  fixture and enrolled a competition bundle. Resolved contract: cpu + pdex +
  bulk_lognorm + counts; `pert_col` defaults to `target` vs Atlas
  `target_gene`; fractional predictions refused under `input_type=counts`.
  **Production equivalence still unverified** (anchor-bundle rules, DE-engine
  parity, pert_col naming). Report:
  `experiments/k022-pipeline-audit/eval2_contract_smoke.json`.
- **Gate C (controlled diagnosis): DONE 2026-09-21.** `paired47-20260921-01`
  evaluated 32/47 paired targets on the aligned axis. **Signature content is
  the bottleneck:** borrowed K562 deltas reach roughly half the
  measured-in-context transfer quality; the transport generator is
  calibrated on real controls. A precomputable transferability gate is
  **falsified**: `cos(delta_k562, delta_hesc)` predicts borrowed-signature
  success only weakly. Exact diagnostic values are embargoed:
  `experiments/_embargoed/diagnostic-numbers.md`. Receipts:
  `experiments/k022-pipeline-audit/paired47-20260921-01/`.
- **Gate D consequence:** uniform levers (delta_scale, kd_std, per-context
  amplitude) and gate-based signature selection are exhausted. Remaining
  signature-content routes: multi-source consensus ensembles, common-response
  centering, promoter-neighbor priors, or a learned transfer model.
- **k023 multi-lineage consensus (2026-09-21, diagnostic only):** extracted
  per-target deltas from X-Atlas HCT116 (343/343 covered) and HEK293T
  (343/343) via streaming `expression.lance` scans (46.5B rows total), CD4
  Marson 2025 `log_fc` (282/343, sha256-pinned), and a K562 repack. Cross-
  lineage delta agreement is near-orthogonal on the panel axis. A consensus-
  weighted variant set (`consensus_mean`,
  `consensus_w` 2:1:1:1, `*_ctr` common-response-centered, `*_ncell`
  cell-count-weighted) was built by `tools/build_consensus_deltas.py`.
  **Leak found & fixed:** `delta_matrix_src.npz` rows for the 47 eval targets
  are in-context hESC deltas (atlas-preferred merge), so the first
  consensus5 audit's "k562" arm was a leaked pseudo-ceiling, not a
  borrowed source. The honest re-run (`consensus5-20260921-03`, Replogle-K562
  for paired targets) reproduces the paired47 baseline exactly; consensus
  variants land within noise of it, winning most targets pairwise
  without moving the aggregate median —
  near-orthogonal lineages suppress noise without adding shared signal.
  **Consensus ensembling is a marginal proxy improvement, not a fix for the
  signature-content gap.** Exact arm values are embargoed:
  `experiments/_embargoed/diagnostic-numbers.md`. Receipts:
  `experiments/k023-consensus/extract-20260921-01/`,
  `experiments/k022-pipeline-audit/consensus5-20260921-01/` (leaked-baseline
  record), `consensus5-20260921-03` (honest result).
- **k024 promoter-neighbor prior (2026-09-21, measured):** ported the
  kaipengm2 CRISPRi local-silencing prior into the k022 diagnostic
  (`pn2-20260921-02`). Coordinates from UCSC `wgEncodeGencodeCompV47`
  (gencode v47; EBI refused at build time — provenance noted). 85 pairs
  over 343 targets; 7/32 powered eval targets covered. Result: the
  standalone prior is comparable to borrowed K562 on covered targets and
  the post-scale cap improves most covered borrowed arms, but per-target
  gains are small and the aggregate median does not move. Exact values
  embargoed: `experiments/_embargoed/diagnostic-numbers.md`. **A
  correctness prior worth keeping, not a gap-closer.** Receipts:
  `experiments/k024-promoter-prior/` and
  `experiments/k022-pipeline-audit/pn2-20260921-02/`.
- **Signature-content impasse — formally recorded, then partially revised:**
  `docs/signature-content-impasse.md`. Uniform tuning exhausted, the
  transferability gate is falsified, and the promoter-neighbor prior is
  coverage-bound. The consensus "marginal" verdict was based on a median
  cosine proxy — the k025 Gate B run revised it (below).
- **k025 Gate B first real-data run (2026-09-22):** `gate-20260921-01`
  generated production-shaped predictions (HeterogeneousTransportSampler
  kd_std=2.0, `library_cap="median"`, 400 cells/pert, int32 counts) for 7
  arms and scored each through pinned `cell-eval2` 0.16.0 on the 47 paired
  hESC eval targets (93,697-cell real subset, 5 anchor splits). Result:
  **`consensus_w_ctr` beats champion-equivalent k562_ds1p7 on avg_score**;
  the metric-level breakdown and promoter-cap interaction are embargoed.
  Caveats: local bundle ≠ live competition anchors; 47 hESC targets only;
  one component metric saturated for all non-oracle arms (details
  embargoed).
  **Exact metric values and per-metric findings embargoed until Oct 22 —
  receipts moved to `experiments/_embargoed/k025-eval2-gate/`
  (local-only).**
- **k028–k030 submissions (2026-09-23/24, all leaderboard-public):**
  `kytos-k028-consensus-dm-pk12` +0.1239 (rank 369) and
  `kytos-k029-consensus-eb2-dm-pk12` +0.1115 (rank 416) both regressed
  vs k027 — pool_k and agreement-shrinkage departures did not transfer.
  `kytos-k030-consensus-meanj-dm` +0.1088 (rank ~435) added Jurkat
  CRISPRi deltas (GSE249595 stim arm) to a uniform 5-source mean —
  also a regression. **k027 (+0.1262) remains champion.** Receipts:
  `experiments/k030-consensus-meanj-dm/`.
- **Gate B rounds 11–12 (2026-09-28):** bulk-amplitude sweep +
  eb2/uncentered/composition probes all landed within noise of the drift
  control — no promotion candidate, no slot spent. New diagnostic fact:
  raw `expr_mse` is set by `bulk_amplitude` alone and is direction-bound
  (bulk-shift direction vs real near-orthogonal), the same constraint as
  `pds`/`reach` rather than an independent channel. `nctr` (uncentered
  consensus) was the only signature-side gain this round — a candidate
  recipe switch for the blind final phase, hESC-evaluated only.
  Arm-level detail: `experiments/_embargoed/k025-eval2-gate/gate-20260928-{02,03}/`.
- **Final-phase readiness (k034, 2026-09-28):** the final test set
  releases Oct 22 as contexts D/E/F with a NEW perturbation panel;
  winners are decided by a blind submission due Nov 5 — the validation
  leaderboard rank itself does not determine the outcome. Genome-wide
  deltas for all five sources are pre-extracted (`/kytos-vol/k034-final-prep/`),
  the submit path is rehearsed end-to-end on a mock D/E/F panel
  (`vcc prep --contexts D,E,F` dry-run PASS), and
  `docs/final-phase-runbook.md` has the Oct-22 checklist.
- **Probe cadence live (2026-09-30, corrected 2026-10-03):**
  `kytos-k035-ctragr-dm` = +0.1242 — a statistical tie with champion. Its
  original reading ("all pre-declared predictions confirmed, pds/reach record
  highs") was written before the champion's components had ever been captured.
  `kytos-k037-k027-rescore` (+0.12617, byte-identical resubmit of k027's own
  bundle) supplies them: the agreement gate raises `pds` (+0.0081) but lowers
  `reach` (−0.0095), `nmae` (−0.0052), `mse` (−0.0031) and `fid` (−0.0021), and
  the six channel deltas sum to the observed overall loss. **The gate is a
  component reshuffle, not a win**; `consensus_w_ctr_agr` remains the reference
  delta set only because pds is the channel nothing else moves.
  **Axis closed 2026-10-03 by `kytos-k038-ctragr-tight-rmass-dm` (+0.12544, a
  second tie):** tightening the gate (0.40/0.80) plus the row-norm mass restore
  produced the best `pds` (0.6136), `nmae` and `jac` yet and the *worst*
  `reach` (0.0541). Across the three gate settings pds and rise and reach falls
  monotonically (0.6032/0.0686 → 0.6113/0.0591 → 0.6136/0.0541) — the gate buys
  direction by deleting exactly the genes that would count as reached, the two
  channels are equally weighted, and reach moves harder. That trade, not lost
  signal, is what the post-k027 plateau has been. Next machinery must **add**
  confidently-signed genes rather than sharpen the keep-mask: source
  granularity (per-donor/per-sample deltas — `tools/modal_k036_xatlas_samplestats.py`)
  or a lineage-matched second source. Components still weakest: mse, fid
  (negative), jac.
- **Final recipe decision (2026-09-28): RESOLVED.** `kytos-k034-nctr-dm`
  (single-variable ablation: champion generator + uncentered `consensus_w`
  deltas) scored +0.1178 vs k027's +0.1262 — the common-response centering
  is load-bearing. **Ship the centered k027 recipe** (`consensus_w_ctr` +
  dual-moment a1.0/b0.5/pk4) as the blind final submission.
- **k030 campaign findings (qualitative; details embargoed
  `experiments/_embargoed/k030-ctxlineage.md`):**
  - *Gate B has a context blind spot.* Its eval subset is hESC-only,
    while the official test spans three different contexts. Recipe
    ordering on Gate B demonstrably inverted vs official for
    source-mixing decisions — Gate B remains valid for generation
    mechanics and catastrophic-failure screens, but cannot arbitrate
    which source mix wins.
  - *Context-matched source self-eval* (`tools/source_selfeval.py`):
    predicting each source's held-out measured deltas from the other
    sources shows real cross-lineage transfer exists only between
    closely related lineages; T-cell-like context responses are
    unserved by every existing source, and within-source pooled
    reliability is high — deltas are reliable, *transfer* is what
    fails.
  - *New data extracted:* Jurkat E6 genome-wide CRISPRi Perturb-seq
    (stim arm, near-complete panel coverage) and HIPSCI iPSC CRISPRi
    LFCs are now staged as delta sources
    (`experiments/k030-ctxlineage/`, `tools/modal_k031_jurkat_extract.py`).
  - *Within-source reliability gating falsified:* scaling consensus
    deltas by Replogle replicate consistency removed signal in Gate B.
  - *Net read:* three consecutive official regressions on
    recipe-level changes; the `consensus_w_ctr` + dual-moment recipe
    is robustly the best measured configuration. Further gains likely
    require context-matched sources or new information rather than
    mixing-recipe tuning.

## What the history establishes—and does not

| Earlier interpretation | Updated reading |
|---|---|
| Cross-lineage transfer is dead | The tested implementations regressed, but consumer, graph, and axis confounds prevent a clean model-class conclusion. Spending stays paused. |
| k020 failed because cosine loss left magnitude unconstrained | Norm matching reduced magnitude damage, but other unresolved implementation differences remain; direction transfer is still unproven. |
| k021 proves the remaining gap splits cleanly into signature vs count modeling | It is exploratory evidence only: it used a different generator and an effect representation mismatched to that generator. |
| `fid` indicates missing covariance | The leaderboard `fid` is DE direction fidelity, not a distribution distance. It does not diagnose covariance by itself. |
| Public corpora are exhausted | Audited sources have real coverage limits, but a targeted complementary-source audit has not been completed. |
| k022 was a negative experiment | Preflight blocked on gene alignment. It was not a model result. |
| A per-target transferability gate can pick good K562 signatures | **Falsified 2026-09-21 (paired47):** `cos(delta_k562, delta_hesc)` predicts borrowed-signature success only weakly (exact r values embargoed). No cheap gate exists in the paired source data. |
| The generator/dispersion is a main defect | **Refuted 2026-09-21:** transport null on real controls is calibrated; borrowed-signature direction is the quantified gap — roughly half the measured in-context transfer (exact values embargoed). |
| Gate B arm ordering predicts official ordering | **Inverted for source-mixing recipes (2026-09-24):** the hESC-only eval subset rewards unweighted/no-shrinkage recipes that lost officially; the champion recipe ranks near the bottom locally. Gate B still validates generation mechanics and catches catastrophic variants. |
| Adding a matched-lineage delta source helps | **Unproven officially (2026-09-24):** Jurkat stim deltas are the only real T-cell-context signal and are net-neutral locally, but the mixed-recipe submission regressed — confounded with dropping the champion mixing recipe. |

## Decision sequence

### Gate A — data and pipeline integrity — **PASSED 2026-09-21**

The axis mismatch was resolved by a recorded drop of three `make_unique`
duplicate-symbol artifacts (no stable IDs, distinct expression evidence —
suffix mapping would fabricate effects). Aligned axis: 18,077 labels, hash
`9e985eba…0561`. Strict-by-default with an explicit `--allow-axis-drop`
opt-in; >50-label mismatches still block. Report:
`experiments/k022-pipeline-audit/axis-20260921-01/axis_report.json`.

Real-input parity remains partially open: verified on synthetic fixtures and
on the k022 diagnostic path; a full-panel consumer parity run has not been
done.

### Gate B — official scoring contract — **SMOKE-VERIFIED 2026-09-21**

Pinned `cell-eval2` 0.16.0 @`5e64833` + `pdex` in the historical `.venv-eval2`
(Python 3.12.8; absent locally by default after later disk cleanup). The full competition path
(`run → baseline --save-pred → prep-real-bundle → score --real-bundle`)
passed on a synthetic fixture and enrolled a real competition bundle
(`rule_digest` set, zero mismatches). Resolved contract: cpu + pdex +
bulk_lognorm + counts input; `pert_col` defaults to `target` while the Atlas
uses `target_gene`; fractional predictions are refused under
`input_type=counts` (baseline-only flag). Report:
`experiments/k022-pipeline-audit/eval2_contract_smoke.json`.

Important implication: `pds_cosine` excludes all panel target genes. Direct
self-knockdown is not PDS signal, and PDS rank values are panel-dependent.

**First real-data run DONE 2026-09-22** (`gate-20260921-01`, k025): the
chain ran end-to-end on the 47-target hESC eval subset with
`--pert-col target_gene` on real data, `--anchor-splits 5` bundle, and
per-variant `score --real-bundle` for 7 arms. `pert_col`/`target_gene`
naming on real data is resolved (scores computed, digests recorded).
Still open before full production-equivalence claims: anchor-bundle rule
parity vs the live competition bundle and DE-engine parity. Receipts:
`experiments/k025-eval2-gate/gate-20260921-01/`.

### Gate C — controlled baseline diagnosis — **DONE 2026-09-21**

`paired47-20260921-01` evaluated 32/47 paired targets (15 under-powered) on
the aligned axis with disjoint fit/eval cells. The diagnosis is specific:

- **Signature content is the bottleneck.** Borrowed K562 deltas reach
  roughly half the measured in-context transfer quality, and well below
  the observed split ceiling; borrowed almost never beats measured per
  target.
- **The generator is calibrated.** Transport null dispersion matches real
  controls; direct-moment arms under-disperse but are not the shipped path.
- **No cheap gate exists.** `cos(delta_k562, delta_hesc)` predicts borrowed
  success only weakly — a per-target transferability filter is falsified.
  (Exact diagnostic values: `experiments/_embargoed/diagnostic-numbers.md`.)
- Scope caveat: only 4/47 paired targets are in the 2026 panel; this
  measures the transfer problem class, not per-target submission calls.

Receipts: `experiments/k022-pipeline-audit/paired47-20260921-01/`.

### Gate D — conservative signature correction

Uniform levers are exhausted (delta_scale peaked at 1.7, kd_std at ~2.0,
per-context amplitude negative, transferability gate falsified). Remaining
signature-content options, in expected-value order:

- **Multi-source consensus ensemble** — the falsified test was "select the
  good K562 signature"; the untested variant is *denoising* by consensus
  across independent lineages (K562 + HCT116 + HEK293T + H1-2025 +
  CD4/immune). This is what the public rank-~82 MIT pipeline (`kaipengm2`,
  0.1546 at snapshot) does with a 2:1:1:2 weighted ensemble plus
  common-response centering and a promoter-neighbor prior. Highest expected
  value: targets the measured bottleneck, uses identified public corpora,
  runs CPU-only.
- **Common-response centering** — subtract the shared transcriptional
  reaction component before transport; cheap, orthogonal, part of the same
  proven pipeline.
- **Promoter-neighbor prior** — CRISPRi local effects from gencode
  distances; cheap additive signal independent of transferred signatures.
- **Learned transfer model (Track 2 retry)** — k014/k020 were negative with
  identified implementation confounds; the model class is not cleanly
  falsified but costs GPU spend. Defer until the CPU options are tried.

**Pass criterion:** improvement survives count generation, target-grouped or
context-held-out validation, and does not depend on a few targets.

**Gate D update (k025, 2026-09-22):** `consensus_w_ctr` is the first arm to
clear the pass criterion on the production-equivalent scorer — a real
positive avg_score margin over champion-equivalent through `cell-eval2`
on real data, not a proxy (exact values embargoed in
`experiments/_embargoed/`). The remaining open question is panel breadth:
Gate B covered the 47 paired hESC targets only.

### Gate E — submission

A submission needs a frozen artifact, the recorded k011 comparison, declared
expected component changes, and explicit approval. A favorable proxy cosine,
three-target result, or unverified scorer output is not sufficient.

**Gate E update (2026-09-22, EXECUTED):** `kytos-k026-consensus-w-ctr`
submitted — **score_avg +0.0670, rank 512/1086** — the first Gate-B-backed
submission and the **new champion by score** (+0.0074 over k011 +0.0596;
rank nominally dropped 486→512 because the leaderboard densified). Gate B
predicted the direction correctly; the local→official transfer calibration
is embargoed analysis (`experiments/_embargoed/`).
**cell-eval2 Gate B is now a validated directional promotion gate — the
first proxy whose sign survived to the leaderboard.** Component scores
were not displayed at capture; declared component regressions unconfirmed
on the leaderboard (details embargoed). Receipts:
`experiments/k026-consensus-w-ctr/` (leaderboard score is public;
Gate-B internals are embargoed).

**Gate E update (2026-09-22, EXECUTED):** `kytos-k027-consensus-dm`
submitted — **score_avg +0.1262, rank 308/1088, new champion** (+0.059
over k026). Same consensus deltas, generation via
`build_prediction_dual_moment` (parameters in
`tools/run_k027_dual_moment_submit.py`), selected by the second Gate B
sweep (`gate-20260922-02`). Receipts: `experiments/k027-consensus-dm/`;
sweep metrics and transfer analysis embargoed
(`experiments/_embargoed/`).

**Gate E update (2026-09-23, EXECUTED):** `kytos-k028-consensus-dm-pk12`
submitted — **score_avg +0.1239, rank 352/1115**. A wider-pooling
dual-moment variant built via `tools/modal_k028_dm_pk12_submit.py` did
not improve on k027; the generation-parameter sweep has plateaued and
k027 remains the champion. Detailed analysis embargoed
(`experiments/_embargoed/`).

## Paused work

- GPU training and new architectures remain paused pending Gates A–C.
- The archived MLP/GNN artifacts intentionally fail the strict consumer schema;
  reuse requires an audited conversion and code-revision provenance.
- Do not relabel old runs or change their saved scores. Add dated corrections
  beside their interpretation.
- Observatory work may continue independently because it does not depend on
  this validation bottleneck.

## If a gate fails

- **Gene axis unresolved:** inspect source and Atlas feature metadata; do not
  normalize labels silently.
- **Scorer not production-equivalent:** use only raw diagnostic comparisons and
  record the limitation; do not spend a submission slot.
- **Measured-effect diagnostics disagree with transport assumptions:** fix
  representation or generation before choosing a signature model.
- **A candidate correction wins on one proxy but damages production-equivalent
  metrics:** reject it rather than averaging conflicting evidence.

Top 100 remains the objective. The current plan is validation-first because a
larger model cannot compensate for an experiment whose axes, units, scorer, or
unchanged controls are wrong.

---

## Historical two-track plan (appendix only)

The sections below preserve the plan that led to the rented-GPU Track 2
experiment. Its scores remain observations; its causal conclusions and action
items are superseded by this file, `AGENTS.md`, and `experiments/README.md`.

## Historical scoreboard snapshot (984+ entries, dated)

| | us (best) | top 200 | top 100 | #1 |
|---|---:|---:|---:|---:|
| overall | +0.060 | +0.134 | +0.158 | +0.292 |
| pds | 0.339 | ~0.52 | 0.699 | 0.830 |
| nmae | -0.076 | ~+0.13 | +0.145 | +0.220 |
| fid | -0.006 | ~-0.003 | -0.019 | +0.085 |

`pds` (perturbation discrimination) and `nmae` (DE log-FC accuracy) were the
gating metrics in this historical plan. The statement that `fid` was solved
and that the remaining gap was cleanly signature-bound is superseded; `fid`
is DE direction fidelity, not a covariance diagnostic.

## Historical Track 1 — top-200 Modal plan

Goal: ~+0.13 overall. Stays on the existing Modal pipeline (64 GiB CPU
Functions, `kytos-vcc` Volume, `submit_from_volume` flow). Ordered by
expected value per engineering hour:

1. ~~Bracket delta_scale~~ — **done 2026-09-18**: x1.3 +0.0559 →
   x1.7 **+0.0596** (champion) → x2.0 +0.0566. Optimum ~1.7; `pds`/`fid`
   keep improving with scale but `nmae` cost now dominates
   (+0.004 → -0.023 → -0.076 → -0.125). The then-current reading was that
   the scalar magnitude axis was exhausted — remaining levers appeared to be
   signature content, not amplitude.
2. ~~Learned Layer A — paired-signature transfer~~ — **LOO done
   2026-09-17** (`experiments/k012-transfer-loo/`): raw K562→hESC
   transfer cosine was low; no transfer class cleared the +0.05 acceptance
   bar (a fitted global scalar compresses strongly; a low-rank map
   recovered sign structure better than raw — coarse pathway structure
   transfers, fine detail doesn't; exact values embargoed:
   `experiments/_embargoed/diagnostic-numbers.md`). Naive
   paired transfer does not ship.
3. **Lineage-matched corpora** — lineage score done 2026-09-18
   (`experiments/k012-lineage-score/`): on discriminative genes, **A is
   clearly Jurkat-like**, B weakly RPE1-leaning, C unresolved (exact
   scores embargoed).
   **But** the Nadig Jurkat essential screen covers **0/300 panel
   targets** — essential screens can't supply panel deltas directly.
   Two live options: (a) the 4-lineage × 2,393-target essential set
   (K562/RPE1/Jurkat/HepG2) as a *transfer-learning training set* — learn
   inter-lineage delta maps, apply to K562 GWPS panel deltas;
   (b) non-essential corpora with panel overlap (check GWPS RPE1 arm's
   panel coverage — it shares K562's 9.8k-target design, so likely
   covers ~270 targets for context B).
4. **Residual covariance (Layer B)** — pooled/target residual covariance
   from Atlas perturbed cells. Stacks with any of the above.

Compute: all of 1–4 run on Modal CPU (paired-transfer fitting is a small
matrix problem; corpus swaps reuse the existing builder). Estimated
ceiling for this track: plausibly +0.10–0.14 — i.e., top 200 is
reachable, top 100 probably is not.

## Historical Track 2 — top-100 rented-GPU plan (paused after implementation-specific negatives)

*(Ran to completion below: k020 raw GNN −0.114, k020b norm-matched −0.098,
with `pds` not improving. Source review later found implementation confounds,
so this is not a class-wide falsification of transfer models. Nebius deleted.
Kept as the record of what was tried.)*

Goal: ~+0.16 overall. Requires a genuinely **trained perturbation model** —
the pds=0.70 tier is almost certainly occupied by GEARS-class or
foundation-model fine-tunes, not lookup+transfer.

Candidate approaches (evaluate before committing):

- **GEARS-class GNN** trained on Replogle K562 + RPE1 GWPS (~9.8k targets)
  + 2025 Atlas; predict held-out-target deltas conditioned on context
  basal expression.
- **scFoundation/scGPT/scBERT fine-tune** on the same corpora — heavier,
  needs the pretrained weights and careful eval hygiene.
- **Conditional VAE / MLP residual model** — simplest trained baseline:
  predict delta from (target embedding, context basal profile); less
  glamorous but honest and fast to iterate.

Platform: **Nebius cloud** (user-confirmed access, 2026-09-17) — single
GPU VM is plenty: L40S 48 GB or A100 80 GB covers GEARS-class training;
H100 if we go the scGPT fine-tune route. Persistent disk for checkpoints
+ SSH for interactive iteration across hours-days — the two things Modal
Functions don't give us (and preemption risk we just hit on builds).
Modal remains the build/submit path regardless of where the model trains.
Provisioning + data-layout spec: `docs/track2-nebius-setup.md`.

Guardrails (same as always): tune on held-out targets/contexts in-corpus,
never on leaderboard feedback; ≤2 submissions/day; record negative
results.

## Historical sequencing (not active)

- **Done**: x2.0 submitted + scored (2026-09-18); scale bracketed at ~1.7.
- **Done (negative)**: Track 1 item 3(b) — the RPE1 GWPS panel-coverage check
  is answered by `experiments/k013-lineage-ratios/report.json`: **no RPE1 GWPS
  arm exists** (only K562 has a genome-wide arm; rpe1/jurkat/hepg2 public files
  are the 2,393-target essential screen, overlapping **0/300** panel targets).
  The specific context-B lineage-swap variant failed that coverage check.
- **Done (negative)**: k014 conditional MLP baseline (2026-09-18). Held-out
  cosine was well below the raw-transplant identity baseline — worse than
  doing nothing (exact values embargoed). Root cause recorded at
  the time: only 47 paired examples; no cross-context signal to learn. See
  `docs/track2-nebius-setup.md` §8 for full details.
- **Then-current**: 4-lineage essential-screen transfer learning (item 3a) —
  richer paired data (2,393 targets × 4 contexts) than the 47-pair
  K562/hESC set that failed LOO. Run ID: k015 (k014 is reserved for
  Track-2 trained-model submissions).
- **Then-next (Track 2)**: GEARS-style GNN on Nebius. The conditional MLP
  failure motivated graph structure for generalization. See §9 below.
- The old rule to keep spending daily slots on Track 1 is superseded by the
  Gate E submission requirements in the active strategy.

## 9. Track 2 revised plan (post-k014) — **EXECUTED, NEGATIVE (historical)**

*(The GEARS-style GNN below was built and trained on Nebius as k020/k020b and
both regressed on the leaderboard with `pds` unchanged; scGPT fine-tune not
pursued. The VM-provisioning snippet is dead — Nebius torn down.)*

The conditional MLP baseline (k014-run-1) failed because it tried to learn
a context-transfer function from only 47 paired examples. The model needs
structural priors about gene-gene relationships to generalize.

### Priority order for Track 2 experiments:

1. **GEARS-style GNN** (highest expected value)
   - Architecture: gene-node embeddings + GNN message passing on STRING
     interaction graph → predict delta vector for target gene.
   - Training data: 9,869 Replogle K562 targets (pseudobulk deltas) as
     supervised signal. The graph structure enables generalization to the
     28 uncovered panel targets.
   - Context conditioning: concatenate context basal vector (or learned
     context embedding) as a global conditioning signal.
   - Why this should work: GEARS (Roohani et al. 2022) showed that GNNs
     trained on perturbation data + gene interaction graphs can predict
     effects of unseen gene knockouts. Our setting is analogous.
   - Key difference from k014: the graph provides inductive bias for
     unseen targets; k014 had no mechanism to generalize beyond memorization.

2. **scGPT / scFoundation fine-tune** (if GEARS plateaus)
   - Pretrained on millions of single-cell transcriptomes; already encodes
     gene-gene relationships.
   - Fine-tune on Atlas perturbation data (per-cell, not pseudobulk).
   - Heavier setup (model download, GPU memory), but potentially much
     stronger representations.

3. **Ensemble / stacking** (combine best Track 1 + Track 2)
   - Use k011 priors as base, add model-predicted deltas as correction.
   - Learn per-target or per-gene weights on held-out data.
   - Can be done on Modal (no GPU needed).

### VM provisioning quick-reference

```bash
# Re-create instance (after deletion to save cost)
# IDs retrieved live from the Nebius CLI/console — not recorded in this repo
# (removed 2026-09-23). Restrict the SSH security group to your current IP,
# not 0.0.0.0/0.
nebius compute instance create \
  --parent-id <project-id> \
  --name kytos-track2-gpu \
  --resources-platform gpu-l40s-a \
  --resources-preset 1gpu-16vcpu-64gb \
  --boot-disk-attach-mode read_write \
  --boot-disk-managed-disk-name kytos-track2-disk \
  --boot-disk-managed-disk-source-image-id <image-id> \
  --boot-disk-managed-disk-size-gibibytes 500 \
  --boot-disk-managed-disk-type network_ssd \
  --network-interfaces '[{"name":"eth0","subnet_id":"<subnet-id>","ip_address":{},"public_ip_address":{},"security_groups":[{"id":"<default-sg-id>"},{"id":"<kytos-ssh-sg-id>"}]}]' \
  --cloud-init-user-data "$(cat <<'EOF'
#cloud-config
users:
  - name: ubuntu
    ssh_authorized_keys:
      - ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIEsq2UpnLyOLm2rr0gf1pH2Qf8ykKZTK7Vq9bnZSLz2q
    sudo: ALL=(ALL) NOPASSWD:ALL
    shell: /bin/bash
EOF
)" \
  --async

# SSH (use ubuntu user, not root)
ssh -i ~/.ssh/id_ed25519 ubuntu@<IP>

# Data staging (from local, after modal volume get)
modal volume get kytos-vcc /paired-transfer/paired_transfer_train.npz /tmp/modal_transfer/
modal volume get kytos-vcc /paired-transfer/delta_matrix_src.npz /tmp/modal_transfer/
scp /tmp/modal_transfer/*.npz ubuntu@<IP>:/data/derived/

# Delete when done (saves ~$1/hr)
nebius compute instance delete --id <instance-id> --async
```

### Cost tracking

| Session | Duration | Approx cost |
|---------|----------|-------------|
| 2026-09-18 (k014-run-1) | ~15 min | ~$0.25 |

**Total Nebius spend so far: ~$0.25**

## 10. Resource audit (2026-09-18, post-leaderboard-API discovery)

Prompted by user question "are we using all the resources available to us?"
— audit of official + public resources, several previously unused.

### Newly exploited today

1. **Public leaderboard API** — `https://virtualcellchallenge.org/api/leaderboard`
   returns all 1,036 published entries with raw metrics AND normalized
   component scores (no auth required). Saved snapshot: `/tmp/vcc_leaderboard.json`.
   Findings:
   - `score_avg` is the plain arithmetic mean of six component scores:
     `score_pds, score_mse, score_nmae, score_fid, score_reach, score_jac`
     (verified exact on top 5 entries).
   - **Top-100 threshold today: 0.1685** (team "xxx yan", model
     "atlas-transfer v1.1"). Rank 100 component profile: pds 0.690,
     nmae 0.165, reach 0.119, mse 0.052, fid -0.015, jac 0.001.
     ⇒ In that snapshot, PDS appeared to be the dominant scored component;
     MSE near zero was common even at rank 100. This was a leaderboard
     reading, not proof of the causal mechanism.
   - The live leaderboard at that time showed only each team's **latest**
     submission. Our public position was therefore k013-ctx-scale (0.0312,
     rank ~554), NOT our best k011-ds-x1p7 (0.0596, ~rank 489).

2. **Official `vcc skill install`** — ships with vcc-cli; installed to
   `~/.claude/skills/vcc`. Confirms 2026 scorer requirements: raw integer
   counts (`--require-counts` is prep default), exactly 400 cells per
   perturbation, no control cells, 1e6 per-cell count cap, one in-flight
   submission per team.

3. **Arc 2025 wrap-up blog** (arcinstitute.org): winning approaches were
   hybrids. 3rd place (TransPert) is a *statistical cross-cell-line transfer*
   using pseudobulk summaries + Wilcoxon DE stats + similarity-aware
   aggregation + PDS-optimized global scaling — validates the k015 direction.
   2nd place used ESM-2 protein embeddings, residual delta prediction, and
   PerturbAtlas H1 data. PDS carried ~2x DES weight in 2025.

4. **Public top-100 competitor code** — `github.com/kaipengm2/Virtual-Cell-Challenge-2026`
   (rank 82 at snapshot time, score 0.1546, MIT license). Method:
   - Weighted ensemble of 4 sources: K562 GWPS, HCT116, HEK293T, H1-2025 (2:1:1:2)
   - CD4 T-cell Perturb-seq DE statistics as additive family-level signal
   - Common-response centering (subtract shared transcriptional reaction)
   - **Promoter-neighbor prior** for CRISPRi local effects (gencode distances)
   - Dual-moment integer count generation matching both per-cell mean CPM
     and pseudobulk profile, exact library-depth preservation
   - Amplitudes: 0.6 (log2fc space) / 0.3 (bulk-delta space) — much more
     conservative than our delta_scale=1.7

5. **2025 H1 training set** — `adata_Training.h5ad` (15.5 GB, 150 targets)
   is public and explicitly allowed ("use the H1 data released last year").
   We had only used the 2025 *validation* set (47 pairs). Training-set
   overlap with the 2026 panel is only 13/300 targets, so its value is for
   learning transfer maps (esp. context C / hESC-like), not direct deltas.
   URL in that repo's `sources.json`; also 2025 test set (11.9 GB) available.

6. **X-Atlas** (HF: `slaf-project/X-Atlas-Orion`, CC-BY-NC-SA-4.0) — large
   cross-tissue perturbation compendium referenced by the top-100 repo's
   prepare script. Candidate corpus for Track 2.

### Previously unused data sources now identified (from competitor repo)

| Source | Size | Use |
|---|---:|---|
| K562 GWPS single-cell raw (figshare 35775507) | 65.8 GB | per-cell variability, DE stats |
| CD4 T-cell Perturb-seq DE stats (Marson 2025, S3) | 16.8 GB | immune-lineage transfer signal |
| HCT116 + HEK293T perturbation statistics | via prepare.py | additional ensemble sources |
| 2025 H1 train/test h5ad | 15.5 + 11.9 GB | context-C transfer training/eval |

### k015 low-rank eval results (Modal job ap-uEt7lCW8KFzAvNAoA53JrK, 495 s)

Rank-128/256 low-rank maps improved held-out cosine over the identity
baseline on all three lineage pairs (K562→Jurkat / →RPE1 / →HepG2, ~2.3k
pairs each; rank-256 best). Exact values embargoed:
`experiments/_embargoed/diagnostic-numbers.md`.

Full-rank-256 refits persisted to `/kytos-vol/k015-essential-transfer/lowrank_models.npz`
(60 MB). Per-gene shrinkage remains worse than identity — drop it.

### Then-current revised priorities — **how each landed (2026-09-20)**

*(1) k015 rank-256 was still submitted (`kytos-k015-lowrank-r256`) and
scored −0.028 — negative, confirming the caution. (2) kaipengm2 dual-moment
generator already adopted; its ensemble sources are corpus-blocked. (3) H1
train/val used via k017/k018 — offline win did NOT transfer to leaderboard.
(4) count-generation discipline in place. (5) k021 is now classified as an
exploratory diagnostic with generator/effect-space mismatches, not a proven
offline gate. The then-current generator-dispersion hypothesis is superseded
by Gates A–C in the active strategy.)*

1. **Do not submit k015 rank-256 blindly.** Held-out cosine improved, but
   (a) 256 may overfit with ~1,900 train pairs, (b) the top-100 reference
   uses far smaller amplitudes and moment-matched counts, (c) our delta_scale
   1.7 was tuned for raw K562 deltas, not low-rank-transformed ones.
2. **Study/replicate the kaipengm2 pipeline** (MIT, CPU-only, ~10 min
   inference). It scored 0.1546 ≈ the then-current top-100 threshold. Highest
   expected value per hour then visible.
3. **Pull 2025 H1 training set on Modal** for context-C transfer training
   (150 pairs vs 47) and use the 2025 test set for honest offline eval.
4. **Adopt count-generation discipline**: promoter prior + dual-moment
   matching likely explains why top entries avoid the MSE collapse that
   killed k013.
5. Continue using leaderboard API snapshots for calibration; no submission
   until an offline gate shows improvement over k011 config.
