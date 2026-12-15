# k220 / k221 — hepg2: amplitude sweep and anchors (the fourth context)

> **Correction (k224, 2026-12-15):** the `s=4` aggregate verdict below is schema-v1 and withdrawn. Corrected schema-v2 best is **`u-2p0` 0.3052**; `w-4p0` is 0.2711 and `u-4p0` 0.2064. Raw scorer receipts are now tracked in `remote-results/` and in `../k221-hepg2-anchors/remote-results/`.


Date 2026-11-26. Predictions in `k220-hepg2-context/PREDECLARED.md`; the anchor arms
are declared `measurement_only` in `k221-hepg2-anchors/facts.json`.

## Outcome

**hepg2's optimum is `s = 4` too, and it is the first context where dense (`u`) edges
out weighted (`w`)** — by 0.0016, i.e. a tie in practice.

| arm | mean (span) | pds | fid | reach | jac | nmae | mse |
|---|---|---|---|---|---|---|---|
| **u-4.0** | **0.3282** | 0.853 | **0.838** | 0.259 | 0.019 | 0.000 | 0.000 |
| w-4.0 | 0.3266 | **0.945** | 0.678 | 0.227 | **0.110** | 0.000 | 0.000 |
| u-2.0 | 0.3153 | 0.859 | 0.763 | 0.246 | 0.024 | 0.000 | 0.000 |
| w-2.0 | 0.2886 | 0.945 | 0.474 | 0.192 | 0.120 | 0.000 | 0.000 |
| u-1.0 | 0.2863 | 0.859 | 0.507 | 0.205 | 0.091 | 0.056 | 0.000 |
| w-1.0 | 0.2287 | 0.937 | 0.215 | 0.127 | 0.062 | 0.030 | 0.000 |
| u-0.5 | 0.2024 | 0.857 | 0.154 | 0.160 | 0.000 | 0.043 | 0.000 |
| w-0.5 | 0.1850 | 0.931 | 0.069 | 0.075 | 0.015 | 0.020 | 0.000 |
| w-0.25 | 0.1711 | 0.912 | 0.027 | 0.058 | 0.021 | 0.008 | 0.000 |
| u-0.25 | 0.1706 | 0.857 | 0.044 | 0.078 | 0.023 | 0.021 | 0.000 |

Floor `context_mean` / ceiling split-half replicate: pds 0.501→0.886, fid 0.000→0.695,
reach 0.140→0.941, jac 0.073→0.338, nmae 1.011→0.509, mse 0.0168→−0.0015.
Anchors: `experiments/anchors/hepg2-cell-vcc2026.json`.

## Predictions, scored honestly

- **P1 (weighted optimum at `s ≥ 2`) — HELD.** Weighted peaks at the top of the
  grid (`w-4.0` 0.3266), so hepg2 joins k562 and jurkat; rpe1 remains the only
  low-amplitude context.
- **P2 (pds range < 0.05 in both interfaces) — HELD.** 0.0126 weighted, 0.0023
  dense. **Four contexts and eight interfaces now agree**: amplitude does not move
  the direction channel, it moves everything else.
- **P3 (ungated weighted fid at the optimum stays under 0.30) — FALSIFIED.**
  `w-4.0` posts **0.4712** raw (0.678 of span) and dense `u-4.0` **0.5821** (0.838).
  hepg2 behaves like jurkat, not like k562: its consensus signal is already
  sign-accurate, so the k212/k219 story ("gate buys fid where the baseline is
  weak") needs a per-context baseline to be meaningful.

## Cross-context picture after four contexts

| context | best anchored arm | mean | operating `s` | fid span there | jaccard state |
|---|---|---|---|---|---|
| k562 | a90k300 + gate | 0.2909 | 4 (weighted) | 0.678 | at floor (dead) |
| rpe1 | a90k300 + gate | 0.2675 | 1 (weighted) | 0.223 | live (0.211 floor→ceil) |
| jurkat | base, no gate | 0.3382 | 4 (weighted) | 0.491 | **live, and the gate kills it** |
| hepg2 | u-4.0 / w-4.0 | 0.3282 | 4 (both) | 0.838 / 0.678 | live (0.11) |

Two things this table says that no single-context run could:

1. **The operating amplitude clusters at `s = 4`** (3 of 4 contexts) even though
   the store constants are per-context — so a 2027 default of `s = 4` is defensible
   and rpe1-like behaviour must be *detected*, not assumed.
2. **The gate's value is a property of the context's jaccard channel.** Where that
   channel is at its floor (k562), cutting DE genes is free and `fid` rises; where
   it is live (jurkat), the same cut is a net loss. Any uniform recipe is wrong
   somewhere.

## Caveats

- Sample is 150 random targets per context; the harness is cell-eval2 `vcc2026` on
  CPU `pdex`, which we have shown is bit-stable across repeats but is still a proxy
  for the challenge's own run.
- hepg2's `u` win is 0.0016 — treat it as a tie and prefer `w` (it wins on three
  channels: pds, reach, jaccard) unless a later run separates them.

## Correction (2026-11-26, from the k222 store audit)

The source used here was **one pooled donor**, not a per-context delta store: all
four `bmb-<ctx>` L1 stores pool the same 25 L0 sources and differ only by a 1-9
target mask (`experiments/k222-transfer-matrix/STORES-AUDIT.md`). So these numbers
are "the pooled public consensus predicts this cell line's held-out cells", which
is the challenge-relevant question, and **not** evidence of in-context transfer.
