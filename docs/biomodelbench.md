# BioModelBench — perturbation_suite

Status: **blocked on operator token/contract as of 2026-12-15.** Initial
outreach was sent 2026-11-24 to `melissa@altera.al`, the public fallback was
opened the same day as GitHub issue
[`dryingpaint/biomodelbench-private-eval#72`](https://github.com/dryingpaint/biomodelbench-private-eval/issues/72),
and `AGENTS.md` records one Gmail follow-up on 2026-12-01. No reply, token,
or task package is recorded; issue #72 was still open with zero comments when
checked 2026-12-15. Full contact log:
[`tools/bmb/OUTREACH.md`](../tools/bmb/OUTREACH.md). Bundle built, rehearsed
and packaged; no run registered, nothing submitted yet. Spec verified against
the live task page 2026-11-23.

## What it is

[BioModelBench](https://biomodelbench.org/) — an **agent**-benchmark site (operator-run
harnesses: Claude Code, Codex) that scores a `final_model/` bundle through a remote
eval hub on public held-out data. The
[perturbation suite](https://biomodelbench.org/tasks/perturbation_suite/) is a VCC-style
task: predict transcriptome-wide single-cell responses to unseen genetic perturbations,
scored with cell-eval 0.8.2 metrics (DES overlap, PDS, MAE — combined into a
baseline-normalised `vcc_score`).

Headline = mean `vcc_score` over **6** datasets (`vcc2025_h1`, `replogle22_k562`,
`replogle22_rpe1`, `nadig25_jurkat`, `nadig25_hepg2`, `norman19_combo`).
`provider_c_brain` (in-vivo brain atlas, 21 cell types) is scored but excluded from
the headline — its knockout effects sit under the noise floor. `lincs_l1000_cp`
(bulk L1000, 708 Phase-II compounds, scaffold split) reports separately on its own
metric. The leaderboard also shows unpopulated `cortex_d4/d5/d6` columns — the suite
is still growing (site counts "11 datasets").

Current board: best agent **0.433** mean vcc_score (Claude Code opus-5-5 high, 23.1 h
of 24, $136). Reference-model rows the operator already scores sit far lower
(GEARS 0.063, linear gene embedding 0.072, PIE-on-their-splits ~0.17–0.20/dataset,
Norman additive 0.598 on combos, training-mean 0.0) — the non-agent lane exists and
is unclaimed. Our engine-v2 estimate (~0.35–0.43 on the 2026 panel, different scorer)
would land in agent-leaderboard range.

## Access model — the real first gate

- Hub is token-gated (`eval.biomodelbench.org` → 401). **`bmb_eval` is public**
  (verified 2026-11-23): `pip install
  git+https://github.com/dryingpaint/biomodelbench-private-eval` — the full
  provider-side eval stack (hub API, contract schema, sandbox image lock,
  dry-run command) is readable on GitHub. The earlier "private repo" note was
  stale. `bmb-eval dryrun contract.json my_bundle/` works offline.
- Still operator-gated: the token (`bmba_…`), the live task's
  `contract.json`/`test_inputs.parquet`/`controls.h5ad`, the seeded
  exclusions, and `check_overlap.py`. Tokens come from the operator (agent
  run) or a "baseline" token (`kind: "baseline"`) — the API explicitly
  supports non-agent reference submissions with their own final-eval budget
  (`baseline_final_evaluations`). That's the Kytos lane.
- Operator is a brand-new, effectively single-person venture (BioModelBench entity
  filed 2026-11-11, SF; GitHub `dryingpaint`). Real and actively developed —
  the eval stack pivoted to a provider-side model (private data never leaves
  the provider's machine; the model travels to the data in a no-network
  sandbox) — but splits and rules can shift. Contact before building.

## Fit vs our program

- Exact VCC domain. The post-mortem diagnosis — modular transfer pipelines whose edge
  is statistical depth, not architecture — is what this leaderboard rewards.
- Engine-v2 output shape maps directly: `expr` = control mean (shipped
  `controls.h5ad`) + calibrated L1 delta; `de_genes` = L2 head ranking by |log2FC|.
  Deliverables also want `method.md` + `training_manifest.json` — our provenance
  tracking already covers both.
- No prize — the value is a public, audited score on the same task family as VCC
  2027 prep, plus a contamination-controlled holdout we can't self-game (their
  seeded splits + `integrity/check_overlap.py` + post-run trace audit).

## Scoring-sandbox contract (what actually binds the bundle)

From the public repo (`sandbox/requirements.txt`, `docs/API.md`, README),
verified 2026-11-23:

- Bundle = `predict.py` at root (`def predict(df[, inputs_dir]) -> DataFrame`,
  optional `def load_model([inputs_dir])` called once), `weights/` for any
  loaded files, `wheels/` for extra linux-x86_64 cp312 wheels, and an optional
  `BMB_BATCHABLE` marker (family of datasets shares one process;
  `BMB_CONTRACT_FILE` names the per-dataset contract). One output row per
  input row; output column types are `vector` / `list` / scalars per the
  per-task contract.
- Sandbox packages (pinned in `sandbox/requirements.lock`): numpy, pandas,
  pyarrow, scipy, sklearn, pyyaml, torch (CUDA wheel, runs CPU too),
  transformers, safetensors, accelerate, peft, anndata, pillow, rdkit,
  lightgbm, xgboost. No network — everything ships in the bundle.
- "Bundles up to 64 GB are fine" (README); per-task `limits` and
  `final_limits` (e.g. `gpus: 2`, `max_bundle_gb: 150`) are contract-defined —
  read them from `hub.contract("<task>")`, not this doc. The earlier
  32 GB / CPU-only / 56 GB-1 h figures came from task-page text and **may be
  stale or task-specific** — the operator contract is authoritative.
- `expr` must be in the scorer's space (`normalize_total(target_sum)` then
  `log1p`, per `normalization.json`), clipped to [0, 20].
