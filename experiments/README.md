# Kytos — experiments

Run outputs live here, one folder per run ID. See
[`docs/run-protocol.md`](../docs/run-protocol.md) for the run layout,
`meta.json`/`facts.json` schemas, and provenance rules.

The **Observatory** ([`docs/observatory.md`](../docs/observatory.md)) renders
each run as a public page from `facts.json` plus committed `visual/`,
`narrative/`, and `literature/` artifacts.

**Cleveland Clinic / GQAI** runs live under
[`experiments/cleveland/`](cleveland/) with `cNNN-*` IDs (see
[`docs/cleveland/`](../docs/cleveland/)). They do not use the Observatory
enrichment path.

## Registry rules

- Saved scores and artifacts are immutable observations. Interpretations may
  be corrected with dated notes; do not silently rewrite history.
- Separate **execution status** from **scientific outcome**. A blocked run is
  not a negative model result.
- Label proxy-only results as proxy-only. Legacy `cell-eval` metrics are not
  official 2026 scores.
- The leaderboard `fid` component is **DE direction fidelity**, not a
  Fréchet distance or direct covariance diagnostic.
- Entries written during the 2026 season may say "embargoed" in the
  time-of-writing sense. That embargo was lifted after the 2026-11-19 reveal,
  and `experiments/_embargoed/` is now tracked.
- The 2026 competition plan is closed; see
  [`docs/vcc-two-track-strategy.md`](../docs/vcc-two-track-strategy.md) for the
  history. The **active** programme is
  [`docs/vcc-2027-program.md`](../docs/vcc-2027-program.md) with its status board
  in [`docs/engine-v2-plan.md`](../docs/engine-v2-plan.md).
- A run whose **mechanism** is not public yet lives in `experiments/_private/`
  (gitignored) with a seal: the digest goes into the tracked `_seals.jsonl`, so
  "filed before the compute" stays provable without disclosure. See
  [`docs/publication-policy.md`](../docs/publication-policy.md). Unsealed private
  runs fail `tools/check_preregistered.py`.
- Cell-level numbers are only comparable through the per-context anchors in
  [`anchors/`](anchors/) (floor = `context_mean`, ceiling = split-half
  replicate). Rank on span, never on a raw metric, and never compare a mean
  across contexts whose live channels differ.

## Run registry

- `k001-mean-shift-baseline` — Observatory Milestone 0 demo (2026-08-22); probe data.
- `k002-vcc2025-validation-mean-shift` — first **real** legacy `cell-eval`
  0.8.2 run (2026-08-22): VCC 2025 validation (H1 hESC, 98,927 cells, 50
  targets), mean-shift floor. DE sig-genes recall zero against a clearly
  positive ceiling; `pearson_delta` undefined (constant prediction); audit
  clean. Scoring matrix subsampled (200 cells/pert + 3,000 controls, seed 0).
  Process notes: [`docs/k002-retro.md`](../docs/k002-retro.md).
- `k003-mean-shift-validation` — first **VCC 2026** submission (2026-09-05):
  360,000 cells, 300 targets × 3 contexts. Sparse top-300 control-gene
  mean-shift baseline. Overall `score_avg` **-0.948**, equal to the random
  floor. Proved the end-to-end submit pipeline.
- `k004-real-resampling-validation` — full-panel baseline on Modal
  (2026-09-10): real control-cell resampling. Overall **-0.304** (rank 765);
  `pds` near zero because predictions were not target-specific. Meta:
  [`k004-real-resampling-validation/meta.json`](k004-real-resampling-validation/meta.json).
- `k004-layer-a-b-validation` — first target-specific model on Modal
  (2026-09-11): `ContextConditionedTransfer` + `AdditiveTransportSampler`.
  Overall **-0.149** (rank 656), `pds` 0.0019. Meta:
  [`k004-layer-a-b-validation/meta.json`](k004-layer-a-b-validation/meta.json).
- `k005-atlas-prior-validation` — 2025 Atlas prior (2026-09-11): only 4/300
  targets overlapped 2025 validation. `vcc prep` passed; `.vcc` stored on
  Modal Volume, not submitted. Meta:
  [`k005-atlas-prior-validation/meta.json`](k005-atlas-prior-validation/meta.json).
- `k006-replogle-prior-validation` — Replogle K562 GWPS + Atlas prior
  (2026-09-11): real signatures for 272/300 targets. Overall **-0.021**
  (rank 534), `pds` 0.265, `nmae` -0.074. Meta:
  [`k006-replogle-prior-validation/meta.json`](k006-replogle-prior-validation/meta.json).
- `k007-neighbor-prior-validation` — STRING-neighbor imputation for 18 of 28
  fallback targets (2026-09-11). Overall **-0.0159** (rank 534), `nmae`
  +0.002, `pds` 0.269, `fid` -0.40. Meta:
  [`k007-neighbor-prior-validation/meta.json`](k007-neighbor-prior-validation/meta.json).
- `k008-kd-heterogeneity-validation` — heterogeneous knockdown,
  `eta ~ N(1, 0.4)` truncated at 0 (2026-09-12). Overall **-0.0113**
  (rank 549), `fid` -0.388, `nmae` +0.007, `pds` 0.272. Meta:
  [`k008-kd-heterogeneity-validation/meta.json`](k008-kd-heterogeneity-validation/meta.json).
- `k008-kd-s0p7-validation` — `kd_std=0.7` (2026-09-12): **+0.0007**
  (rank 519), first positive score. Meta:
  [`k008-kd-s0p7-validation/meta.json`](k008-kd-s0p7-validation/meta.json).
- `k008-kd-s1p0-validation` — `kd_std=1.0` (2026-09-13): **+0.0152**
  (rank 509). Meta:
  [`k008-kd-s1p0-validation/meta.json`](k008-kd-s1p0-validation/meta.json).
- `k008-kd-s1p3-validation` — `kd_std=1.3` (2026-09-13): **+0.0291**
  (rank 490). Meta:
  [`k008-kd-s1p3-validation/meta.json`](k008-kd-s1p3-validation/meta.json).
- `k008-kd-s1p7-validation` — `kd_std=1.7` (2026-09-14): **+0.0429**
  (rank 477). Meta:
  [`k008-kd-s1p7-validation/meta.json`](k008-kd-s1p7-validation/meta.json).
- `k008-kd-s2p0-validation` — `kd_std=2.0` (2026-09-14): **+0.0511**
  (rank 462). Meta:
  [`k008-kd-s2p0-validation/meta.json`](k008-kd-s2p0-validation/meta.json).
