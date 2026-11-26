# k218 — jurkat in the cell-level harness, and its count-domain amplitude

Filed **before** any compute. Run dir: `experiments/k218-jurkat-context/`.

## Why

`docs/vcc-2027-program.md` P1 needs a transfer matrix over four contexts, and
only k562 (k207c/d) and rpe1 (k207d/e, k215, k216) have real cell-level numbers.
jurkat and hepg2 have L1/L2 stores but have never been scored against real cells
in this harness. Amplitude cannot be inherited: k207b found k562 wants `s≈2–4`
weighted, k207e found rpe1 peaks at `s≈1`, and the store's α is a delta-space
constant that does not predict the count-domain amplitude in either context.
So jurkat gets the same treatment: prep, then a sweep, before any arm claim.

**What is new in the code for this run** (multi-context prep, `tools/
modal_k207_cell_score.py`): jurkat/hepg2 read a volume-local raw file, take the
perturbation from `gene_name`, and detect controls from the `is_control`
boolean rather than sniffering label strings.

## Facts that set the expectations

- k562 grid {0.25…4} weighted: pds 0.887→0.875, i.e. pds is nearly flat in
  amplitude while mse and fid are not.
- rpe1 grid {0.25, 0.5, 1, 2}: pds 0.8876 / 0.8896 / 0.8919 / 0.8903 — interior
  maximum at `s=1`, total pds range 0.004.
- jurkat's store α is 0.020529 (delta-space); treated as a placeholder only.

## Predictions

**P1 (jurkat's pds optimum is interior, 0.5 ≤ s ≤ 2).** The grid is
`0.25,0.5,1,2,4`, so an interior peak means argmax is not at index 0 or 4.
*Falsified* if the weighted pds series is monotone over the grid (peak at
`s=0.25` or `s=4`), which would say the sweep should be widened outward.

**P2 (pds is amplitude-insensitive: range < 0.05 across the whole grid).** Two
contexts have now shown pds flat in amplitude (0.012 k562, 0.004 rpe1). Jurkat
matching that makes the amplitude axis a non-lever for the direction channel a
third time. *Falsified* if weighted pds spans ≥ 0.05 across `s=0.25…4`, which
would make jurkat the first context where amplitude moves direction.

**P3 (fid stays under 0.15 at every amplitude).** The sign gate is what lifts
fid (k212 k562 0.434→0.517, k215 rpe1 0.071→0.183); amplitude alone should not
produce correct-sign yield. *Falsified* if any unweighted or weighted arm
reaches fid ≥ 0.15 without the gate, since that would mean jurkat's signal is
already sign-accurate and the gate has little to add there.

## Read rules

- Rank nothing on raw metrics. These numbers anchor only when the null and
  replicate arms run (a later k-number); until then this run establishes a
  single axis, amplitude, and one context's baseline.
- `w` (de_prob weighting) vs `u` (dense) is read per amplitude, never pooled.
- A grid point whose cell-eval2 run fails is reported as failed, not omitted.

## Cost

One prep (volume-local read, no download) + 10 scoring jobs on the CPU `pdex`
image, same footprint as the rpe1 sweep (k207e).
