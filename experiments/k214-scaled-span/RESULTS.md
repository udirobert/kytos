# k214 — the scaled span: `a90k300` ships, +0.011 on the reconstructed score

> **Correction (k224, 2026-12-15): the ship verdict below is withdrawn.** It relied on diagnostic `expr_mse_unbiased` and an invalid assumption that every channel clipped at zero. The pinned vcc2026 path leaves pds/fid/reach/jaccard unfloored. Corrected schema-v2 policy means: base **0.2769**, `a90k300` **−0.0485**. The original text is retained as the historical record.


Run **2026-11-26**. Two anchors on the same 150 random k562 targets, same pinned
scorer: the floor (`context_mean`, measured in k213) and the **ceiling**
(`replicate`: each target's real cells split in half, one half scored as the
prediction, same control block both sides). Pre-declaration:
[`PREDECLARED.md`](PREDECLARED.md). Receipts: [`result-replicate.json`](result-replicate.json);
anchors are now a tracked artefact at
[`experiments/anchors/k562-cell-vcc2026.json`](../anchors/k562-cell-vcc2026.json).

## Raw

| metric | floor (context_mean) | base (`w-4`) | `a90k300` | **ceiling (replicate)** |
|---|---|---|---|---|
| `pds_cosine` | 0.5258 | 0.8752 | 0.8681 | **0.9301** |
| `fid` | 0.0000 | 0.4337 | 0.5168 | **0.7625** |
| `reach` | 0.0864 | 0.2940 | 0.2761 | **0.9452** |
| `jaccard` | 0.1467 | 0.1471 | 0.0656 | **0.3049** |
| `nmae` | 1.0028 | 1.0121 | 1.8976 | **0.4156** |
| `mse` | 0.00603 | 0.00931 | 0.03075 | **−0.00034** |

## Span — `(raw − floor) / (ceiling − floor)`, lower-is-better flipped

| channel | base | `a90k300` | base (clamped) | `a90k300` (clamped) |
|---|---|---|---|---|
| `pds` | 0.8642 | 0.8467 | 0.8642 | 0.8467 |
| `fid` | 0.5688 | **0.6777** | 0.5688 | **0.6777** |
| `reach` | 0.2417 | 0.2209 | 0.2417 | 0.2209 |
| `jaccard` | 0.0028 | −0.5121 | 0.0028 | 0.0 |
| `nmae` | −0.0160 | −1.5240 | 0.0 | 0.0 |
| `mse` | −0.5149 | −3.8807 | 0.0 | 0.0 |
| **mean of six** | | | **0.2796** | **0.2909** |

**The clamp is the whole decision.** `score_agg_metrics` clamps every channel
score at `≥ 0` and takes the mean (pinned `docs/metrics.md`, §6.1 and the
`score_agg_metrics` paragraph: baseline 0, perfect 1, `clamp_low=None` +
`metric_min=0.0` on the four bounded `vcc2026` members). A channel below the
floor — which is what `a90k300`'s jaccard, nmae and mse are — therefore
contributes **exactly zero**, not a penalty. So `a90k300`'s +0.109 `fid` span is
free, and it nets **+0.0113** on the reconstructed six-member average.

## Verdicts

**P1 — the ceiling is not saturated — HELD.** `fid(replicate)` = 0.7625: below
0.95, well above 0.50. Half the cells per side leaves real headroom, so the
direction channel is neither saturated nor cell-limited.

**P2 — `pds` ceiling ≥ 0.95 — FALSIFIED.** 0.9301. Splitting the *same* cells
does not make two independent populations: library-size structure is shared, so
the replicate is not a perfect ceiling for discrimination. The span is still the
right normalisation; it just means the true `pds` ceiling is higher than 0.93.

**P3 — `a90k300` is a gain on the span — HELD.** `fid` span +0.109 (bar was
+0.10), `pds` span −0.017 (limit was 0.05). **Ship decision: `a90k300`.**

**P4 — floor-level channels stay within ±0.10 of 0 — FALSIFIED, and it matters.**
For `base` they do (jaccard 0.0028, nmae −0.016), which is why k213's verdict
stands. For `a90k300` they go far below the floor (−0.51, −1.52, −3.88). That is
only harmless because the aggregate clamps at zero — a fact we had not read when
k213 was written. k213's "dead channel" wording should be read as "**no-op**
channel: zero above or below the floor, so it cannot be traded for anything, and
cannot penalise us either".

## What this changes

1. **`a90k300` becomes the DE recipe**: unanimity gate (`agree ≥ 0.9`) + 300
   genes by `agree·|lfc_hat|` + mass-preserving rescale, at the calibrated
   amplitude.
2. **Anchors are now a tracked artefact and a rule**: from here every arm table
   reports span, not raw. Three of the six channels cannot move the score at
   all, which redirects effort to the two that can — `pds` (0.86 of span, only
   0.14 left) and `fid` (0.68 of span).
3. **The same engine scores 0.2796 on this harness and 0.138 on the 2026 panel.**
   Different anchors, different contexts, different metric regime — the two are
   not comparable, and the gap is a reason to trust the *ranking* here, not the
   level.

## Caveats

- The replicate half is ~200 cells, thinner than the operator's own replicate
  anchor, so ceilings may be understated and spans correspondingly overstated.
  Direction of any conclusion is unaffected (both compare to the same ceiling).
- One context, one 150-target sample, seed 0. The recipe is not shipped to
  another context until its own sweep exists — k207e showed amplitudes do not
  transfer, and nothing here says the *gate* does either.
- `mse` for the replicate is slightly negative (−0.0003), an unbiased-mse
  artefact of two halves of one population; treat that ceiling as ~0.

## Next

k215: apply `a90k300`'s recipe to rpe1 (its own amplitude) and confirm the
`fid` span gain replicates in a second context before it is written into the
store. Then P1 of the readiness program — the 4-context transfer matrix — starts
from a recipe that has been validated twice, not once.
