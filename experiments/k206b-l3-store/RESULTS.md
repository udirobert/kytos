# k206b — the measured L3 interface is now the shipped store

Run **2026-11-24**. Tool: `tools/modal_k206b_l3_store.py` (Modal CPU,
`MODAL_PROFILE=thepapajams`). Machine-readable: [`facts.json`](facts.json);
acceptance dumps [`k562.json`](k562.json) · [`rpe1.json`](rpe1.json) ·
[`jurkat.json`](jurkat.json) · [`hepg2.json`](hepg2.json); bundle-path scorer
output [`devscore/`](devscore/). Amplitudes: [`DEFAULT.json`](DEFAULT.json).

## What shipped

For each masked context, `k205-deset/bmb-<ctx>-20261124/stats.npz`:

```
effect  = lfc_hat * de_prob          # dense, every gene kept, weighted (k206)
lfc_cal = alpha_ctx * effect         # shipped amplitude-calibrated effect
alpha   = sum(p*t)/sum(p*p) over VISIBLE (non-held-out) targets of that context
```

Downstream consumers keep working unchanged: `lfc_cal` is still the key they
read, it now carries the measured interface instead of the retired EB
shrinkage. A context with no visible measured targets falls back to
`DEFAULT.json` (median of the fitted set, 0.0327).

| ctx | α | gate | bundle-path Pearson (before → now) | mae |
|---|---|---|---|---|
| k562 | 0.041446 | pass | 0.154 → **0.2119** | 0.0262 → 0.0160 |
| rpe1 | 1.7452 | pass | 0.098 → **0.1184** | 0.1008 → 0.0977 |
| jurkat | 0.020529 | pass | 0.200 → **0.2403** | 0.0260 → 0.0195 |
| hepg2 | 0.023965 | pass | 0.175 → **0.2154** | 0.0282 → 0.0221 |

"before" is the 2026-11-23 bundle numbers (`docs/biomodelbench.md`), measured
through the same `tools/modal_bmb_devscore.py` path; the gain is the interface
swap, not a change of scorer.

## Acceptance gate (all four contexts)

- `effect` reconstructed from the L1/L2 inputs **bit-identically**:
  `max |diff| = 0.0`.
- `lfc_cal` equals `alpha * effect`: `max |diff| = 0.0`.
- α recomputed inside the gate matches the stored value to ~1e-9.
- shipped Pearson reproduces the k206 `hat_soft` arm to ~1e-6 (same math,
  independent code path).

## Weight exponent sweep (γ in `lfc_hat * de_prob**γ`)

| ctx | γ=0.5 | γ=1 (shipped) | γ=1.5 |
|---|---|---|---|
| k562 | 0.1879 | **0.2148** | 0.2067 |
| rpe1 | 0.1177 | **0.1205** | 0.1165 |
| jurkat | **0.2452** | 0.2441 | 0.2319 |
| hepg2 | 0.2198 | **0.2221** | 0.2167 |

γ=1 wins three of four and loses jurkat by 0.001. **The linear weight stays** —
there is no exponent to tune here.

## Correction to k206

The α values reported in `experiments/k206-l3-swap/RESULTS.md` (0.033 / 0.022 /
0.022 / 3.6) were fitted on **held-out** rows: the harness passed the eval rows
into the amplitude fit. That inflates mae in a flattering direction and makes
the amplitudes non-shippable. Every Pearson number in k206 is scale-invariant
and stands; the amplitudes do not. The honest visible-fit values are the α
column above (k562 0.0414, rpe1 1.745, jurkat 0.0205, hepg2 0.0240).
`tools/bmb/build_evidence.py` briefly carried a grid fit on held-out truth for
the same reason — it is now a printed diagnostic only, and the shipped `delta`
takes the store's visible-fit α.

## Known limits

- **`discrimination_score_l1` is not comparable across amplitudes.** The
  bundle-path score reads ~0.50 after α scaling where the previous build read
  0.56–0.68. That is the metric's amplitude dependence (k206 measured it
  directly: identical ranking, α rescale, 0.655 → 0.500), not a regression.
- α is a *single scalar per context*. It fixes scale, not per-target
  amplitude; per-target calibration is L4 territory and deliberately unbuilt.
- Still a delta-space harness. A real `vcc_score` needs per-cell held-out
  cells + control cells, which the same-context L0 stores do not hold.

## Next

- Refit `predict.py`'s contract columns against a live `contract.json`
  (operator-gated), then `bmb-eval dryrun` on the packaged bundle.
- Bundle evidence is rebuilt on the new store (`build_evidence.py --date
  20261124`); `bundle_manifest.json` should be regenerated before packaging.
