# k215 — does the sign gate replicate in a second context?

Written **2026-11-26, before the run.**

## Why

k214 shipped `a90k300` as the DE recipe **on one context**, and k207e already
showed that a constant fitted in k562 does not transfer to rpe1 (its `pds`
optimum sits at `s ≈ 1`, not 4). The gate has never been tested anywhere but
k562, so before it goes into the store it has to survive rpe1 at rpe1's own
amplitude.

## Design

`--stage sign --context rpe1 --n-targets 150`, amplitude `s = 1` (rpe1's
calibrated point from k207e). Same 6 arms as k212: `base`, `a75`, `a90`,
`a90n2`, `a90k300`, `a90k150`.

**This run cannot produce spans**: rpe1 has no floor/ceiling anchors yet (only
k562 does). It tests the *direction* of the gate's effect, not its span value.

## Predictions

**P1 (instrument).** `base` reproduces k207d's `w-1` exactly: `pds` 0.89195,
`fid` 0.07144, `reach` 0.21870, `jaccard` 0.06576.
*Falsified by any difference at 5 decimals.*

**P2 (the gate replicates where it matters).** `a90k300` beats `base` on `fid`
by **≥ 0.05**. rpe1's base `fid` is only 0.071, so the mechanism must work
against a much weaker direction baseline than k562's 0.434 — if it does, the
gate is a property of the data, not of one context's calibration.
*Falsified if the gain is below 0.02.*

**P3 (unanimity alone is again neutral).** `a90`'s `fid` is within ±0.02 of
`base`, repeating k212's result that the cut is what carries the gain.
*Falsified if `a90` moves `fid` by more than 0.02 either way.*

**P4 (the price is again confined to dead channels).** `a90k300`'s `pds` loses
**≤ 0.03** and its `jaccard` may fall freely. Since rpe1's jaccard (0.066) is
already below the k562 floor, a jaccard loss here is expected to be worth
nothing.
*Falsified if the `pds` loss exceeds 0.03.*

**P5 (rpe1's fid headroom is larger, so the gate should be worth more).**
`a90k300`'s `fid` is **above 0.10** in absolute terms — higher than rpe1 base by
more in relative terms than k562's +19%.
*Falsified if `a90k300`'s fid is ≤ 0.10.*

## Decision rule

If P2 and P4 hold, the gate ships into the store for both contexts with each
context's own amplitude, and the store refit (k207f) becomes: amplitude from
that context's `pds`-optimal sweep, gate fixed at unanimity + top-300. If P2
fails on rpe1, the gate is k562-specific and does **not** enter the store — the
store keeps the plain `lfc_hat × de_prob` interface and the recipe is recorded
as a k562-only finding.