- `k009-gamma-kd-s1p4-validation` — gamma `kd_std=1.4` (2026-09-15):
  **-0.0011** (rank 565), `nmae` +0.020 but `pds`/`fid` regressed. Meta:
  [`k009-gamma-kd-s1p4-validation/meta.json`](k009-gamma-kd-s1p4-validation/meta.json).
- `k009-gamma-kd-s2p0-validation` — gamma `kd_std=2.0` (2026-09-15):
  **+0.0075** (rank 544), `nmae` +0.022. Meta:
  [`k009-gamma-kd-s2p0-validation/meta.json`](k009-gamma-kd-s2p0-validation/meta.json).
- `k010-mean-corrected-kd-s2p0-validation` — mean-corrected trunc-normal
  `kd_std=2.0` (2026-09-16): **+0.0090** (rank 565). Meta:
  [`k010-mean-corrected-kd-s2p0-validation/meta.json`](k010-mean-corrected-kd-s2p0-validation/meta.json).
- `k010-mean-corrected-kd-s4p0-validation` — `kd_std=4.0` (2026-09-16):
  **+0.0122** (rank 564). Meta:
  [`k010-mean-corrected-kd-s4p0-validation/meta.json`](k010-mean-corrected-kd-s4p0-validation/meta.json).
- `k011-delta-scale-x1p3-validation` — `delta_scale=1.3` (2026-09-17):
  **+0.0559** (rank 502). Meta:
  [`k011-delta-scale-x1p3-validation/meta.json`](k011-delta-scale-x1p3-validation/meta.json).
- `k011-delta-scale-x1p7-validation` — `delta_scale=1.7` (2026-09-17):
  **+0.0596** (rank 486); champion until superseded by k027 (2026-09-22).
  `pds` 0.339, `fid`
  -0.006, `nmae` -0.076, `reach` 0.104. Frozen comparison control. Meta:
  [`k011-delta-scale-x1p7-validation/meta.json`](k011-delta-scale-x1p7-validation/meta.json).
- `k011-delta-scale-x2p0-validation` — `delta_scale=2.0` (2026-09-18):
  **+0.0566** (rank 515). Meta:
  [`k011-delta-scale-x2p0-validation/meta.json`](k011-delta-scale-x2p0-validation/meta.json).
- `k012-lineage-score` — context identity screen (2026-09-17): A clearly
  Jurkat-like, B weakly RPE1-leaning, C unresolved/hESC-leaning (exact
  scores embargoed: `_embargoed/diagnostic-numbers.md`)
  on top-2000 discriminative genes. Proxy evidence only; lineage labels are
  not established identities. Report:
  [`k012-lineage-score/lineage_report.json`](k012-lineage-score/lineage_report.json).
- `k012-transfer-loo` — paired-signature LOO eval (2026-09-17): five transfer
  classes on 47 K562/hESC pairs. Raw transfer cosine was low (exact value
  embargoed); no class cleared the +0.05 acceptance bar. Proxy-only negative. Reports:
  [`k012-transfer-loo/loo_report.json`](k012-transfer-loo/loo_report.json),
  [`k012-transfer-loo/facts.json`](k012-transfer-loo/facts.json).
- `k013-lineage-ratios` — magnitude-ratio measurement (2026-09-18): RPE1
  1.57, Jurkat 1.01, hESC ~0.44 on shared essential targets. Essential
  screens overlap 0/300 panel targets; public K562 is the only genome-wide
  arm identified in that audit. Report:
  [`k013-lineage-ratios/report.json`](k013-lineage-ratios/report.json).
- `k013-context-scale-validation` — per-context `delta_scale` {A:1.7,
  B:2.65, C:0.75} (2026-09-18): **+0.0312** (rank 560), regression vs
  uniform ×1.7. Meta:
  [`k013-context-scale-validation/meta.json`](k013-context-scale-validation/meta.json).
- `k014-conditional-mlp` — Track-2 conditional MLP (2026-09-18), **execution
  completed; not submitted**. Held-out cosine well below the identity
  baseline; magnitude collapsed (exact values embargoed:
  `_embargoed/diagnostic-numbers.md`). Implementation-specific negative; it does not falsify
  all learned transfer. Record: [`docs/track2-nebius-setup.md`](../docs/track2-nebius-setup.md).
- `k015-lowrank-r256` — essential-screen low-rank transfer submission
  (2026-09-19): **-0.02797** (rank 683). Essential-screen data had 0/300
  overlap with the actual 2026 target panel; negative for this implementation,
  not a clean test of all transfer. Result:
  [`k015-essential-transfer/leaderboard_result.json`](k015-essential-transfer/leaderboard_result.json).
- `k016` — **unused/skipped**. The historical GEARS plan reserved this ID for a
  GNN experiment, but the executed GNN submissions were recorded as k020/k020b;
  there is no k016 artifact or result.
- `k017-h1-eval` / `k017-offline-cell-eval` — H1 transfer and dual-moment
  count evaluation (2026-09-19), **proxy-only**. Offline improvements did not
  predict the k018 leaderboard result. Reports:
  [`k017-h1-eval/h1_transfer_eval.json`](k017-h1-eval/h1_transfer_eval.json),
  [`k017-h1-eval/h1_transfer_sweep.json`](k017-h1-eval/h1_transfer_sweep.json),
  [`k017-offline-cell-eval/full_minimal/summary.json`](k017-offline-cell-eval/full_minimal/summary.json).
- `k018-h1-dualmoment` — H1 rank-64 transfer + dual-moment counts for context
  C only (2026-09-19): **+0.04239** (rank 546), regression vs k011. Evidence
  of proxy-to-leaderboard mismatch, not proof that H1 transfer is useless.
  Result:
  [`k018-h1-dualmoment/leaderboard_result.json`](k018-h1-dualmoment/leaderboard_result.json).
- `k019-crosslineage` — OOD-proxy transfer eval (2026-09-19), **proxy-only**
  and confounded as a deployment test: targets were selected using true
  destination responses, and the split did not represent the real 2026 panel.
  Findings remain useful diagnostics but are not a submission gate. Reports:
  [`k019-crosslineage/findings.md`](k019-crosslineage/findings.md),
  [`k019-crosslineage/ood_proxy_report.json`](k019-crosslineage/ood_proxy_report.json).
