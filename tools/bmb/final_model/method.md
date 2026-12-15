# Kytos engine-v2 — perturbation suite method note

## Model

`expr` = per-context control mean (per-cell `normalize_total(target_sum)`
+ `log1p` over the shipped raw-counts `controls.h5ad`, per
`normalization.json`) + a calibrated L1 consensus delta, emitted in the
scorer's log1p space on the `gene_names.csv` panel order, clipped [0, 20]:

- **L0 evidence stores**: per-(target, gene) LFC/SE/z harvested from
  25 public knockdown Perturb-seq datasets (Kytos k201/k202 corpus,
  `experiments/k201-evidence-l0`, `k202-evidence-harvest`). Every
  store carries provenance (source file, units, se_kind, assay).
- **L1 consensus**: precision-weighted meta-analysis (k204). z pooled
  DerSimonian–Laird across all included stores; LFC pooled
  fixed-effect-IV only within `lfc_kind` groups.
- **L2 calibration**: GBM DE-set head (k205) producing `de_prob`. The
  effect shipped for the knockdown contexts is
  `alpha_ctx · lfc_hat · de_prob` (dense, weighted, every gene kept), with
  the `de_prob` exponent fixed at 1. For k562/rpe1/jurkat/hepg2, `alpha_ctx`
  is a scalar amplitude fitted only on visible, non-held-out targets of that
  context (k206b); where no such visible-target fit exists, the amplitude is
  the conservative default 1.0. This is
  **not** the EB-shrunk `lfc_cal` the first build used, which k206 measured
  as a regression against the unshrunk consensus in all four contexts
  (`experiments/k206-l3-swap/RESULTS.md`), and it is not a hard DE gate:
  zeroing keeps 1–2 genes per target and collapses the correlation.
- **Held-out masking**: for each evaluation context, every
  context-matching source store's rows for that context's held-out
  perturbation genes are dropped *before* L1 pooling. The same genes
  remain live in other contexts' stores — exclusions are applied per
  (dataset, context, gene), never globally.
- `de_genes` = `{"gene": [...]}` — top-50 genes ranked by predicted |delta|,
  with the perturbed gene(s) seeded first (the KD/OE target is nearly always
  significant in these screens).
- **Neighbor transfer**: for held-out targets whose same-context rows are
  masked, STRING partners (combined score ≥0.7, top-5) still carry
  same-context measurements in the masked L1 store. `neighbor_delta` is the
  score-weighted mean of partner `lfc_hat` rows (partner self-KD coordinate
  masked); the shipped effect blends `0.85·delta + 0.15·neighbor_delta`
  (mild-neighbor prior — dev diagnostic confirmed w* ∈ [0.7, 1.0]).
- **Self-KD prior**: a held-out target's own knockdown coordinate is absent
  from borrowed evidence; `self_kd_med` (median measured self-effect of
  covered targets in that ctx's masked store, ≈ −0.07) is added at the
  target's own gene coordinate.
- **norman19_combo**: activation/overexpression screen, kept out of the KD
  consensus; `delta(A_B) = lfc(A) + lfc(B) + 0.5·mean(interaction
  residual of A/B with their other partners)` from a combo-aware harvest
  (101 singles + 127 combos). Self-seeded dev eval: median per-target
  Pearson ≈ 0.93 on held-out combos.

No perturbation-trained pretrained checkpoints are used; no forbidden
models (STATE/GEARS/PIE/scGPT-perturbation/etc.). Inference is
CPU-only table lookup + vector arithmetic.

## Compliance

- Training inputs: public datasets only (see `training_manifest.json`
  for the store list and per-store SHA256 of `stats.npz` inputs).
- Exclusion lists: `data/exclusions/bmb/` in the Kytos repo —
  STATE per-line held-out lists (public, Arc preprint supp) +
  VCC 2025 validation genes; BMB-seeded splits (norman19_combo,
  provider_c_brain, ~10% per-line seeded val genes) pending the
  operator's `bundle/exclusions/` — to be swapped in before final
  submission and re-verified with `check_overlap.py`.