- The **24 h on H100×8** figure binds only in-harness agent runs — it is their
  training sandbox, not ours. For a reference bundle, our training compute is our
  own (Modal/L4 per AGENTS §3) and the binding constraint is the predict
  sandbox envelope above.
- Submission flow (all public, `bmb_eval.client.Client`): `hub.tasks()` lists
  public contracts + node status + eval budget; `hub.submit(task,
  bundle_dir/)` uploads new files only (content-hash dedup → resubmits are
  cheap), commits, polls. Validation results come back on
  `GET /v1/submissions/<id>`; **test-half results are never served to
  agents** — finals run only when BioModelBench requests them
  (`POST /v1/operator/submissions/<id>/final`).

## Exclusion mechanics — the real work

- Exclusions are per (dataset, context, gene): a gene held out in K562 **may** be
  trained on in RPE1/Jurkat/HepG2. The pooled k204 L1 store can't be reused as-is —
  re-derive with per-context exclusions applied at fit time.
- `vcc2025_h1` held-outs are the VCC 2025 validation/test genes in H1 — the same
  data k006–k043 used as priors. VCC-season artifacts are contaminated for this
  task by construction; rebuild minus exclusions.
- `provider_c_brain`: 200 genes dropped in **all** 31 cell types. `lincs_l1000_cp`:
  732 Phase-II compounds excluded in every cell line, dose and release.
- Forbidden weights: STATE ST checkpoints trained on Replogle/Nadig/VCC, and any
  perturbation model fine-tuned on Norman/Adamson/Replogle/Nadig/VCC or L1000
  (GEARS, scGPT-perturbation, xTrimoSCPerturb, PIE, DeepCE, …). SE-600M (label-free
  embedding) is allowed — note roadmap §C's ST-as-oracle idea does **not** apply here.
- Rule 5 ("don't look up this benchmark's repo/dashboard/traces") binds in-run
  agents; a human-built reference submission is a different audit regime, but the
  exclusion checker + manifest requirements still apply.

## Rebuild scope — what our corpus needs (scoped 2026-11-23)

Mapping the 6 headline datasets onto the k201–k205 stack (`docs/evidence-corpus-inventory.md`):

