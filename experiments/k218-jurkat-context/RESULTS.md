# k218 — jurkat: prep, amplitude sweep, anchors

> **Correction (k224, 2026-12-15):** the aggregate amplitude verdict below is schema-v1 and superseded. Recovered raw scorer receipts are now tracked in `remote-results/`; corrected schema-v2 best is **`u-2p0` 0.3352**, not `w-4p0` (**0.3091**). Raw pds/fid observations remain valid.


Date 2026-11-26. Predictions filed in `PREDECLARED.md` before any compute.

## Outcome

jurkat is now a scored context. Its anchored best is **0.3382 at `s=4` weighted** —
above k562 (0.2909) and rpe1 (0.2675) — and the amplitude grid says the operating
point matches **k562's**, not rpe1's.

| arm | mean (span, clamped ≥0) | pds | fid | reach | jac | nmae | mse |
|---|---|---|---|---|---|---|---|
| w-4.0 | **0.3382** | 0.9187 | 0.491 | 0.282 | 0.338 | 0.000 | 0.000 |
| u-2.0 | 0.3352 | 0.851 | 0.726 | 0.296 | 0.025 | 0.114 | 0.000 |
| u-4.0 | 0.3351 | 0.848 | 0.821 | 0.342 | 0.000 | 0.000 | 0.000 |
| u-1.0 | 0.2751 | 0.849 | 0.282 | 0.267 | 0.136 | 0.116 | 0.000 |
| w-2.0 | 0.2736 | 0.915 | 0.279 | 0.225 | 0.183 | 0.039 | 0.000 |
| w-1.0 | 0.2286 | 0.909 | 0.123 | 0.161 | 0.134 | 0.045 | 0.000 |
| u-0.5 | 0.2012 | 0.849 | 0.102 | 0.170 | 0.022 | 0.064 | 0.000 |
| w-0.5 | 0.1993 | 0.911 | 0.069 | 0.112 | 0.082 | 0.022 | 0.000 |
| w-0.25 | 0.1753 | 0.886 | 0.036 | 0.082 | 0.030 | 0.018 | 0.000 |
| u-0.25 | 0.1720 | 0.840 | 0.042 | 0.114 | 0.010 | 0.026 | 0.000 |

Floor `context_mean` / ceiling split-half replicate: pds 0.538→0.929, fid 0.000→0.730,
reach 0.095→0.944, jac 0.107→0.312, nmae 1.004→0.482, mse 0.0064→−0.0013.
Anchors: `experiments/anchors/jurkat-cell-vcc2026.json`.

## Predictions, scored honestly

- **P1 (interior pds optimum) — FALSIFIED.** Weighted pds rises monotonically
  (0.8844 → 0.8973) and peeks at the grid edge `s=4`. Unweighted peaks at 2.0 on a
  0.004 range, which is noise, not a peak.
- **P2 (pds range < 0.05) — HELD.** 0.0129 weighted, 0.0044 unweighted. Three
  contexts now agree that amplitude does not move direction.
- **P3 (fid < 0.15 without the sign gate) — FALSIFIED.** Unweighted fid reaches
  0.5996 at `s=4`. jurkat's own consensus signal is far more sign-accurate than
  k562's (base 0.434) or rpe1's (0.071); the gate's headroom here is smaller.

## What went wrong first

The refs store genes **positionally** (`"0"`, `"1"`, …) with the symbol in
`var['gene_name']`, while the L1/L2 stores are symbol-keyed. The first prep
therefore wrote a file whose axis overlapped the store in **0 of 8,882 genes**, and
all ten arms aborted with `no target produced a usable effect` — a silent zero,
not an error. Fix: prep promotes `gene_name` to the index (1 duplicate resolved by
`make_index_unique`), the axis then meets the store at **8,284** genes, and
`--stage diag` now reports `gene_axis_overlap` so the failure cannot recur quietly.

## Reading rules carried forward

- jurkat's `nmae` and `expr_mse` are below floor at every amplitude: the anchored
  mean is an average over four live channels, exactly as in k562 (k213). Do not
  compare a four-channel mean to a six-channel one across contexts.
- `w` beats `u` on pds (+0.05) and jaccard (+0.16 at s=4) but loses fid badly
  (0.491 vs 0.821 of span). Weighting buys direction sharpness at the cost of
  sign yield — the same trade seen in k562, now with a much larger fid gap because
  jurkat's baseline is stronger.
- Next: the k212 sign gate at `s=4` on this context, to see whether `a90k300`
  still adds when the baseline is already sign-accurate.

## hepg2 prep (same code path, data only)

hepg2's ref needs no axis promotion (var_names are already symbols): 145,473 x
9,624, 945 held-out targets present, 150 kept, controls `non-targeting`, and the
axis meets the store at **9,024/9,624** genes. Its amplitude is still the
placeholder `1.0` -- k207b/e and k218 have each found a different operating point,
so it must be swept before any hepg2 arm is quoted.

## Correction (2026-11-26, from the k222 store audit)

The source used here was **one pooled donor**, not a per-context delta store: all
four `bmb-<ctx>` L1 stores pool the same 25 L0 sources and differ only by a 1-9
target mask (`experiments/k222-transfer-matrix/STORES-AUDIT.md`). So these numbers
are "the pooled public consensus predicts this cell line's held-out cells", which
is the challenge-relevant question, and **not** evidence of in-context transfer.

## Cost

One prep (volume-local read, 1.3 GB, no download), 10 sweep arms, 2 anchor arms,
plus the hepg2 prep above.