- `k020-gnn-crosslineage` — GEARS-style GNN submission (2026-09-20):
  **-0.114** (rank 811). `pds_cosine` 0.528. Implementation-specific
  negative; source review found baseline-preservation, inference-graph,
  missing-target, and output-axis confounds. Reports:
  [`k020-gnn-crosslineage/gnn_eval.json`](k020-gnn-crosslineage/gnn_eval.json),
  [`k020-gnn-crosslineage/gnn_meta.json`](k020-gnn-crosslineage/gnn_meta.json).
- `k020b-gnn-norm-match` — norm-matched GNN submission (2026-09-20):
  **-0.098** (rank 802). Magnitude damage decreased but `pds_cosine` did not
  improve (0.521 reported). Same confound caveats as k020; paused for
  spending, not a class-wide falsification.
- `k021-ceiling` — exploratory ceiling/attribution diagnostic (2026-09-20),
  **not an official score**. Used dual-moment generation rather than the
  champion sampler and mixed mean-single-cell-log effects with a bulk-log
  generator interpretation. Its signature/modeling fractions are exploratory,
  not causal. Summary:
  [`k021-ceiling/summary.json`](k021-ceiling/summary.json).
- `k022-pipeline-audit` — diagnostics-only pipeline audit (2026-09-20):
  disjoint fit/evaluation cells, champion-path transport, direct cell/bulk
  moments, null arms, manifests, and hashes. Synthetic smoke passed:
  [`k022-pipeline-audit/smoke/summary.json`](k022-pipeline-audit/smoke/summary.json).
  Real pilot `pilot-20260920-01` **stopped safely at preflight** because three
  Atlas labels were absent from the source axis (`HSPA14-1`, `TBCE-1`,
  `TMSB15B-1`); no predictions or official scores were produced. Receipts:
  [`pilot-20260920-01/preflight.json`](k022-pipeline-audit/pilot-20260920-01/preflight.json),
  [`pilot-20260920-01/execution.json`](k022-pipeline-audit/pilot-20260920-01/execution.json).
  The metadata-only axis audit (`axis-20260921-01`) proved the three labels
  are `make_unique` duplicate-symbol artifacts with no stable IDs and
  expression profiles distinct from their base symbols — suffix mapping
  would fabricate effects, so they are dropped from the diagnostic axis
  under an explicit `--allow-axis-drop` flag and recorded in each run
  manifest:
  [`axis-20260921-01/axis_report.json`](k022-pipeline-audit/axis-20260921-01/axis_report.json).
  `pilot-20260921-01` exercised that path end to end and failed inside the
  diagnostic on a backed-AnnData view-of-a-view defect (fixed; receipt:
  [`pilot-20260921-01/execution.json`](k022-pipeline-audit/pilot-20260921-01/execution.json)).
  `pilot-20260921-02` then **completed** the 3-target diagnostic
  (ACLY/ANXA6/ARPC2, 400 cells + 1600/1600 controls) on the aligned
  18,077-label axis. Proxy findings: transport null is calibrated on
  controls; measured-delta transport preserves
  direction moderately; borrowed K562 signatures are
  strongly target-dependent; direct-moment arms
  under-disperse (exact values embargoed:
  `_embargoed/diagnostic-numbers.md`). Diagnostics only — not a
  six-metric leaderboard surrogate:
  [`pilot-20260921-02/summary.json`](k022-pipeline-audit/pilot-20260921-02/summary.json),
  [`pilot-20260921-02/execution.json`](k022-pipeline-audit/pilot-20260921-02/execution.json).
  The full paired-panel run `paired47-20260921-01` evaluated 32/47 paired
  targets (15 dropped for <800 cells). Findings: borrowed K562 deltas
  reach roughly half of measured in-context transfer —
  signature content is the quantified bottleneck — and a precomputable
  transferability gate is **falsified**: `cos(delta_k562, delta_hesc)`
  predicts borrowed-signature success only weakly (exact values embargoed:
  `_embargoed/diagnostic-numbers.md`). Uniform levers and gate-based
  selection are exhausted;
  remaining routes are context-matched signatures or a learned transfer
  model. Receipts:
  [`paired47-20260921-01/summary.json`](k022-pipeline-audit/paired47-20260921-01/summary.json),
  [`paired47-20260921-01/execution.json`](k022-pipeline-audit/paired47-20260921-01/execution.json).
  Scorer contract:
  [`k022-pipeline-audit/scorer_contract.json`](k022-pipeline-audit/scorer_contract.json);
  pinned `cell-eval2` 0.16.0 smoke report:
  [`k022-pipeline-audit/eval2_contract_smoke.json`](k022-pipeline-audit/eval2_contract_smoke.json).
- `k023-source-coverage` — metadata-only coverage audit (2026-09-21):
  X-Atlas HCT116 and HEK293T each cover **300/300** panel targets
  (genome-wide, ≥140 median cells/pert), CD4 Marson-2025 covers **291/300**
  (251 with quality-pass rows), H1-2025 train overlaps **13/300**. The 0/300
  essential-screen blocker does not apply — a 4-lineage consensus ensemble
  is data-feasible. Report:
  [`k023-source-coverage/coverage_report.json`](k023-source-coverage/coverage_report.json).
- `k025-eval2-gate` — production-equivalent `cell-eval2` 0.16.0 evaluation
  harness (`tools/modal_k025_eval2_gate.py`): prediction generation →
  `run` → `baseline` → `prep-real-bundle` → `score --real-bundle`, 47
  paired hESC targets, 400 cells/pert. **All metric outputs embargoed
  until Oct 22** — receipts in `experiments/_embargoed/k025-eval2-gate/`
  (local-only, gitignored).
- `k026-consensus-w-ctr` — submitted 2026-09-22: consensus deltas through
  the k011 transport generator. Official **+0.0670**, rank 512/1086.
  Receipts: [`k026-consensus-w-ctr/`](k026-consensus-w-ctr/).
- `k027-consensus-dm` — submitted 2026-09-22: same consensus deltas
  through `build_prediction_dual_moment`. Official **+0.1262**, rank
  308/1088 — **champion**. Receipts: [`k027-consensus-dm/`](k027-consensus-dm/).
- `k028-consensus-dm-pk12` — submitted 2026-09-23: same deltas,
  pool_k=12. Official **+0.1239** — regression; pk12 did not transfer.
- `k029-consensus-eb2-dm-pk12` — submitted 2026-09-23 (entry
  `qI6vc1sBVpE4P1llPfhu`): eb2 agreement-shrunk deltas + dual-moment.
  Official **+0.1115**, rank 416/1129 — regression.
