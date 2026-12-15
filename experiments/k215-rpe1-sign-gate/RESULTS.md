# k215 — the sign gate replicates in a second context, and K is context-sized

> **Correction (k224, 2026-12-15):** the raw replication remains valid, but the “ships” inference does not. Corrected policy means: `a90k300` **0.2820** versus same-amplitude base **0.2375**; however ungated `u-2p0` is better at **0.3337**. The original text is retained as the historical record.


Run **2026-11-26**. `--stage sign --context rpe1 --n-targets 150`, amplitude
`s = 1` (rpe1's calibrated point from k207e). Pre-declaration:
[`PREDECLARED.md`](PREDECLARED.md) — **all five predictions held**, the first
clean sweep of the week. Receipts: [`arms/`](arms/).

| arm | `pds` | `fid` | `reach` | `jaccard` | `nmae` | `mse` |
|---|---|---|---|---|---|---|
| base (`w-1`) | 0.89195 | 0.07144 | 0.21870 | 0.06576 | 0.94197 | 0.02485 |
| a75 | 0.90143 | 0.07161 | 0.22276 | 0.06554 | 0.94193 | 0.02485 |
| a90 | 0.90094 | 0.07170 | **0.23103** | 0.06431 | 0.94167 | 0.02483 |
| a90n2 | **0.90550** | 0.07150 | 0.22357 | 0.06348 | 0.94297 | 0.02494 |
| **a90k300** | 0.89884 | 0.18294 | **0.24613** | **0.08739** | 0.94779 | 0.02648 |
| **a90k150** | 0.89955 | **0.20596** | 0.23427 | 0.08491 | 1.00465 | 0.02864 |

## Verdicts — 5/5 held

- **P1 (instrument) — HELD exactly.** `base` reproduced k207d's `w-1` to every
  printed digit (0.8919463087248323 / 0.07144210634857867 /
  0.21869735516469319 / 0.06576133470877243). Third independent confirmation of
  bit-determinism.
- **P2 (the gate replicates) — HELD, and harder than on k562:** `a90k300` gains
  **+0.1115 `fid`** (+156%) against a base of 0.071, versus +0.083 (+19%) on
  k562.
- **P3 (unanimity alone is neutral) — HELD:** `a90` moves `fid` by +0.0003. The
  cut is what carries the gain in both contexts.
- **P4 (no `pds` price) — HELD, and better:** rpe1's `pds` *rises* +0.0069 under
  the gate (k562 lost 0.007).
- **P5 (`fid` > 0.10) — HELD:** 0.18294.

## CORRECTED by k216 — `K` is *not* context-sized once anchored

> The raw-`fid` finding below was superseded within the hour by k216's rpe1
> anchors. Anchored, `a90k300` **0.2675 > a90k150 0.2593** on rpe1 (and 0.2909
> > 0.2652 on k562), because the smaller cut pushes `nmae`/`mse` below their
> floors where they contribute nothing while giving up `reach`/`jaccard` span.
> **`K = 300` is the best measured point in both contexts.** The raw ordering
> below is real and stays on the record; the shipped conclusion is K = 300.
> See [`k216-rpe1-anchors/RESULTS.md`](../k216-rpe1-anchors/RESULTS.md).

## The raw finding (superseded): `K` looked context-sized

On k562 the best cut was **300** (`a90k300` 0.5168 > `a90k150` 0.4625). On rpe1
it is **150** (0.20596 > 0.18294) — the ordering reverses. The mechanism is the
one k214's metric reading predicts: `fid` is a yield over
`max(|pred significant|, N_conf)`, so the right cut tracks the context's
reference-significant count. rpe1's DE sets are smaller than k562's (its
ungated `jaccard` 0.066 vs k562's 0.147, and k207e's rpe1 arms all sit at higher
`mse`), so it wants a smaller asserted set.

**Therefore the recipe is `agree ≥ 0.9` + `K` scaled to the context, not a
fixed 300.** The immediate proxy is the context's predicted DE count at the L2
operating threshold (k205's 22–44 band was a pseudobulk artefact; the measured
per-context DE regime is 69/522/113/183 genes at q<0.05, which brackets both
150 and 300). `K` should be fitted per context from a two-point sweep, exactly
as amplitude is.

## Decision

- **The gate ships for both contexts.** `agree ≥ 0.9` unanimity, top-`K` by
  `agree·|lfc_hat|`, mass-preserving rescale, at each context's own amplitude
  (`s = 4` k562, `s = 1` rpe1) and its own `K` (300 / 150).
- `jaccard` rises here (0.066 → 0.087) rather than collapsing as on k562, which
  is consistent with rpe1's smaller sets: the cut is closer to its `N_conf`.
- Anchors for rpe1 (`context_mean` floor and split-half ceiling) are running as
  a measurement run so this table can be stated in span like k214's.

## Next

1. rpe1 anchors → the same span table k214 produced for k562.
2. `K` as a function of the context's DE-count estimate, fitted on the two
   contexts we have and predicted for the other two.
3. Then the readiness program's P1: the 4-context transfer matrix, with a recipe
   that has now replicated twice.
