# k220 — hepg2 amplitude sweep (the fourth context)

Filed **before** compute. Run dir `experiments/k220-hepg2-context/`.

## Why

hepg2 is the last of the four contexts with a store but no cell-level number.
Its prep is done and verified (145,473 x 9,624 cells x genes, 945 held-out
targets present, 150 kept, axis overlap 9,024 with the store), but its amplitude
is still the placeholder `s = 1.0`. Amplitude has never been inheritable:
k562 wants `s = 4` weighted, rpe1 wants `s = 1`, and jurkat (k218) wants `s = 4`
again. hepg2 gets its own grid before any of its arms are quoted.

## Predictions

**P1 (hepg2's weighted optimum sits at `s ≥ 2`).** Two of three measured contexts
put the weighted optimum at the top of the grid; rpe1 is the outlier. *Falsified*
if the weighted anchored mean peaks at `s = 0.25` or `0.5`, which would make
hepg2 a second low-amplitude context and break the "most contexts want s≈4" read.

**P2 (pds range < 0.05 across the grid, in both interfaces).** Every context so
far has been amplitude-flat on direction (0.012 k562, 0.004 rpe1, 0.013 jurkat).
*Falsified* if either the weighted or the dense pds series spans ≥ 0.05, which
would make hepg2 the first context where amplitude moves direction.

**P3 (jurkat's fid advantage does not repeat: hepg2's ungated fid at the optimum
stays below 0.30 weighted).** jurkat's store is unusually sign-accurate (0.359
weighted at `s=4`); k562 sits at 0.434 raw with `s=4` weighted... *Falsified* if
hepg2's weighted fid at the best amplitude is ≥ 0.30, i.e. hepg2 behaves like
jurkat rather than like k562.

## Read rules

- Anchors are not measured yet for hepg2: this run establishes the axis only.
  No arm may be called a winner against k562/rpe1 means until a null floor and a
  replicate ceiling exist for hepg2 (k221).
- `w` vs `u` is read per amplitude, never pooled.

## Cost

10 scoring arms on the pinned CPU image, same footprint as k218's sweep.
