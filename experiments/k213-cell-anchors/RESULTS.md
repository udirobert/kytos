# k213 — the context-mean floor: we have two live channels, not six

Run **2026-11-26**. Tool: `tools/modal_k207_cell_score.py --stage score --arm
null` (new `null` arm: predict the control distribution for every target — the
operator's own `context_mean` baseline). k562, the same **150 random held-out
targets**, pinned `vcc2026` scorer. Receipt:
[`result-null.json`](result-null.json).

Same-target comparison against the arms already measured in k207c/k211/k212:

| metric | **null (context mean)** | base (`w-4`) | `a90k300` | ours vs floor |
|---|---|---|---|---|
| `pds_cosine` | 0.5258 | 0.8752 | 0.8681 | **+0.349** — real signal |
| `fid` | **0.0000** | 0.4337 | **0.5168** | **+0.434 / +0.517** — real signal |
| `reach` | 0.0864 | 0.2940 | 0.2761 | **+0.208 / +0.190** — real signal |
| `jaccard` | **0.1467** | 0.1471 | 0.0656 | **+0.0004 — exactly the floor** |
| `nmae` | **1.0028** | 1.0121 | 1.8976 | **+0.009 — floor (1.0 is no-skill)** |
| `mse` | **0.00603** | 0.00931 | 0.03075 | **−0.0033 — worse than the floor** |

## What this says

1. **`pds`, `fid` and `reach` are informative.** `fid`'s floor is a hard **0.0**,
   so base's 0.4337 and `a90k300`'s 0.5168 are entirely signal; `pds` clears its
   floor by 0.35; `reach` by ~0.19–0.21.
2. **`jaccard` is worthless as we ship it.** The context-mean arm — which knows
   nothing about the target — scores **0.14667** against our **0.14712**. A
   difference of 0.0004. Everything k211/k212 measured about jaccard was noise
   around a floor artefact of Wilcoxon calls on 400 cells vs 40–400 real cells.
   That also explains the 2026 panel's `jac` 0.0015: it is the floor there.
3. **`nmae` is also at the floor.** 1.0 is definitionally no-skill; base is
   1.0121, and `a90k300`'s 1.8976 is *worse than knowing nothing*. Our effect
   magnitudes are not calibrated better than zero.
4. **`mse` is worse than the floor.** The context-mean arm gets 0.00603; base
   0.00931, `a90k300` 0.03075. Predicting controls beats our predictions on the
   expression channel.

## This inverts the k212 verdict

k212 judged `a90k300` as "three channels paid for one" and left the trade
undecided. With the floor measured, **three of those channels have no
information to lose**: giving up jaccard (−0.081), nmae (+0.885) and mse
(+0.021) costs nothing that was ever above no-skill, while `fid` gains **+0.083
over base and +0.517 over the floor**. On any monotone scaling of these
channels, `a90k300` is not a trade — it is a gain on the strongest channel we
own, paid with floor-level components.

The honest caveat: nmae and mse are scored as *penalties* when they are worse
than the anchor, so `a90k300`'s 1.90 nmae and 0.031 mse may still subtract more
than the fid gain adds. That is exactly the arithmetic cell-eval2's scaled span
exists to settle, and it is the next measurement — not another arm sweep.

## What we now know about the six channels

| channel | status | headroom |
|---|---|---|
| `pds_cosine` | **live**, 0.875 vs floor 0.526 | 0.474 to a hypothetical ceiling |
| `fid` | **live**, 0.517 vs floor 0.0 | best measured; unknown ceiling |
| `reach` | **live**, 0.294 vs floor 0.086 | 0.71 to a hypothetical ceiling |
| `jaccard` | **dead** (at floor) | needs a different mechanism, not a knob |
| `nmae` | **dead** (at no-skill 1.0) | magnitude calibration, not direction |
| `mse` | **below floor** | generator/control fit, not the effect |

Which is the same shape as the 2026 panel result: our final scored `pds` 0.600
and `fid` 0.0355 carried the entry; `jac` 0.0015 and `nmae` 0.105 were floor
components.

## Next

**k214 — the scaled span.** Build the operator's anchor pair on this harness
(`context_mean` = 0, a same-cell-type replicate = 1) and score base vs
`a90k300` on the *scaled* six, so the shipping decision is made on the metric
the competition actually uses rather than on raw values. Only then does
`a90k300` (or a fid-maximal variant of it) become shippable.