- `k030-consensus-meanj-dm` — submitted 2026-09-24 (entry
  `A1N2nYKZ07jKewReEUMp`): uniform 5-source consensus mean adding
  Jurkat stim CRISPRi deltas, champion generator config. Official
  **+0.1088**, rank ~435 — regression. k027 remains champion.
  Receipts: [`k030-consensus-meanj-dm/`](k030-consensus-meanj-dm/).
- `k031-jurkat-extract` — data run 2026-09-22, **no submission**.
  `tools/modal_k031_jurkat_extract.py` extracted Jurkat CRISPRi deltas
  (GSE249595) that fed the k030 consensus mean. Internals embargoed.
- `k032-replogle-reliability` — data run 2026-09-25, **no submission**.
  `tools/modal_k032_replogle_reliability.py` established access to the
  figshare genome-wide Perturb-seq K562 bundle and ranked per-target
  signature reliability — the input screen for what to train on in k033.
  Exact reliability tables embargoed.
- `k033-state-st` — **COMPLETE 2026-09-28, negative gate result (no
  submission).** Trained signature source: Arc State ST model on the Replogle
  GWPS K562 bundle (272/300 panel coverage), `tools/modal_k033_state_{probe,train}.py`,
  Modal GPU, server-side chained stages (`prepare → fix → recompress →
  train → infer`) on the `kytos-vcc` Volume. Trained to 40k steps, emitted
  HVG-space log1p deltas, norm-calibrated (`tools/modal_k033_delta_calibrate.py`)
  and scored through Gate B round 10 (`gate-20260928-01`): all three ST arms
  (ST-only / ST-raw / ST×consensus-blend) lost to the `dm_ref` drift control —
  the learned signature did not recover per-target direction as well as the
  transplanted consensus mean. No slot spent; k027 remains champion. Loss
  curves, step rates and arm metrics embargoed. Receipts:
  [`k033-state-st/`](k033-state-st/).
- `k034-nctr-dm` — submitted 2026-09-28: champion generator + **uncentered**
  `consensus_w` deltas (single-variable ablation). Official **+0.1178**, rank
  ~455 — regression; common-response centering is load-bearing, so the blind
  Oct-22 ship is the centered k027 recipe. Receipts:
  [`k034-nctr-dm/`](k034-nctr-dm/).
- `k035-ctragr-dm` — submitted 2026-09-30 (entry `xRk8Zk4MWHjQ7V6UJaX5`):
  centered consensus + per-gene cross-source agreement gate (0.30/0.70),
  champion generator otherwise unchanged. Official **+0.1242**, rank ~449 —
  statistical tie. **Dated correction (2026-10-03, from `k037-k027-rescore`):
  the original "all pre-declared predictions confirmed / reach record high"
  reading was against a baseline that had never been captured.** With the
  champion's real components known, the gate is a component reshuffle — it
  raises pds and lowers reach, nmae, mse and fid. Interpretation in
  `_embargoed/k035-ctragr-predeclared.md` + `_embargoed/k037-...-predeclared.md`.
  Receipts: [`k035-ctragr-dm/`](k035-ctragr-dm/).
- `k036-xatlas-samplestats` — **tool only, no run** (2026-09-30).
  `tools/modal_k036_xatlas_samplestats.py` extracts per-sample delta
  statistics from the X-Atlas Orion hct116/hek293t lines so within-source
  sample agreement can replace the 5-source gate term; the ~315 GB shard cost
  is queued behind an Atlas-batch oracle check.
- `k037-k027-rescore` — submitted 2026-10-03 (entry `olPYV6UW8ytPw4i5AXSs`):
  **byte-identical re-score of the champion** (its original packaged `.vcc`
  from 2026-09-22, resubmitted under a distinct model name). Official
  **+0.12617** vs the recorded +0.1262 → scorer/panel stable across 11 days;
  this run supplies k027's never-captured six components, which are now the
  canonical per-component baseline. k027 remains champion. Receipts:
  [`k037-k027-rescore/`](k037-k027-rescore/).
- `k038-ctragr-tight-rmass-dm` — submitted 2026-10-03 (entry
  `b8ellZcFjWy58mJkVl31`): recipe probe — gate constants 0.30/0.70 → 0.40/0.80
  **and** the per-target row-norm mass restore, champion generator unchanged.
  Official **+0.12544**, rank 489/1299 — a second statistical tie with k027.
  Best pds (0.6136) / nmae (0.0903) / jac (0.00121) recorded, lowest reach
  (0.0541). Together with k035 and k037 this establishes the pds↔reach trade as
  the reason the gate axis has not moved the score since September: **the
  agreement-gate/constants axis is closed.** Both falsifiable declarations
  failed, in opposite directions. Receipts:
  [`k038-ctragr-tight-rmass-dm/`](k038-ctragr-tight-rmass-dm/).
- `k040-sagr-dm` — submitted 2026-10-12 (entry `0CfRKgZPxSFzOh59fAXN`):
  **new best official +0.1286** (champion generator unchanged; delta source
  `consensus_w_ctr_sagr` — weighted consensus with per-gene sign-agreement
  shrinkage from the k036 X-Atlas per-sample vote stores). Pre-declared
  component predictions confirmed on direction (pds) with no component
  regression; gain is below the promotion margin but the sagr stats exist
  genome-wide, so this delta set is the Oct-22 ship recipe. Build:
  `tools/build_consensus_deltas_v3.py` + `tools/modal_k040_sagr_build.py`;
  submit: `tools/modal_k040_sagr_submit.py`. Receipts on the kytos-vcc
  volume under `k040-sagr-dm/`.
- `k041` / `k042` — no submissions: LOLO source-mixing oracle and
  dual-moment response-heterogeneity gate round both closed their axes
  without a slot (records in `docs/k041-…` and `AGENTS.md` §4; the 2026
  embargo was lifted after winners were announced).
