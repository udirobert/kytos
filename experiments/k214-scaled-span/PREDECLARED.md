# k214 — the scaled span: floor → replicate, and whether `a90k300` ships

Written **2026-11-26, before the run.**

## Why

k213 measured the floor (`context_mean`) and found that only `pds`, `fid` and
`reach` carry signal; `jaccard` sits *at* the floor, `nmae` at no-skill, `mse`
*below* the floor. But every arm so far has been compared on **raw** values, and
k208 taught us (in delta space) that a raw metric without its ceiling cannot rank
arms. cell-eval2's own scaled span is `context_mean` → **measured replicate**;
we have never built the second anchor.

## Design

Two new arms on the same 150 random k562 targets, same pinned scorer:

- `null` — already measured (k213): `pds` 0.5258, `fid` 0.0000, `reach` 0.0864,
  `jaccard` 0.14667, `nmae` 1.0028, `mse` 0.00603.
- **`replicate`** — the new arm: for each target, split its real cells into two
  disjoint halves (seeded), score one half as the prediction against the other
  half as the real matrix, with the same control block on both sides. This is a
  *measured replicate*, not another model: it is the ceiling the metric family
  can reach on this cell count.

Then every arm is re-expressed as `(raw − floor) / (ceiling − floor)`.

## Predictions

**P1 (the ceiling is not 1.0).** The split-half replicate's `fid` is **below
0.95** and its `reach` below 1.0, because 200 cells per half is thin and the
scorer's purity floor is a hard gate. If `fid(replicate)` were ≥ 0.99 the metric
would be saturated and useless as a target; if it is < 0.5 we are cell-limited,
not model-limited.
*Falsified if `fid(replicate)` ≥ 0.99 or < 0.50.*

**P2 (`pds` ceiling).** `pds` for the replicate is **≥ 0.95** — discriminating a
target from controls is easy when the two halves are the same population, so
`pds` should be the most saturated channel. *Falsified if < 0.90.*

**P3 (`a90k300` is a gain, not a trade, on the span).** On the span-normalised
six, `a90k300` beats base on `fid` by **≥ 0.10 of span** and does not lose more
than 0.05 of span on `pds`. This is the ship decision.
*Falsified if the span `fid` gain is < 0.10 or the span `pds` loss exceeds 0.05.*

**P4 (floor-level channels stay floor-level on the span).** `jaccard` and `nmae`
spans for every model arm are within ±0.10 of 0.0, i.e. indistinguishable from
the context-mean baseline once normalised. If they are not, k213's "dead
channel" verdict was an artefact of raw scale and must be retracted.
*Falsified if any model arm's span exceeds ±0.10 on either.*

## Decision rule

If P3 holds, `a90k300` becomes the shipping recipe for the DE family, the
`anchors.json` file becomes a tracked artefact, and every subsequent arm table
reports span values. If P3 fails, base stays and the sign gate is recorded as a
diagnostic that does not earn a ship slot.
