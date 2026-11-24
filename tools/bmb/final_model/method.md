# Kytos engine-v2 — perturbation suite method note

## Model

`expr` = per-context control mean (computed from the shipped
`controls.h5ad`) + a calibrated L1 consensus delta:

- **L0 evidence stores**: per-(target, gene) LFC/SE/z harvested from
  25 public knockdown Perturb-seq datasets (Kytos k201/k202 corpus,
  `experiments/k201-evidence-l0`, `k202-evidence-harvest`). Every
  store carries provenance (source file, units, se_kind, assay).
- **L1 consensus**: precision-weighted meta-analysis (k204). z pooled
  DerSimonian–Laird across all included stores; LFC pooled
  fixed-effect-IV only within `lfc_kind` groups.
- **L2 calibration**: GBM DE-set head (k205) producing `de_prob`. The
  effect shipped is `lfc_hat × de_prob^alpha` (dense, weighted, every gene
  kept) with a per-context shrinkage exponent alpha ∈ [0.5, 1.0] — **not** the
  EB-shrunk `lfc_cal` the first build used, which k206 measured as a
  regression against the unshrunk consensus in all four contexts
  (`experiments/k206-l3-swap/RESULTS.md`). Hard DE zeroing is also
  falsified: it keeps 1-2 genes per target and collapses the correlation.
- **Held-out masking**: for each evaluation context, every
  context-matching source store's rows for that context's held-out
  perturbation genes are dropped *before* L1 pooling. The same genes
  remain live in other contexts' stores — exclusions are applied per
  (dataset, context, gene), never globally.
- `de_genes` = genes ranked by |effect| × de_prob, effect = `lfc_hat × de_prob`.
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