- `k043-final-sagr-dm` — **official final VCC 2026 submission (2026-10-22,
  entry `Ov4qNbLHMb1dRRyqxDn8`)**: the k040 sagr recipe rebuilt on the final
  panel — contexts D/E/F, panel `vcc2026-test-1`, 300 targets of which
  171 were new vs validation. Final-panel `consensus_w_ctr_sagr` assembled
  from the genome-wide k034 extracts + k036 per-sample stats (only ANG
  uncovered union-wide); champion dual-moment generator unchanged;
  packaged + submitted with `vcc-cli==0.3.0`. Published hidden-test result:
  **overall +0.1380135889, rank 312/805** (winner +0.4399); component numbers
  are in [`k043-final-sagr-dm/final_result.json`](k043-final-sagr-dm/final_result.json)
  and the postmortem. Tool: `tools/modal_k043_final_sagr.py`. The same session
  audited the k039 public screens against the 171 new targets — the challenger
  path stays closed (the only meaningful-coverage hit is CRISPRa, not
  knockdown). Receipts: [`k043-final-sagr-dm/`](k043-final-sagr-dm/)
  (meta + coverage + manifests; `.vcc` on the volume).
- `k004-kaggle-smoke` — Kaggle free-tier smoke (2026-09-10): small subset
  resampling vs `ContextConditionedTransfer` + `AdditiveTransportSampler`.
  Scripts: [`notebooks/kaggle_k004_smoke.py`](../notebooks/kaggle_k004_smoke.py) /
  [`notebooks/kaggle_k004_smoke.ipynb`](../notebooks/kaggle_k004_smoke.ipynb);
  bundle: [`tools/kaggle_bundle.py`](../tools/kaggle_bundle.py).

## Engine v2 (post-challenge program)

- `k201-evidence-l0` — data run 2026-11-20, **no submission**: phase-0 L0
  evidence re-extraction per `docs/engine-v2-design.md`. Five stores on
  `kytos-vcc:/k201-evidence/` (hct116 18,293 + hek293t 18,311 +
  replogle-k562 9,866 + cd4 7,281 + h1 150 targets), each `stats.npz`
  (lfc/se/p/q/z/n_voting/kd_eff) + `manifest.json` with `lfc_kind`/
  `se_kind` provenance. Tools: `tools/modal_k201_evidence_l0.py`,
  `tools/modal_k201_validate.py`. Findings: k562 gem-group Welch is far
  more conservative than xatlas per-sample (median 6 vs ~1,900
  q<0.05 genes/target); cd4 has no publisher SE (derived `se=|lfc/z|`).
- `k202-evidence-harvest` — data run 2026-11-20, **no submission**:
  corpus inventory (`docs/evidence-corpus-inventory.md`) +
  manifest-driven harvester (`tools/modal_k202_harvest.py`, shared lib
  `tools/evidence_l0.py`, probe `tools/modal_k202_peek.py`). The k203
  wave landed 9 phase-1 stores under the same schema (K562 GWPS bulk
  9,867 + K562 ess bulk 2,058 + RPE1 sc 2,393 + RPE1 bulk 2,394 +
  nadig24 jurkat/hepg2 + 3 scPerturb arms), with ~14 more spawned.
  Access findings: scPertEval GCS is requester-pays; scPerturb lives
  open on Zenodo 10044268 (raw counts → log1p-sc parity); Altos
  `primeflow-vcc-datasets` HF mirror covers the blocked arms plus
  McFaline GxE (U-87MG), Feng iPSC, Jiang pathway.
- `k204-meta-analysis` — data run 2026-11-21, **no submission**: L1
  precision-weighted meta-analysis over the L0 corpus
  (`tools/modal_k204_meta.py`). 23 KD stores pooled →
  `k204-meta/h204-20261121-03` (18,836/18,853 union targets covered;
  self-KD z_hat negative for 94.3% of measured targets). z is the
  cross-assay unit; LFC pooled only within `lfc_kind`. Run -01
  superseded: OE arms (datlinger17, norman19) had slipped past the
  assay filter — tokenized exclusion fixed and flagged. Run -03 folds
  in tian19 (aggregate identical — targets already covered).
- `k205-deset` — data run 2026-11-21, **no submission**: L2 DE-set
  predictor + calibrated effects (`tools/modal_k205_deset.py`), design
  doc §5. LOSO protocol: for each label store (hct116, hek293t, k562)
  an L1 is rebuilt without it so features can't leak its labels;
  HistGradientBoostingClassifier trained on 39.2M target×gene rows.
  Held-out AUROC 0.796 / AUPRC 0.597 / Brier 0.157. Audit count-curve
  picks operating threshold 0.64 → covered-target median DE count 29,
  inside the measured 22–44 band (gate met on the median criterion;
  per-target spread is wide — flagged). `lfc_cal` = per-target EB
  shrinkage (median ratio 0.51, 93.2% finite) — **retired 2026-11-24:
  k206 measured it as a regression; see below.** Label-regime mismatch
  flagged: xatlas calls ~1.8k genes/target DE, k562 ~6 — the 22–44
  band is the eval regime, not the label regime.

- `k206-l3-swap` — **measurement run 2026-11-24, no submission**: the L3
  interface (design §7) scored on held-out STATE targets in four masked
  contexts, 12 arms per context, with cell-eval 0.8.2's own metric code
  plus numpy DE precision/recall against measured q<0.05 sets
  (`tools/modal_k206_l3_swap.py`). Direction metric = median per-target
  Pearson vs the same context's measured deltas. **`lfc_hat × de_prob`
  wins in every context** (0.215 / 0.120 / 0.244 / 0.222 on
  k562 / rpe1 / jurkat / hepg2) over the L2 slice as shipped
  (0.100 / 0.059 / 0.156 / 0.142) and over the unshrunk consensus alone
  (0.151 / 0.099 / 0.206 / 0.187); top-30 DE precision moves with it
  (+0.11…+0.15 absolute). Two design claims fell: hard DE zeroing loses
  at every tested threshold (1–2 genes kept, cell-eval returns NaN,
  top-30 precision drops), and the EB `lfc_cal` shrinker gives back
  +0.040…+0.051 Pearson versus the `lfc_hat` it shrinks. First
  out-of-context `de_prob` AUROC: 0.613 / 0.669 / 0.738 / 0.726 vs 0.796
  in-distribution. Per-context measured DE regime is 69 / 522 / 113 / 183
  genes per target at q<0.05 — the 22–44 band is a pseudobulk artefact,
  not a target. Harness caveat: cell-eval's `discrimination_score_l1` is
  amplitude dependent in delta space, so it cannot compare arms at
  different scales. Receipts: `experiments/k206-l3-swap/`; k206b ships the interface below.

