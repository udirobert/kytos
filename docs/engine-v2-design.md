# Engine v2 — design

Status: **BUILT L0–L2, L3 MEASURED** · Written **2026-11-20**, revised
**2026-11-24** (k206 refuted §7's hard zeroing and §5's shrinker — read the
inline k206 blocks in those sections before implementing either) · Owner:
udingethe · Parent docs: [`vcc-postmortem.md`](vcc-postmortem.md) (why),
[`kytos-roadmap.md`](kytos-roadmap.md) (where it fits), build in public —
run records land on the Observatory as `k2NN-*`. The current milestone/status
board is [`engine-v2-plan.md`](engine-v2-plan.md); §9 below is the design-time
run plan and is not updated as the live ledger.

This document specifies the engine-v2 stack concretely enough that each
layer is independently implementable and independently testable. It is
also drafted to serve as the technical appendix for grant proposals —
each section maps to a deliverable an external reviewer can verify
against the public repo.

## Requirements (what 2026 proved)

From the post-mortem and the winners' published methods:

- **The evidence unit must be a statistic, not a point estimate.**
  Every podium team carried LFC + SE + significance per gene; our pooled
  mean shifts couldn't express "this source is noisy" or "these sources
  disagree."
- **Source breadth is available for free.** FlowState podium'd on
  public data — 222 datasets, ~half bulk. Once the unit is a statistic,
  bulk and single-cell pool trivially.
- **DE-set membership is a first-class estimation problem.** Two-thirds
  of the score (jac/reach/fid/nmae) lives in "which genes actually
  respond," and even the winners over-called 3–20×. Nobody solved this —
  it is the open margin.
- **Calibration targets the scorer's regime.** 400 predicted cells →
  log-pseudobulk; effect sizes must be shrunk to what survives that
  sampling noise.
- **Context adaptation is a tiebreaker** (organizer-measured slope
  0.02–0.13 vs replicate 1.02). Build it last.

## Architecture

Four layers, each with a defined interface so any layer can be
developed and scored independently:

```
┌─────────────────────┐   ┌──────────────────────┐
│ L0  evidence stores │──▶│ L1  meta-analysis    │
│ per-dataset DE stats│   │ weighted consensus   │
└─────────────────────┘   │   + disagreement     │
                          └─────────┬────────────┘
                                    ▼
                          ┌──────────────────────┐   ┌─────────────────┐
                          │ L2  DE-set predictor │──▶│ L3  synthesis   │
                          │ + noise-floor calib. │   │ dual-moment     │
                          └──────────────────────┘   │ (unchanged)     │
                                                      └─────────────────┘
                          (L4 context adaptation — deferred, §6)
```

Interfaces: L0 emits **evidence tables** (§1). L1 consumes them and emits
**consensus estimates** `(lfc_hat, se_hat, tau2, n_sources)` per
target×gene (§4). L2 emits **a DE probability + a calibrated effect**
(§5). L3 consumes `(effect, de_prob)` per target×gene where the old
generator consumed a delta vector (§7); as measured in k206 the effect is
`lfc_hat × de_prob` with a per-context amplitude α, **not** the EB-shrunk
`lfc_cal` this document originally specified.

## 1. L0 — evidence store schema

One evidence store per source dataset. Unit: **(target, gene, dataset) →
effect estimate + uncertainty + provenance.**

Physical layout (as built in k201):
`/kytos-vol/k201-evidence/<dataset_id>/<run_id>/` with
`manifest.json` + `stats.npz`. Per-dataset dense T×G matrices — within a
dataset the panel axis is measured for nearly every target, so sparsity
lives in *coverage* (which targets a dataset covers), handled by a
`covered` bool per target rather than a long-format table. Same on-disk
convention as the existing k035/k036 stores, so L1 reads them with the
same tooling.

`stats.npz` arrays:

