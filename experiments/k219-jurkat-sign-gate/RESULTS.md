# k219 — the sign gate in jurkat: it loses, and the reason is a channel k562 could not show

> **Correction (k224, 2026-12-15):** the qualitative gate loss is confirmed and strengthened, but the exact means below are schema-v1 clipped diagnostics. Corrected policy means: base **0.3091** versus `a90k300` **−0.0173**. Raw scorer receipts are now tracked in `remote-results/`.


Date 2026-11-26. Predictions in `PREDECLARED.md`, filed before compute.

## Outcome

**The gate does not ship in jurkat.** Anchored mean (span, clamped ≥0, mean of six)
against `experiments/anchors/jurkat-cell-vcc2026.json`:

| arm | mean | pds (span) | fid (span) | reach (span) | jac (span) |
|---|---|---|---|---|---|
| **base** | **0.3382** | 0.8973 (0.919) | 0.3586 (0.491) | 0.3346 (0.282) | 0.1760 (**0.338**) |
| a75 | 0.3329 | 0.9026 (0.932) | 0.3574 (0.489) | 0.3306 (0.277) | 0.1681 (0.299) |
| a90n2 | 0.3319 | 0.9055 (0.940) | 0.3622 (0.496) | 0.3178 (0.262) | 0.1671 (0.294) |
| a90 | 0.3252 | 0.9006 (0.927) | 0.3517 (0.482) | 0.3158 (0.260) | 0.1647 (0.283) |
| a90k300 | 0.3074 | 0.8811 (0.877) | **0.5132 (0.703)** | 0.3201 (0.265) | 0.0940 (**0.000**) |
| a90k150 | 0.2879 | 0.8805 (0.876) | 0.4622 (0.633) | 0.2810 (0.219) | 0.0628 (0.000) |

`fid` behaves exactly as the k212 mechanism predicts — the 300-gene cut lifts it
from 0.359 to 0.513 raw (+43%). But it **costs more than it buys here**, because
it destroys jurkat's `jaccard`: 0.176 → 0.094, i.e. from 0.34 of span to **below
the floor**, where the clamp makes it worth nothing.

## The mechanism: k214's ship verdict was k562-shaped

In k562, `jaccard` sits at the floor (0.14712 vs 0.14667 null) — a dead channel, so
the top-K cut cost it nothing and its `fid` gain was free. **In jurkat the same
channel is alive** (floor 0.107, ceiling 0.312) and the cut drives it below the
floor. The recipe's advantage was never the gate alone: it was the gate plus a
context where the DE-signature channel carried no skill.

This does not overturn k214 (k562's number is still k562's) but it does mean the
recipe **cannot be shipped uniformly**: `a90k300` where `jaccard` is at the floor,
`base` where it is live. That is a per-context decision the harness can now make,
and it is the first thing in this programme that a fixed recipe would get wrong.

## Predictions, scored honestly

- **P1 (`a90k300` fid gain between +0.01 and +0.15) — FALSIFIED, by 0.005.**
  Measured gain is **+0.1546**. It is a boundary call: the qualitative read
  ("helps, but less than k562-scale") is right and the numeric bound was wrong by
  one half of one percent. Recorded as falsified, not rounded into a hold.
- **P2 (interaction: neither component alone reaches half the gain) — HALF
  TESTED.** `a90` alone contributes **−0.007** (nothing, as predicted), but the
  stage has no `k300`-alone arm — my PREDECLARED assumed one that `SIGN_ARMS` does
  not define. The interaction claim therefore remains untested in this context and
  the mis-declaration is recorded here rather than quietly repaired.
- **P3 (`pds` falls by no more than 0.02) — HELD.** 0.8973 → 0.8811 is −0.0162.

## Consequence for the programme

The per-context recipe question (`docs/vcc-2027-program.md` P1) is now concrete:
the gate's value is a function of whether `jaccard` is at its floor, which is a
measured property per context, not a preference. Any 2027 recipe that applies one
gate setting to every context is provably wrong on at least one of our four.

## Reproduce

`modal run tools/modal_k207_cell_score.py --stage sign --context jurkat --n-targets 150`
Arm receipts: `result.json` per arm under
`/kytos-vol/k207-cell-score/score-jurkat-sign-<arm>/`.