- `k206b-l3-store` — **build run 2026-11-24, no submission**: ships the
  interface k206 measured. `k205-deset/bmb-<ctx>-20261124` carries
  `effect = lfc_hat × de_prob` (dense, every gene kept) and
  `lfc_cal = α · effect`, α fitted on **visible** (non-held-out) targets of
  the same context: 0.0414 / 1.745 / 0.0205 / 0.0240 for
  k562 / rpe1 / jurkat / hepg2, cross-context default 0.0327
  (`tools/modal_k206b_l3_store.py`). Acceptance: store reconstruction is
  bit-identical to the L1×L2 product (max diff 0.0), α reproduces, shipped
  Pearson matches the k206 `hat_soft` arm to 1e-6 — all four contexts pass.
  Through the bundle path (`build_evidence --date 20261124` →
  `modal_bmb_devscore`): 0.154/0.098/0.200/0.175 → **0.212/0.118/0.240/0.215**
  median Pearson, with mae improving in every context. γ sweep on the weight
  exponent: linear (γ=1) wins 3/4, loses jurkat by 0.001 — no exponent to
  tune. Correction recorded: k206's α values were fitted on held-out rows, so
  its amplitudes were not shippable (its Pearson numbers are scale-invariant
  and stand); k206b's α is visible-fit. `discrimination_score_l1` reads ~0.50
  after α scaling because it is amplitude-dependent, not because the slice
  regressed. Receipts: `experiments/k206b-l3-store/`.

- `k207-cell-score` — **score run 2026-11-24 (k207/k207b), extended
  2026-11-26 (k207c)**: the first numbers that are not delta-space proxies.
  Pinned cell-eval2 `5e648335` + `pdex==0.3.0`, `vcc2026` preset, CPU DE
  backend, on real Replogle22 K562 essential cells (310,385 × 8,563; 968/968
  held-out STATE genes present). Generator unchanged
  (`src/kytos/models/dual_moment.py`, 400 cells/target), effect
  `s · lfc_hat [· de_prob]`. Two findings, in order:
  (1) the k206b α (0.0414, **delta-space** fit) is ~2 orders of magnitude too
  small in the count domain — the shipped slice runs nearly at control, which
  is why k207's "dense wins" reading was an amplitude artefact;
  (2) on **150 random** held-out targets `pds` is 0.842 (dense `s=2`) …
  **0.875** (`lfc_hat×de_prob`, `s=4`), i.e. the alphabetical 40-target
  sample that k207/k207b used was ~0.10 `pds` harder than the population, so
  those numbers were understatements rather than estimates. `w` beats `u` on
  `pds` (+0.022…+0.053) and `jaccard` (+0.028…+0.103) at every amplitude;
  `u` keeps `fid`/`reach` below `s=8`. Operating point: **`s ≈ 4` weighted**
  (fid 0.434, reach 0.294, jaccard 0.147, nmae 1.01, mse 0.0093). No single
  scalar serves all six — `jaccard` wants `s≈0.06`, `nmae` breaks above 4.
  Protocol miss recorded: k207c filed no numeric pre-declaration. Nothing
  quotes outside the repo until the rpe1 leg lands (`k207d`). Receipts:
  `experiments/k207-cell-score/` (`RESULTS.md`, `sweep-random/`).
- `k207d` (same run dir, 2026-11-26) — **second context, rpe1**, same 8 arms on
  150 random targets (`ReplogleWeissman2022_rpe1.h5ad`, 1061/1061 held-out
  genes). **α does not predict the count-domain amplitude**: rpe1's `pds` peak
  is at or below `s = 1` weighted (**0.892**; fid 0.071, reach 0.219, jac
  0.066, nmae 0.942, mse 0.0249) even though its δ-space α is 42× k562's, and
  its `mse` is 2–4× costlier at every amplitude. `w` beats `u` on `pds` here by
  **+0.065…+0.087**, 2–3× the k562 margin — k206's interface is the most
  replicated finding the engine has. Three of five filed predictions were
  falsified (including the α-scale inference); they were filed late, which is
  recorded in `PREDECLARED.md`. Receipts: `sweep-random-rpe1/`.
- `k207e` (2026-11-26) — **rpe1 low grid**, `s ∈ {0.25, 0.5, 1, 2}`: pds 0.8876
  / 0.8896 / **0.8919** / 0.8903, so the peak is interior at `s ≈ 1` weighted;
  dense pds is amplitude-flat (0.8275 → 0.8239), which makes the +0.060…+0.066
  `w` gap structural rather than a tuning artefact. Two byproducts: the
  generation path is **bit-deterministic** across containers (four arms re-run
  reproduced pds to every printed digit), and **rpe1's mse ≈ 0.024 floor is not
  amplitude** (k562 moves 0.0055 → 0.0239 over the same range) — that context
  has a baseline/dispersion mismatch worth its own run. Receipts:
  `sweep-random-rpe1-low/`.

- `k208-norman-lpo` — **2026-11-26, no submission**: the Norman combo
  `r ≈ 0.93` is not leakage, it is a shared response. Leave-partner-out (test
  combos' partners excluded from every training combo, 5 seeds, 127 combos over
  70 genes) leaves additive at **0.9396** — the same as a random holdout
  (0.9329) — while the interaction term contributes **+0.0048** at best and is
  **bit-identically additive** once partners are unseen (`max |diff| = 0.0`).
  The number that matters is the null: the training **mean delta** predicts
  every held-out combo at **0.871**, one partner alone 0.851, a shuffled
  partner 0.813. Additive is therefore worth **+0.069 over its own null**, the
  interaction flavour is worth nothing, and the published 0.598 row is not on
  this axis. Rule adopted: **no delta-space Pearson ships without its mean-delta
  null**; the BMB bundle numbers (0.212/0.118/0.240/0.215) are unanchored until
  k208b. Receipts: `experiments/k208-norman-lpo/`.

- `bmb-visible-eval` — **2026-11-25 harness output, partially invalidated
  2026-12-15**: the visible-target harness mistakenly interpreted the evidence
  `alpha` as a `de_prob` exponent. In the packaged k206b evidence it is a scalar
  amplitude in `alpha · lfc_hat · de_prob` (verified in the remote hepg2 slice:
  `alpha = 0.023964829742908478`). The tool is corrected, but the run has not
  been repeated. Treat `lfc_hat` and the cohort-design analysis as usable;
  do not quote the 2026-11-25 `delta` arm or its transfer-ratio conclusions.
  Artifacts: `experiments/bmb-visible-eval/`; current status:
  `docs/biomodelbench.md`.