| field | shape | semantics |
|---|---|---|
| `genes` | (G,) str | measured gene symbols, panel axis |
| `targets` | (T,) str | perturbed gene symbols (dataset's own axis) |
| `covered` | (T,) bool | target has estimable stats |
| `lfc` | (T,G) f32 | effect vs controls in the dataset's units + `lfc_kind` flag |
| `se` | (T,G) f32 | standard error (NaN where not estimable) |
| `p` | (T,G) f32 | raw p-value, two-sided |
| `q` | (T,G) f32 | BH-adjusted within (dataset, target) |
| `z` | (T,G) f32 | signed z = sign(lfc)·Φ⁻¹(1−p/2) — unitless, cross-assay |
| `n_voting` | (T,G) i16 | samples contributing to the estimate |
| `kd_eff` | (T,) f32 | knockdown-efficiency proxy (−self lfc, clip 0) |

`manifest.json`: dataset_id, citation, context (cell line / tissue /
disease), assay (sc CRISPRi / sc CRISPRko / bulk CRISPRi / siRNA /
shRNA / compound), chemistry (10x Flex, L1000, …), n_cells, depth
median, covariates available, license, download URI, extraction
protocol + date, control semantics (NTC guides vs untreated), and
`lfc_kind` (`log1p-sc`, `log2fc-bulk`, `zscore`) — **units are never
silently mixed**; CD4 publisher log2FC vs computed log1p shifts is the
existing precedent (`tools/consensus_deltas.py` docstring).

Why z as the cross-assay unit: LFC scales differ systematically between
bulk and single-cell (dynamic range, normalization), but significance
does not. z lets bulk vote on *which* genes respond while sc sources set
magnitude — this is the design decision that makes bulk harvestable
without pretending bulk LFCs are single-cell LFCs.

Migration from existing stores (§A.1 of roadmap): the k036 per-sample
X-Atlas stores (`pos_count`, `neg_count`, `mean_sample_delta`,
`e2_sample_delta`, `n_samples_voting`) already contain everything a
per-sample Welch-t needs — sample-count votes, mean and second moment of
per-sample deltas. The L0 schema is a generalization, not a rebuild.

## 2. Corpus inventory & harvest order

Ordered by (coverage × signal quality ÷ effort). Each harvest lands as
an L0 store + Observatory run record.

**Phase 0 — re-extract what we own (weeks 0–2).** Replogle K562, X-Atlas
HCT116 + HEK293T, CD4, 2025 VCC validation H1. Already on the panel axis;
the k036 machinery generalizes directly. Jurkat re-admitted *as a source*
with its own weight — the 2026 exclusion was about the consensus recipe,
not the data.

**Phase 1 — genome-wide single-cell screens (weeks 2–6).**
scPerturb's 44 harmonized datasets (sanderlab portal, .h5ad, licenses on
file), Adamson, Nadig/Replogle-Nadig, HipSci, VIPerturb-seq, IGVF,
X-Atlas/Orion remainder, McFaline-Figueroa U-87MG kinome screen
(context-relevant: 21 test-panel targets), Parse-PBMC, and — as a
held-out reserve — Tahoe-100M (harvest last so it can serve as clean
evaluation).

**Phase 2 — bulk screens (weeks 6–12).** ENCODE K562/HepG2 KDs, LINCS
L1000 (consensus signatures have p-values already), PerturbAtlas,
KnockTF, ARCHS4. z-unit only; no LFC magnitude contribution.

**Phase 3 — long tail / challenge-relevant.** Whatever the 2027 panel
implies once targets are known; the harvest order re-ranks itself from
target coverage like k039 did.

Per-dataset effort estimate: 1–2 days each for sc .h5ad sources with
existing extraction paths; 2–4 days for bulk portals with idiosyncratic
formats. Phase 0+1 ≈ 50–60 stores; Phase 2 ≈ 100+; total plausibly the
same ~200 FlowState used — now carrying statistics instead of votes.

## 3. Per-dataset estimation

Per dataset, estimate `lfc, se, p` per target×gene vs its own controls:

- **sc screens with replicates/samples**: covariate-adjusted negative-
  binomial or quasi-likelihood regression where the design allows
  (edgeR/DESeq2-style; per-sample pseudobulk for datasets with true
  biological replicates — pseudoreplication is the known failure mode
  and the k036 vote stores are the guard against it). Where covariates
  are thin, per-sample Welch-t on log1p means — what k036 already
  computes implicitly.
- **Bulk screens**: take the published DE tables directly (LINCS/ENCODE
  ship LFC+SE+p); where only counts exist, standard voom/limma.
- **Centering**: per dataset, center LFCs across perturbations to
  correct screen-wide inflation (BioInsight's step; our
  common-response-centering was the same idea at the delta level).

Non-negotiable invariants: every store keeps `lfc_kind` and `se`
defined; a store without SEs is a defect to fix, not a variant to ship.