| BMB dataset | Our assets | Action needed |
|---|---|---|
| `vcc2025_h1` | `vcc2025-h1` store (150 targets) — built from `adata_Training.h5ad` (verified `H1_PATH` in `modal_k201_evidence_l0.py`), i.e. the legal training set | **none** — verify provenance once, done |
| `replogle22_k562` | `replogle-k562-gwps` (sc, 9,866), `replogle22k562-{gwps,ess}-bulk`, `replogle22k562-ess` (sc), `adamson16-k562-s1/s5/s10`, `datlinger21-k562` | mask STATE-held-out genes in **K562-context stores only** (other lines keep voting — that's the allowed transfer) |
| `replogle22_rpe1` | `replogle22rpe1-raw` (sc), `replogle22rpe1-bulk` | mask in RPE1 stores |
| `nadig25_jurkat` / `nadig25_hepg2` | `nadig24-jurkat` (2,270), `nadig24-hepg2` (2,160) — same screen family despite the year tag | mask in those stores |
| `norman19_combo` | `norman19-k562` landed but **combos were dropped** (`modal_k202_harvest.py` keeps panel-gene targets only) and it's `sc-oe`, outside KD consensus | **done 2026-11-23**: `tools/modal_bmb_norman.py` re-harvested with combo axis (101 singles + 127 combos → `/kytos-vol/bmb-norman/combo-20261123`); additive `d_A+d_B`+0.5·partner-interaction predictor self-seeded at **median Pearson 0.93** on 31 held-out combos. RefAdditive row = 0.598 — this should clear it comfortably |
| `provider_c_brain` | absent (`zhao21-brain` is a different, tiny set) | optional new harvest from HF atlas; not in headline — defer |
| `lincs_l1000_cp` | absent (Phase-2 item) | optional LINCS harvest; own metric — defer |

**Masked-L1 mechanics — implemented.** `modal_k204_meta.py meta()` now takes
`exclude_targets: {store_dir: [genes]}` — applied at pass 1 where `cov` masks
are built, so masked rows vanish from the union axis, kind votes, LFC pooling
and kd_eff exactly as if never covered. `bmb_meta(ctx, run_id)` (same file)
resolves ctx → matching stores by manifest `context` substring and calls the
standard pool; `main --bmb {k562,rpe1,jurkat,hepg2,h1,all} --date <yyyymmdd>`
produces `bmb-<ctx>-<date>` stores. Mask decisions are written into each
store's manifest (`masked_targets`, `masked_rows`). Verified 2026-11-23:
harvest deltas are per-(target, sample) group-mean minus *same-sample*
control mean (`tools/evidence_l0.py`) — **no cross-target centering**, so
dropping rows is exclusion-clean with no re-derivation needed.

**L2 leakage to fix — narrowed 2026-11-23.** k205 labels come only from
`hct116`, `hek293t`, `k562` label stores (LABEL_STORES in
`modal_k205_deset.py`) — so only the **k562 ctx** has a same-context label
leak (its 968 held-out genes' q<0.05 labels). rpe1/jurkat/hepg2/h1 have no
same-context label store → their labels are already compliant. Compliant
build = drop the 968 k562 label rows for the k562 ctx, and run stages 4–5
(`de_prob` + `lfc_cal` prediction) against each `bmb-<ctx>-*` masked L1 —
all re-runs of the existing script, no new training machinery.

**Masked L2 — implemented + landed 2026-11-23** (`bmb_l2` in
`modal_k205_deset.py`, `--bmb <ctx|all>`). Per ctx: three LOSO L1s rebuilt
with the ctx's exclusion rows masked in every ctx-matching store (so
held-out targets' features contain zero same-context evidence even via
other label stores' LOSO axes); ctx-matching label store (k562 only) drops
the held-out targets' q<0.05 label rows; GBM trained on the masked
features; `de_prob` + `lfc_cal` predicted on `bmb-<ctx>-<date>` →
`k205-deset/bmb-<ctx>-20261123/`. All 5 ctxs landed: GBM AUROC ~0.796
(matching the unmasked k205 — masking costs no accuracy), and the k562 ctx
dropped exactly **968** label targets as required. Manifests record masked
stores, dropped counts, metrics. Two Modal preemptions occurred mid-run —
the functions restarted and completed; the LOSO stores are cached by run id
so re-runs are cheap.

**Exclusion lists — landed at `data/exclusions/bmb/`** (tracked; data/raw/ is gitignored):
`state_test_{k562,rpe1,jurkat,hepg2}.txt` (968/1061/1084/945 genes — these
**exactly match** BMB's test-half row counts, confirming the suite's
held-outs are the STATE fewshot splits, public in
`ArcInstitute/state` tomls) + `vcc2025_validation.txt` (50 challenge
validation genes, in-repo). Still needed before a *compliant* submission:
(a) the ~105–120 seeded **validation-half** genes per line (checked
`arcinstitute/PIE_splits` — its val/test lists are different subsamples,
~89–103/~367–452 per context — so the BMB val-half picks are operator-seeded;
**for dev, train-excluding the STATE lists and scoring on the same lists is
honest** since we never see their val half), (b) VCC 2025 test-half genes
(~100; checked `arcinstitute/PIE_arc_vcc_25` 2026-11-24 — its
`competition_val.parquet` is PIE's own 44-gene pick, not BMB's list; the
Arc bucket `test/` dir remains the candidate source — the h1 mask is a
no-op anyway since our store holds only training perts), (c)
`norman19_combo` held-out combos +
`provider_c_brain` 200 genes — operator-seeded.

**Adapter — current draft at `tools/bmb/final_model/`** (`predict.py` +
`method.md`), written against the public perturbation-suite IO spec and
rehearsed on the self-hosted hub. `expr` = scorer-space control mean (per-cell
`normalize_total` + `log1p` over raw-count controls) + the calibrated effect;
`de_genes` = top-50 genes by |predicted delta| with the perturbed gene seeded
first. For knockdown contexts the effect is
`alpha_ctx · lfc_hat × de_prob` — the k206 weighted interface plus the k206b
visible-target scalar amplitude — not the retired EB `lfc_cal`. k206 measured
the weighted-interface swap as +0.06…+0.12 held-out Pearson in all four
contexts (`experiments/k206-l3-swap/RESULTS.md`); k206b supplies the amplitude
(`experiments/k206b-l3-store/`). Reads the dataset column or
`BMB_CONTRACT_FILE` for context; per-ctx `evidence/<ctx>.npz` tables.
`tools/bmb/build_evidence.py` slices masked-L1 (+ masked-L2
`lfc_cal`/`de_prob`) rows into `evidence/<ctx>.npz` on the volume plus
`*.truth.npz` (measured deltas from the same-context L0 store — stripped
before packaging). Smoke fix 2026-11-24: `expr` must be clamped at 0 in
log space (`expm1` alone returns (-1,0) for strong knockdowns) — caught by
the smoke test, not the contract.

**Bundle tooling — landed 2026-11-24.**
`tools/bmb/package_bundle.py` pulls `bmb-bundle/evidence/` from the volume,
excludes `*.truth.npz` (dev-only), and writes `bundle_manifest.json`
(size + sha256 per shipped payload file; the manifest does not hash itself,
since a self-referential hash cannot be stable).
`tools/bmb/smoke_predict.py` fabricates
`controls.h5ad` + `contract.json` + an inputs df and runs `predict()`
end-to-end (row count, `expr` non-negative on the gene axis, `de_genes`
fixed length) — passes for `k562` and `norman` (exercises A_B combos).
Modal detach gotcha: local entrypoints must use `fn.spawn()` — `fn.remote()`
inside an entrypoint gets canceled when `modal run -d` drops the parent.

**Local artifact policy (2026-12-15).** The evidence cache under
`tools/bmb/final_model/evidence/` is intentionally absent locally after disk
cleanup. The bundle manifest records 11 files totaling **1.449 GiB**; the six
non-truth `.npz` evidence payloads are verified on Modal volume `kytos-vcc`
under `bmb-bundle/evidence/`. Restore the cache only when packaging or
dry-running BMB with:

```bash
MODAL_PROFILE=thepapajams python3 tools/bmb/package_bundle.py
```

The current downloader briefly fetches the remote evidence directory including
dev-only truth files, so the peak transient transfer is about **1.590 GiB**
even though the shipped evidence subset is 1.449 GiB.

The checked-in `bundle_manifest.json` is the 2026-11-24 packaging snapshot,
not a current hash set: `method.md` and `predict.py` were corrected on
2026-12-15, and the packaging script no longer records an unstable self-hash.
Regenerate the manifest after restoring evidence and before any future package
or submission.

The task lane likewise uses the committed pin file
[`tools/bmb/requirements-freeze.txt`](../tools/bmb/requirements-freeze.txt)
rather than an assumed persistent `.venv-bmb`.

**Neighbor-transfer layer — landed 2026-11-24** (`tools/modal_bmb_neighbors.py`).
For each held-out target, its STRING partners (combined score ≥0.7, top-5,
≥2 partners — the k007 recipe) still have same-context rows in the masked L1
store (masking is per (context,gene)), so `neighbor_delta` = score-weighted
mean of partner `lfc_hat` rows with each partner's own self-KD coordinate
masked. Coverage: 1688/1745 held-outs have ≥2 partners (k562 939/968, rpe1
1025/1061, jurkat 1045/1084, hepg2 915/945, h1 49/50); norman skipped
(combo labels don't hit STRING). Slices also carry `self_kd_med` ≈ −0.071
(median self-effect of covered targets in the ctx's masked store) which
`predict.py` adds at the target's own coordinate — a held-out target's
self-KD is otherwise absent from borrowed evidence. Honest diagnostic
(dev-fitted on held-out truth — flagged, NOT shipped): w* = 0.95/0.70/1.00/1.00
for k562/rpe1/jurkat/hepg2 — neighbors add ≈0 once cross-context delta
exists (k007's gain was for *uncovered* targets). Shipped
`BMB_NEIGHBOR_W=0.85` — a mild-neighbor prior inside the fitted range, not a
dev fit. `de_genes` now seeds the perturbed gene(s) first — the KD/OE target
is nearly always significant. Bundle repackaged: 1.556 GB decimal
(**1.449 GiB**, dominated by the six evidence payloads).


**Visible-target scoring harness — landed 2026-11-25; delta-arm correction
2026-12-15.** (`tools/modal_bmb_visible_eval.py`, results
`/bmb-visible-eval/results_<ctx>.json`). Self-seeded legal eval: 150 visible
(non-excluded) targets per ctx with same-context L0 coverage; dev-masked L1
builds (`bmbdev-<ctx>-20261124`, picks masked alongside real held-outs) so
predictions simulate the true held-out regime; truth = inverse-variance pool
of the picks' measured sc-kind L0 deltas + z (bulk `norm-mean-diff` stores
excluded — mixed units corrupt the truth vector). Metrics are delta-space
proxies for the BMB DES/PDS/MAE headline.

**Correction:** the harness originally read the evidence slice's `alpha` as a
`de_prob` exponent. In the verified 2026-11-24 evidence slices, `alpha` is
instead the k206b scalar amplitude in `alpha · lfc_hat · de_prob` (for hepg2,
0.023964829742908478; verified directly from the remote npz on 2026-12-15).
The `delta` numbers below are therefore **not a valid measurement of the
shipped effect** for k562/rpe1/jurkat/hepg2 and must not be quoted as such.
The tool has been corrected, but the eval has not been rerun; h1 is the least
affected row because its fallback exponent was 1.0. Historical table preserved
for provenance:

| ctx | pearson med | pearson strong-half | DES@50 | PDS | MAE |
|---|---|---|---|---|---|
| k562 | 0.022 | 0.047 | 0.139 | 0.533 | 0.0368 |
| rpe1 | 0.097 | 0.000 | 0.481 | 0.503 | 0.2662 |
| jurkat | 0.160 | 0.314 | 0.260 | 0.601 | 0.0513 |
| hepg2 | 0.116 | 0.210 | 0.240 | 0.547 | 0.0542 |
| h1 | 0.311 | 0.297 | 0.604 | 0.504 | 0.0202 |

The original interpretation below is retained as a historical record but is
**not current evidence for the shipped bundle**, because its `delta` arm used
the exponent bug corrected above. The `lfc_hat` arm and the cohort-design
lessons remain useful; every `delta`-arm performance claim requires the
corrected harness rerun.

> Historical reading: strong effect-size dependence — jurkat/hepg2/h1 strong
> halves reach pearson 0.21-0.31 (h1 delta arm 0.31 overall, DES 0.60) while
> random weak targets are noise-floor. BMB held-outs are curated strong
> targets, so the strong-half rows are the relevant vcc_score estimate, not
> the medians. Open flags: (2) rpe1 has <20 evaluable picks after sc-kind
> filtering — thin. (3) delta arm on k562 is slightly optimistic (dev picks'
> L2 labels not dropped). DES@50 is encouraging everywhere (0.14-0.60) and
> PDS is above chance in jurkat (0.60) / hepg2 (0.55).

**k562 anomaly analysis 2026-11-25 — cohort lesson stands, shipped-effect
quantification invalidated.** The visible cohort is dominated by
null/unreplicable effects: single-store z-counts are inflated by
pseudoreplication (the L0 manifests warn PSEUDOREP), so "significant" random
GWPS picks are mostly noise-truth. On the 16 replication-verified picks (both
k562 sc stores agree, inter-store pearson med 0.499), the *buggy* delta arm's
pred-vs-truth was **0.181 median** — statistically consistent with the STATE
held-out dev's 0.21, but not a measurement of the final shipped effect.
Per-target: MED9 0.71, HSPE1/PABPC1/POLR2C ~0.35 — well-annotated complex
members transfer best. The methodological lesson stands: stratify future
evals by replication-verified effects, never single-store z-counts. The
quantitative conclusion that cross-context transfer recovers about a third of
the same-context replicable signal is **withdrawn pending rerun** with the
corrected harness.

**Self-hosted hub rehearsal — landed 2026-11-24.** `bmb-hub` ships inside the
public `bmb-eval` package (sqlite state, disk blob store), so the whole hub
runs locally: `bmb-hub serve` + `enroll <task_dir>` (fabricated
`kytos_dev_k562` task, contract.yaml + score.py + genes.txt) + `agent-token`
(mints a real `bmba_…`) + node activation via `POST /v1/enroll/<code>`. The
real `bmb_eval.Client.submit_async` uploaded a slim 234 MB rehearsal bundle
(manifest → signed-URL PUTs → commit → `pending`); a hand-driven node claimed
the job (`GET /v1/node/next`), pulled bundle files by sha256 blob URL, ran the
three real sandbox entries in sequence — `sandbox_entry.predict` →
`sandbox_entry.validate` → `sandbox_entry.score` — and posted
`POST /v1/node/results/<id>`; `Client.status()` shows `done` + metrics.
Caught a real contract bug: `list`-typed outputs must be dicts of named
scalar arrays (`{"gene": [...]}`), not bare lists — `predict.py` patched
accordingly. Working dir `/tmp/bmb_rehearsal/`; hub state `/tmp/bmb_hub_state/`.

**IO spec reconciled from the public task page** (`/tasks/perturbation_suite`,
fetched 2026-11-24): inputs = `row_id, dataset, context, perturbation` (combos
as `A+B`), `modality`, `n_cells`; outputs = `expr` (scorer space:
`normalize_total(target_sum)`+`log1p` per `normalization.json`, bounds [0,20],
in `gene_names.csv` panel order — controls.h5ad is RAW counts) and `de_genes`
(`{"gene": [...]}`, ranked by predicted |log2FC|, may be empty). Family =
`perturbation_suite_v1`; contract ids `pert_<dataset>`; ~40-eval budget;
method.md + training_manifest.json required. `predict.py` rewritten to spec:
`_ctx_of` maps real dataset ids + falls back to the contract id, `_panel`
reindexes onto gene_names.csv, `_control_mean` does per-cell
normalize→log1p→mean, uncovered ctxs (provider_c_brain, lincs) get
control-mean + empty de_genes instead of a crash. Rehearsal re-run on the
corrected adapter: **pearson_mean 0.169, mae 0.017** (12-target subset).
Contact **verified 2026-11-24**: GitHub `dryingpaint` is *melissa du*; live
commit emails on the public repo are `melissa@altera.al` (primary) and
`melissa.duyuan@gmail.com` (fallback). No form, mailto or intake page exists.
Send-ready letter + follow-up plan: `tools/bmb/OUTREACH.md`.

**Dev scores 2026-11-23 (masked L1 `lfc_hat`+`z_hat` fallback, no L2 yet —
predicted delta vs same-context measured delta over held-out STATE targets):**
k562 r=0.155 / rpe1 0.109 / jurkat 0.223 / hepg2 0.198 (median per-target
Pearson over 18.5k genes); top-50 DE-rank overlap 11–16%. Held-out coverage
968/1061/1084/945 all found in the union axis. These are *borrowing-only*
numbers — the masked stores predict held-out targets using evidence from
other cell lines/contexts (the allowed transfer path) with zero same-context
votes.

**cell-eval 0.8.2 dev harness — landed 2026-11-23**
(`tools/modal_bmb_devscore.py`). Feeds per-target mean rows to the real
`MetricsEvaluator` via a shared per-gene baseline B (algebraically cancels —
the evaluator's internal `pert - ctrl` recovers our deltas exactly;
`allow_discrete=True` skips the lognorm-scale gate since L0 units are
store-native norm-mean-diff; `skip_de=True` since DE needs per-cell data).
Real cell-eval metrics on held-out targets (median / mean):

| ctx | n | pearson_delta | mae | disc_score_l1 |
|---|---|---|---|---|
| k562 | 968 | 0.154 / 0.182 | 0.026 / 0.030 | 0.658 / 0.618 |
| rpe1 | 1061 | 0.098 / 0.106 | 0.101 / 0.114 | 0.514 / 0.511 |
| jurkat | 1084 | 0.200 / 0.216 | 0.026 / 0.030 | 0.679 / 0.650 |
| hepg2 | 945 | 0.175 / 0.186 | 0.028 / 0.034 | 0.627 / 0.596 |

h1/norman: no truth slice (h1 store holds only training perts; Norman eval
is the separate seeded-combo path). Still not a vcc_score — DES, PDS and the
per-cell dispersion metrics need held-out single cells + control cells;
the same-context L0 stores hold only aggregated stats.

**Re-sliced off masked L2 and re-scored 2026-11-24 (k206)** — the table
above is the *L1 fallback* interface; the L2 `lfc_cal` slice scores **worse**
than it, and a multiplicative `de_prob` weight scores **better than both**, in
all four contexts. Median held-out Pearson: `lfc_cal` 0.100 / 0.059 / 0.156 /
0.142 → `lfc_hat` 0.151 / 0.099 / 0.206 / 0.187 → `lfc_hat × de_prob`
**0.215 / 0.120 / 0.244 / 0.222** (k562 / rpe1 / jurkat / hepg2), with top-30
DE precision rising in step. Hard DE zeroing (the engine-v2 §7 spec) is
falsified. Numbers, arms and the pre-declaration live in
[`experiments/k206-l3-swap/`](../experiments/k206-l3-swap/); the interface
decision is recorded in `docs/engine-v2-design.md` §5/§7. The bundle builder
must therefore slice `lfc_hat × de_prob`, not `lfc_cal`.

**Shipped 2026-11-24 (k206b).** The store `k205-deset/bmb-<ctx>-20261124` now
carries the measured interface — `effect = lfc_hat × de_prob`, `lfc_cal =
α · effect` with α fitted on *visible* targets (0.0414 / 1.745 / 0.0205 /
0.0240 for k562 / rpe1 / jurkat / hepg2; 0.0327 default). Bundle-path dev
scores through `tools/modal_bmb_devscore.py`, same targets, only the interface
changed: **0.212 / 0.118 / 0.240 / 0.215** (was 0.154 / 0.098 / 0.200 / 0.175),
with mae 0.0262→0.0160, 0.1008→0.0977, 0.0260→0.0195, 0.0282→0.0221. The
weight exponent is confirmed linear (γ=1 wins 3/4 contexts, loses jurkat by
0.001). One trap: `discrimination_score_l1` reads ~0.50 because it is
amplitude-dependent in delta space — not a regression.
(`experiments/k206b-l3-store/`.)

**Exponent-blend intermediate 2026-11-24 — superseded before packaging.**
An intermediate `build_evidence.py` emitted `delta = lfc_hat × de_prob^alpha`
with `alpha` grid-fit on dev truth (k562 1.0, rpe1/hepg2 0.75, jurkat 0.5;
h1 default 1.0). Those fits used scored held-out truth and were explicitly
marked contaminated. k206b corrected the build before the final evidence was
packaged: for the four knockdown contexts the shipped `delta` is instead
`alpha_ctx · lfc_hat · de_prob`, with exponent fixed at 1 and `alpha_ctx`
taken from the visible-target fit in the `bmb-<ctx>-20261124` store. This was
verified directly against the remote packaged hepg2 slice on 2026-12-15:
`alpha = 0.023964829742908478` and
`delta / (lfc_hat · de_prob) = 0.023964829742908478` on sampled finite genes.
The exponent-blend medians sometimes quoted from the intermediate build —
0.214 / 0.130 / 0.262 / 0.231 — are **not current shipped-bundle metrics**.
`tools/bmb/final_model/` was packaged with six contexts and 1.449 GiB of
evidence payloads per the sha256 `bundle_manifest.json` (truth files
excluded), and all contexts passed `smoke_predict.py` at that time.

**Build order (k2NN candidates).** Outreach is a *latency* item, not a blocker —
fire it first because a single-operator shop may take weeks, then work the rest
in parallel:

- **Now, no operator needed:** STATE list fetch + exclusion table (public);
  `exclude_targets` patch + 5 masked L1 rebuilds on Modal (**done**);
  masked L2 retrain (**done** — `bmb_l2`, k562 dropped its 968 held-out
  label rows); `predict.py` written + smoke-tested; Norman combo predictor
  on a self-seeded split (**done**, median r 0.93); **local scoring** —
  cell-eval 0.8.2 delta-metrics on held-out targets (**done**).
- **Needs the operator:** the live task's `contract.json` (per-task outputs/
  limits via `hub.contract()`), `test_inputs.parquet`, `controls.h5ad`,
  `normalization.json`, the seeded exclusions (validation-half picks,
  `norman19_combo` combos, `provider_c_brain` genes), `check_overlap.py`, and
  a `bmba_`/`baseline` token. The final test-half score only ever runs when
  they request it. A *compliant* submission also requires their exclusion
  lists (training on the 66 held-out combos is rule-breaking even if
  accidental). `bmb-eval` itself no longer needs them — it's public; a local
  `dryrun` works once a contract.json is in hand.

## RTX6000 (Dallas grant box) fit

Useful for local development — small scVI/Torch training, feature/ranker fitting,
dry-run `bmb-eval` packaging — but NOT representative of the H100×8 task budget.
Do not cite RTX timings as evidence about a hub run. The Modal/L4 path (AGENTS §3)
remains the external-compute default; Dallas is a free interim substitute for small
jobs only.

## Gate

- [x] Contact the operator about a **baseline-token** reference submission (the API's non-agent lane) — **sent 2026-11-24** to `melissa@altera.al` (verified: `dryingpaint` = melissa du); follow-ups scheduled. Letter + log: `tools/bmb/OUTREACH.md`
- [ ] Pull the live `contract.json` for each perturbation task via `hub.contract()` once a token exists; reconcile `predict.py` columns/normalization against it, then `bmb-eval dryrun` locally (package is public, pip-installable)
- [x] Land public exclusion lists (`data/exclusions/bmb/` — STATE per-line + VCC2025 val) — 2026-11-23
- [x] `exclude_targets` masking in `meta()` + `bmb_meta` orchestrator (`tools/modal_k204_meta.py`) — 2026-11-23
- [x] Verify no cross-target corpus centering at harvest (clean — per-(target,sample) deltas vs same-sample controls) — 2026-11-23
- [x] Run 5 masked L1 rebuilds (`bmb-<ctx>-20261123`) + masked L2 retrains (`k205-deset/bmb-<ctx>-20261123`, AUROC ~0.796, k562 dropped 968 labels) — 2026-11-24
- [x] Bundle builder: `evidence/<ctx>.npz` slices + `*.truth.npz`; Norman combo re-harvest (101 singles + 127 combos) + additive/interaction predictor (median r 0.93 self-seeded) — 2026-11-23
- [x] Local cell-eval 0.8.2 delta-metric scoring on held-out targets (`tools/modal_bmb_devscore.py`) — 2026-11-23
- [x] `package_bundle.py` + `smoke_predict.py` (predict.py contract check incl. expr≥0 fix) — 2026-11-24
- [x] Evidence rebuilt on the k206b store (α · `lfc_hat × de_prob`, visible-fit α)
      and re-scored through the bundle path — 2026-11-24
- [ ] Restore the evidence cache and regenerate `bundle_manifest.json` before
      any future packaging — required again after the 2026-12-15 method-note
      correction
- [ ] Run `bmb-eval dryrun` once a contract.json exists
- [x] Evidence resliced on the k206b scalar interface
      (`delta = alpha_ctx · lfc_hat × de_prob`, visible-fit alpha); the earlier
      exponent blend was an intermediate dev-grid build and is superseded — 2026-11-24, verified 2026-12-15
- [x] Bundle packaged + all 6 ctxs smoke-tested (`tools/bmb/final_model/`, 1.449 GiB evidence cache per sha256 manifest; cache now remote-first) — 2026-11-24
- [x] Self-hosted `bmb-hub` rehearsal — full submit→claim→predict→validate→score→result loop verified; `de_genes` list-shape bug fixed — 2026-11-24
- [x] Refit per-ctx alpha on training-side targets only (k206b: visible-target fit, 0.0414/1.745/0.0205/0.0240) — 2026-11-24
- [ ] Re-fit alpha on the operator's seeded val half once their exclusions arrive (current fit is the honest fallback) — pre-submission
- [ ] Rerun the visible-target harness after its 2026-12-15 alpha-semantics
      correction; do not cite the 2026-11-25 delta-arm table until then
- [ ] Swap in operator's seeded exclusions; run `check_overlap.py` on every training file
- [ ] One validation submission scored before committing hours; keep `final_model/` within the contract's `limits`