- `k211-de-concentration` — **2026-11-26, no submission**: the DE family is not
  a shaping problem. At fixed amplitude (k562, s=4, 150 random targets), the
  evidence exponent γ and a mass-preserving top-K reproduce the k038 frontier
  and nothing more: γ2 buys jaccard +0.028 for fid −0.148, K200/K50 lose
  jaccard outright. Read from the pinned scorer's `docs/metrics.md`, `fid` is a
  correct-sign **yield** over `max(|pred|, N_conf)` and `reach` is the deepest
  `p_adj` prefix whose running directional purity holds ≥ 0.9 — so both are
  won on the **sign of the ranking's head**, which magnitude redistribution
  cannot move. Receipts: `experiments/k211-de-concentration/`.
- `k212-de-sign-gate` — **2026-11-26, no submission**: gating on cross-source
  **sign unanimity** plus a 300-gene cut posts **`fid` 0.5168**, the best
  DE-direction number this project has (+0.083 over base 0.4337), as an
  interaction — unanimity alone (0.4254) or the cut alone (0.3930) does
  nothing. Cost: `nmae` 1.90, `mse` 0.031, `jaccard` 0.066, `reach` −0.018.
  Two data-contract bugs fixed en route: votes count *sources* while `n_voting`
  sums *samples*; and uncovered genes are NaN, not zero. Not quotable until
  k213 anchors the metrics to the operator's `context_mean` floor. Receipts:
  `experiments/k212-de-sign-gate/`.

- `k213-cell-anchors` — **2026-11-26, no submission**: the `context_mean` floor
  on the same 150 targets shows **two live channels, not six**. `pds` 0.875 vs
  floor 0.526; `fid` 0.434/0.517 vs a hard floor of **0.0**; `reach` 0.294 vs
  0.086. `jaccard` sits **at** the floor (0.14712 vs 0.14667), `nmae` at
  no-skill (1.012 vs 1.003), and `mse` **below** it (0.0093 vs 0.0060). That
  inverts k212: `a90k300` trades three floor-level components for +0.083 `fid`,
  which is a gain rather than a swap — subject to k214's scaled-span arithmetic.
  Receipts: `experiments/k213-cell-anchors/`.

- `k214-scaled-span` — **2026-11-26, no submission**: the anchors are complete and
  a recipe ships. Ceiling = split-half replicate on the same 150 k562 targets:
  `fid` **0.7625**, `reach` 0.9452, `pds` 0.9301. On span, `a90k300` gives
  `fid` **0.678 vs 0.569** (base) and `pds` 0.847 vs 0.864; because
  `score_agg_metrics` clamps each channel at ≥ 0, its below-floor
  jaccard/nmae/mse cost nothing, so the reconstructed six-member average is
  **0.2909 vs 0.2796** (null 0.0, replicate 1.0). **`a90k300` becomes the DE
  recipe**, pending rpe1 replication (k215). Anchors tracked at
  `experiments/anchors/k562-cell-vcc2026.json`; the effect recipe moved to
  `src/kytos/models/effect.py` with a golden digest test.
  Receipts: `experiments/k214-scaled-span/`.
  **Correction (k224, 2026-12-15): the ship verdict is withdrawn.** The pinned
  vcc2026 real-bundle path does not clamp the four bounded channels at zero,
  and the anchor had used the diagnostic expression metric. Recomputed under
  schema v2, `a90k300` is **−0.0485 vs base +0.2769** on the local policy mean.

- `k215-rpe1-sign-gate` — **2026-11-26, no submission**: the sign gate replicates.
  On rpe1 at `s = 1`, `fid` goes **0.071 → 0.183** (+156%) with `pds` +0.007 and
  `reach` +0.027; unanimity alone moves `fid` by 0.0003, so the cut carries the
  gain in both contexts. All five filed predictions held. **Best `K` is
  context-sized** (300 k562, 150 rpe1), tracking each context's
  reference-significant DE count — so the recipe ships with per-context
  amplitude *and* per-context `K`. Receipts: `experiments/k215-rpe1-sign-gate/`.
  **Correction (k224, 2026-12-15):** the raw replication remains true, but the
  “ships” inference is withdrawn. Under the corrected contract `a90k300` still
  improves on its same-amplitude rpe1 base (0.2820 vs 0.2375), yet the best
  migrated rpe1 amplitude arm is ungated `u-2p0` at **0.3337**.

- `k218-jurkat-context` — **2026-11-26, no submission**: jurkat joins the
  cell-level harness and is the **best context so far**. The refs index genes
  positionally (`"0"`, `"1"`, …) with symbols in `var['gene_name']`, so the first
  prep wrote a gene axis overlapping the store in **0 of 8,882 genes** and every
  arm aborted silently; prep now promotes the symbol (one duplicate resolved) and
  `--stage diag` reports the overlap (now **8,284**). Amplitude grid 0.25–4 gives
  **`s = 4` weighted at 0.3382 anchored** — k562's operating point, not rpe1's —
  above k562 (0.2909) and rpe1 (0.2675). Two of three predictions falsified: the
  pds optimum sits at the grid edge, and jurkat's ungated `fid` already reaches
  **0.5996 unweighted / 0.3586 weighted**, far above k562's 0.434 base, so this
  context's signal is much more sign-accurate and the k212 gate has less to
  remove. `nmae`/`mse` are below floor at every amplitude, so its mean is over
  four live channels, not six. Anchors:
  `experiments/anchors/jurkat-cell-vcc2026.json`; receipts:
  `experiments/k218-jurkat-context/`.
  **Correction (k224, 2026-12-15):** those aggregate amplitude numbers were the
  lossy schema-v1 interpretation. Under schema v2 jurkat’s best amplitude arm is
  **`u-2p0` at 0.3352**, not `w-4p0` (0.3091); the raw sweep receipts remain
  valid and are now tracked in `remote-results/`.

- `k219-jurkat-sign-gate` — **2026-11-26, no submission**: **the k212 sign gate loses
  in jurkat** (base 0.3382 vs `a90k300` 0.3074 anchored) even though it lifts `fid`
  0.359→0.513 (+43%). The mechanism is new: jurkat's `jaccard` channel is **live**
  (0.176 raw, 0.338 of span) and the top-300 cut drives it **below its floor**, where
  the clamp makes it worthless. In k562 the same channel sits at its floor, so the
  cut was free there — **k214's ship verdict is context-shaped, not universal.** P1
  was falsified by 0.005, P3 held, P2 was only half-testable (the stage defines no
  `k300`-alone arm; the mis-declaration is recorded in `facts.json`). Receipts:
  `experiments/k219-jurkat-sign-gate/`.
  **Correction (k224, 2026-12-15):** the qualitative loss is stronger under the
  corrected contract — base **0.3091** versus `a90k300` **−0.0173** — but the
  exact schema-v1 numbers above are historical and not comparable.