## 4. L1 — precision-weighted meta-analysis

Per (target, gene), combine across the datasets that measured it:

- **Core**: random-effects model — inverse-variance weights within
  study, between-study variance `tau²` estimated (DerSimonian–Laird to
  start; REML if bias shows). Outputs `lfc_hat, se_hat, tau2, I²,
  n_sources`.
- **Weight multipliers** (fitted, not hand-set): dataset noise level,
  KD efficiency, control-cell expression similarity to the prediction
  context, n_cells, assay-type prior (sc > bulk for magnitude; equal
  for direction votes), per-study influence cap (X-team used caps;
  prevents one huge atlas dominating).
- **Disagreement is signal**: `tau²` and vote disagreement feed the
  DE-set predictor — targets where sources genuinely conflict are
  exactly where shrinkage should be strongest.
- **Fitting protocol**: hyperparameters fit by leave-one-line-out on
  our own held-out contexts (the k041 machinery repurposed as a
  fitting harness — oracle selection failed as a *strategy* but is the
  right *estimator* of transfer weights).

## 5. L2 — DE-set predictor + calibration

The layer we never built. Two outputs per target×gene:

1. **`de_prob`** — probability the gene is truly DE in the target
   context. Features: `z` per source, cross-source vote count, `tau²`,
   control-expression level (unexpressed genes can't be DE),
   target-gene degree in prior networks (mild). Model: gradient-boosted
   trees (X-team's choice — tabular, CPU, interpretable), trained on
   held-out contexts so it never sees the line it scores.
2. **`lfc_cal`** — calibrated effect size: `lfc_hat` shrunk toward zero
   as a function of `se_hat` and the 400-cell pseudobulk sampling
   noise floor of the evaluation regime — the noise-floor calibration
   X-team described. Significance threshold set so predicted DE counts
   land near the measured regime (~22–44/target median from the
   wrap-up), not by fixed p-cutoff.

   *As built (k205)*: LOSO-trained HistGradientBoosting `de_prob`
   (label stores hct116/hek293t/k562, features from an L1 rebuilt
   without each label store); `lfc_cal = lfc_hat · σ²_t/(σ²_t +
   max(se_hat, floor)²)` per-target EB shrinkage. Audit finding: the
   label stores' DE regimes (xatlas ~1.8k/target vs k562 ~6/target)
   sit far from the eval band — the operating threshold (0.64) is
   picked from the emitted count curve to put the covered-target
   median in-band. k205b candidates: regime-matched labels, per-target
   top-K, isotonic calibration.

   **k206 measurement (2026-11-24) — the shrinker as built is a
   regression.** Scored on held-out STATE targets in four contexts with
   `de_prob` on the same rows, `lfc_cal` loses to the *unshrunk*
   `lfc_hat` on every direction metric in every context (+0.040…+0.051
   median Pearson, +0.05…+0.08 top-30 DE precision given back). λ =
   per-target gene variance / (that + se²) mostly encodes the scale of
   the target's own dispersion, not consensus noise. **Retire
   `lfc_cal`; the calibrated effect is `lfc_hat × de_prob`** (see §7).
   The same run gives the first out-of-context AUROC for the head:
   0.613 / 0.669 / 0.738 / 0.726 on k562 / rpe1 / jurkat / hepg2, vs
   0.796 in-distribution — real but weak, and worst where a same-context
   label store had to be dropped for compliance.
   Receipts: `experiments/k206-l3-swap/{RESULTS.md,facts.json}`.

## 6. L4 — context adaptation (deferred)

Only after L0–L3 post real benchmark numbers. Options in order of
expected value: SVD of cross-dataset response patterns + ridge
correction from control expression (BioInsight); per-gene context heads
(FlowState's strength/direction/magnitude); control-cells-as-prompt
conditioning. Organizers' slope measurement caps the prize at
~0.1 of line-specificity — build it for the tiebreaker, not the thesis.

## 7. L3 — synthesis interface

Keep `src/kytos/models/dual_moment.py` — cell generation was
competitive (organizers priced it at ±0.004) and ours is engineered
(streamed, library-capped, seeded). Interface change: the generator
consumes an effect vector plus a per-gene DE weight instead of a bare
dense delta.

**Measured 2026-11-24 (k206) — the weight must be multiplicative, not a
zeroing.** Arms were scored on identical held-out targets in all four
masked contexts, both sources, one variable at a time
(`experiments/k206-l3-swap/RESULTS.md`):

| interface | k562 | rpe1 | jurkat | hepg2 |
|---|---|---|---|---|
| dense `lfc_cal` (as designed) | 0.100 | 0.059 | 0.156 | 0.142 |
| dense `lfc_hat` | 0.151 | 0.099 | 0.206 | 0.187 |
| **`lfc_hat × de_prob`** | **0.215** | **0.120** | **0.244** | **0.222** |
| hard gate `de_prob ≥ 0.64` | NaN | NaN | NaN | NaN |
| top-30 set by \|lfc\|·de_prob | 0.125 | 0.084 | 0.139 | 0.127 |

(median per-target Pearson on held-out targets.) So **"non-DE genes get
zeroed cleanly" is wrong as written** — zeroing at any tested threshold
keeps 1–2 genes per target, collapses the correlation, and loses
top-30 DE precision outright; the top-30 set interface loses 0.03–0.09
Pearson versus the dense weighted vector. A DE-*set* is not the right
hand-off between L2 and L3. The interface that ships is
`effect = lfc_hat × de_prob` (dense, every gene kept, weighted), with a
per-context amplitude α fit on visible targets. k206b refit the
amplitudes honestly (k206's own α values were fitted on held-out rows —
Pearson is scale-invariant so its comparisons stand, the amplitudes do
not): α = 0.0414 / 1.745 / 0.0205 / 0.0240 on k562 / rpe1 / jurkat /
hepg2, i.e. the pooled consensus *over*-states the measured delta scale
by ~25–50× (rpe1's store uses different units, so its α is >1). Any
bundle must carry a fitted amplitude, not a raw consensus; a context with
no visible measured targets falls back to the median, 0.0327.

Note for anyone reusing the harness: cell-eval 0.8.2's
`discrimination_score_l1` in this delta-space setup is **scale
dependent** (0.655 → 0.500 for an identical ranking after an α rescale),
so it cannot compare arms at different amplitudes — use it only
within a fixed scale.

## 8. Evaluation harness

- **Pinned scorer**: cell-eval2, locally, against held-out contexts
  where we have ground truth — 2025 VCC H1 splits, Replogle holdouts,
  and eventually Tahoe-100M contexts held out of the corpus (§2
  reserves it).
- **LOLO protocol**: every layer's hyperparameters fit by
  leave-one-line-out; reported metrics always name the held-out set.
- **Reference points** (VCC 2026 test panel, wrap-up):

  | | our 2026 val | podium band | target (public-data path) |
  |---|---|---|---|
  | PDS | 0.62 | 0.73–0.84 | ≥0.75 |
  | MSE | 0.02 | 0.36–0.68 | ≥0.30 |
  | NMAE | 0.09 | 0.30–0.44 | ≥0.25 |
  | FIDELITY | −0.02 | 0.07–0.19 | ≥0.10 |
  | REACH | 0.06 | 0.31–0.43 | ≥0.25 |
  | JACCARD | 0.001 | −0.002–0.067 | ≥0.05 (≈field best) |

  Interim sanity target before leaderboard comparisons mean anything:
  predicted DE-count median near the measured regime, and reach-curve
  fidelity above ~25 genes. **The regime is dataset-specific, not the
  block above** — k206 measured 69 (k562) / 522 (rpe1) / 113 (jurkat) /
  183 (hepg2) DE genes per target at q<0.05 on held-out STATE genes; the
  22–44 band is the 400-cell VCC pseudobulk regime. Calibrate counts per
  context against that context's own measured q<0.05 count.
- **Anti-overfit rules carry over**: no context-fit constants without a
  held-out receipt; pre-declared component predictions on probes;
  scores are observations, targets are the LOLO harness.

## 9. Milestones (k2NN run plan)

| Run | Artifact | Done when |
|---|---|---|
| k201 | `k201-evidence/{hct116,hek293t,k562,cd4,h1}/` on `kytos-vcc` (L0 phase 0) | schema validates; self-KD sign audit; `tools/modal_k201_validate.py` |
| k202 | Corpus inventory doc (`docs/evidence-corpus-inventory.md`) + harvester (`tools/modal_k202_harvest.py`, shared lib `tools/evidence_l0.py`) | manifest-driven catalog; one new source lands per invocation |
| k203 | Phase-1 sc harvest — 14 stores landed as of 2026-11-20 (K562 gwps+ess bulk, RPE1 sc+bulk, nadig24 jurkat/hepg2, 3 scPerturb arms); ~14 spawned; scPertEval blocked (requester-pays) → Zenodo/HF mirrors | each store passes invariant checks |
| k204 | L1 meta-analysis v0 — `k204-meta/h204-20261121-03`: 25 KD stores, 18,836 covered targets, z-space DL + per-kind FE lfc | LOLO-consistency: held-out line reconstruction |
| k205 | DE-set predictor v0 — `k205-deset/h205-20261121-01`: LOSO-trained GBM `de_prob` (AUROC 0.796), EB `lfc_cal`; audit curve picks thr 0.64 → median 29 in band (IQR wide — per-target calibration is k205b work) | DE-count median in 22–44 band on held-outs — met on median criterion |
| k206 | L3 interface swap measured — `lfc_hat × de_prob` beats dense `lfc_cal` by +0.06…+0.12 median Pearson and +0.11…+0.15 top-30 DE precision in all four held-out contexts; hard zeroing falsified; `lfc_cal` retired (`experiments/k206-l3-swap/`) | met on the delta-space harness; the level-3 gate ("cell-eval2 score ≥ k040-equivalent") still needs per-cell controls, so it carries into k206b |
| k206b | **landed 2026-11-24** — `k205-deset/bmb-<ctx>-20261124` carries `lfc_cal = α · lfc_hat · de_prob`, `effect` unscaled, α fitted on visible targets (0.0414 / 1.745 / 0.0205 / 0.0240 k562/rpe1/jurkat/hepg2, cross-context default 0.0327); acceptance reproduces `hat_soft` bit-for-bit and the bundle path moves 0.154/0.098/0.200/0.175 → 0.212/0.118/0.240/0.215. γ sweep: linear weight confirmed. `experiments/k206b-l3-store/` | met — all four contexts pass |
| k207 | real cell-level score on k562 — **met 2026-11-24**: pds 0.689 shipped / 0.735 dense over 40 held-out targets, `mse` 0.005/0.022, DE family median ≈ 0 (`experiments/k207-cell-score/`) | six metrics reported ✓ |
| k207b | amplitude sweep on the real scorer — **met**: the k206b α (0.0414) was ~2 orders too small; `s≈2–4` weighted is the operating point and `de_prob` weighting beats dense there, so the k206 interface survives with a refit amplitude | pds+fid peak identified ✓ |
| k207c | random 150–200 target sample + a second context before any number leaves the repo | same protocol, seeded random draw |
| k208 | Norman combo split, leave-partner-out — is r≈0.93 leakage? | LPO number reported beside the self-seeded one |
| k209 | control expression into L1 (the DE head's missing feature) | held-out `de_prob` AUROC gain ≥ 0.01 on the four k206 contexts, same folds |
| k210 | one bulk source end to end (pricing the breadth axis) | stores pass k201 invariants; source visible in L1 as its own kind |
| k211+ | weight learning, remaining bulk corpus, context layer | per phase gates |

Specs, gates, kill criteria, and the live status board for k207+ live in
[`engine-v2-plan.md`](engine-v2-plan.md) — that file is the state of record.
This table preserves the design-time milestone sequence through k207b and
should not be consulted for current completion state.

Each lands as an Observatory run — same provenance contract as the
k-series (facts.json + flags + reproduce command).

## 10. Explicit non-goals

- No foundation model training (Arc State weights suffice as oracle).
- No private-data acquisition — the program's premise is public data
  done properly.
- No leaderboard probing during development — standing benchmarks only.
- No context-adaptive components before L0–L3 have measured baselines.

## 11. Grant-appendix mapping

- **EOSS**: §1 + §2 as "infrastructure" (a public evidence layer is
  exactly EOSS scope); Observatory as demonstrated community interface.
- **AI-Meets-Biology GPU RFA**: §5 predictor + §6 heads as the
  compute line item.
- **NIH PAR-26-040**: §4 + §8 as the methods + evaluation plan;
  the embargoed diagnostics tree as preliminary data.
- **Fast Grants / New Science**: §3 + the post-mortem as
  "unusually concrete plan + demonstrated execution."