- `k220-hepg2-context` / `k221-hepg2-anchors` — **2026-11-26, no submission**: the
  fourth context. hepg2 anchors at **`s = 4`** (`u-4.0` 0.3282, `w-4.0` 0.3266 — a
  0.0016 tie), making `s = 4` the operating point in **three of four contexts**
  (rpe1 is the outlier at `s = 1`). `pds` spans 0.0126 weighted / 0.0023 dense: the
  eighth independent reading that amplitude does not move the direction channel.
  P3 falsified — ungated `w-4.0` `fid` is **0.4712** (0.678 of span) and dense is
  0.5821 (0.838), so hepg2 is sign-accurate like jurkat, not weak like k562, and any
  Gate-style recipe cut has a real jaccard cost here. Anchors:
  `experiments/anchors/hepg2-cell-vcc2026.json`; receipts:
  `experiments/k220-hepg2-context/`, `experiments/k221-hepg2-anchors/`.
  **Correction (k224, 2026-12-15):** the `s=4` aggregate verdict was schema-v1.
  Under schema v2 hepg2’s best amplitude arm is **`u-2p0` at 0.3052**; `w-4p0`
  is 0.2711 and `u-4p0` 0.2064. The raw receipts are now tracked in
  `remote-results/`.

- `k222-transfer-matrix` — **2026-12-15, no submission, normalized transfer
  matrix completed.** The pre-run audit overturned the planned source axis: all
  four `bmb-<ctx>` L1 stores pool the same 25 L0 sources, so donors were instead
  built per manifest context from L0. All 20 off-diagonal cells completed at dense
  `s=2` with 139–150/150 targets. **P1 falsified** (pooled clears the best panel
  single donor only in jurkat/hepg2), **P2 held** (k562 is the top panel donor into
  jurkat/hepg2), and **P3 falsified** (negative controls sit too close in three
  rows). Directional transfer is real; cross-context magnitude/expression
  calibration is the exposed engine gap. Exact Modal credit cost $1.252652,
  including an explicitly excluded accidental 40-target pilot. Receipts:
  `experiments/k222-transfer-matrix/`; audit:
  `experiments/k222-transfer-matrix/STORES-AUDIT.md`.

- `k223-execution-rehearsal` — **2026-11-26, no submission**: execution dimension,
  done without compute. `tools/rehearse_submission.py` drives the shipped generator
  on a synthetic panel and checks 11 contract properties — integer counts, gene
  axis, control block, exact library sizes, effect actually applied, and an
  h5ad round-trip — **byte-identically three times** (`6cc9884b…`). Five tampered
  artifacts are rejected (float counts, wrong axis, missing control, control-only
  output, dropped index), so the gate fails closed. It names what it does *not*
  rehearse: `vcc prep`, scoring, upload, the real panel axis.
  Receipts: `experiments/k223-execution-rehearsal/`.

- `k224-anchor-contract-migration` — **2026-12-15, no submission, measurement-only
  migration**: the P0 metric-contract audit found two load-bearing scorer
  misreadings and corrected the anchor substrate without new compute. The scored
  expression member is `expr_mse_unbiased_capped_norm`, not diagnostic
  `expr_mse_unbiased`; and the vcc2026 real-bundle path leaves `pds`/`fid`/`reach`/
  `jaccard` unfloored below zero. All four anchors are now schema v2 with signed
  spans and policy means; jurkat/hepg2 raw scorer receipts were recovered from
  the Modal volume and tracked. Corrected best amplitude readings: k562 `w-2p0`
  **0.3043**, rpe1 `u-2p0` **0.3337**, jurkat `u-2p0` **0.3352**, hepg2 `u-2p0`
  **0.3052**. The k214/k216 gate ship verdicts are withdrawn. Receipts:
  `experiments/k224-anchor-contract-migration/`; contract:
  `docs/metric-contract.md`.

- `k217-sign-head` — **2026-12-15, no submission, sealed-mechanism Gate A.**
  The cheap sign-head gate passed in all four leave-one-context-out folds:
  primary measured-sign AUC **0.7304/0.7577/0.7739/0.7709** in
  k562/rpe1/jurkat/hepg2, and self-gene-excluded AUC
  **0.7301/0.7575/0.7737/0.7707**. P1/P2/P3 all held in 4/4 folds; exact Modal
  credit cost **$0.153617**. This establishes cross-context sign discrimination,
  not downstream value: Gate B/P2b requires its own predeclaration before any
  cell-level scoring. Public outcome receipt:
  `experiments/k217-sign-head/`; implementation details remain sealed under
  `docs/publication-policy.md`.

- `k225-sign-head-gate-b` — **2026-12-15, no submission, sealed-mechanism Gate B.**
  The decisive wired downstream gate **failed in all four contexts**. The frozen
  primary arm raised `fid` span in k562/rpe1 (**+0.1394/+0.1771**) but lowered
  `reach` span everywhere (**−0.2129…−0.2687**) and lost **0.3590–0.5399** policy
  mean everywhere; P1 and P2 were falsified in **0/4** contexts. P3/P4 diagnostics
  held but cannot rescue the primary. Exact Modal credit cost **$0.756851** against
  a predeclared $10 hard cap. **The fixed sign-wiring axis is killed**; future use
  of the Gate A signal requires a new calibration/interface predeclaration.
  Public outcome receipt: `experiments/k225-sign-head-gate-b/`; implementation
  details remain sealed under `docs/publication-policy.md`.

## 2026-09-20 validation reset

Implemented safeguards now verified on synthetic fixtures:

- strict prediction-artifact schema and effect-space declaration;
- exact gene-axis coverage with explicit reordering;
- trained effects overlaid on the combined baseline prior;
- uncovered target/context baseline backfill;
- no-op parity with k011;
- A-only context isolation;
- output-overwrite protection;
- input/code/provenance hashes.

Not yet established: full-panel real-data parity, official six-metric scorer
integration, CPU DE-backend equivalence, or a new submission candidate.

```bash
# Dev A — assemble deterministic artifacts
python -m kytos.audit --run experiments/k001-mean-shift-baseline
python -m kytos.eval.facts --run experiments/k001-mean-shift-baseline
```
