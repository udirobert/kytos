# k212 — cross-source sign unanimity buys `fid`, not `reach`

Run **2026-11-26**. Tool: `tools/modal_k207_cell_score.py --stage sign` (new
`agr_min` / `min_sig` knobs). k562, 150 random held-out targets, amplitude fixed
at `s = 4`, pinned `vcc2026` scorer. Pre-declaration and its defect amendment:
[`PREDECLARED.md`](PREDECLARED.md). Receipts: [`arms/`](arms/).

Gate = keep only genes whose **significant sources agree on the sign**
(`agree = max(votes_pos, votes_neg) / (votes_pos + votes_neg)`), zero the rest,
rescale so `Σ|effect|` is unchanged. `a90` = 90% source unanimity, `a90n2` adds
"at least 2 sources called it", `a90k*` adds a top-K cut ranked by
`agree · |lfc_hat|`.

| arm | `pds` | `fid` | `reach` | `jaccard` | `nmae` | `mse` |
|---|---|---|---|---|---|---|
| base | 0.8752 | 0.4337 | 0.2940 | **0.1471** | **1.012** | **0.00931** |
| a75 | 0.8859 | 0.4154 | **0.3143** | 0.1394 | 1.016 | 0.00923 |
| a90 | **0.8860** | 0.4254 | 0.3035 | 0.1443 | 1.016 | 0.00916 |
| a90n2 | 0.8847 | 0.4012 | 0.2559 | 0.1352 | 1.023 | 0.00897 |
| **a90k300** | 0.8681 | **0.5168** | 0.2761 | 0.0656 | 1.898 | 0.03075 |
| a90k150 | 0.8503 | 0.4625 | 0.2426 | 0.0561 | 2.251 | 0.03633 |

## Verdicts

**P1 — instrument — HELD to 16 digits.** `base` reproduced k211's `base` and
k207c's `w-4` exactly, which also proves the new per-container store cache is
numerically inert.

**P2 — "agreement gating raises both fid and reach by ≥0.02" — FALSIFIED.**
`a90` moved `reach` +0.0095 (short of the bar) and `fid` **−0.0083** (wrong
direction). The strict hypothesis — cross-source unanimity identifies the
correctly-signed head — is not supported at 150 targets.

**P3 — "the gate is selective and cheap" — HELD.** `a90` keeps ~63% of covered
genes (median agreement is 1.0, ~62% of covered genes are unanimous) and `mse`
moves by −0.0002, not the +0.02 the mass-preserving rescale could have cost.

**P4 — "fid prefers a smaller set, reach a larger one" — HALF FALSIFIED.**
`fid(a90k150)` 0.4625 < `fid(a90k300)` 0.5168: **the larger cut wins fid**, the
opposite of the yield-denominator intuition. `reach(a90k300)` 0.2761 >
`reach(a90k150)` 0.2426 held. At K=150 the gate removes too many adjudicable
pairs for the yield to survive.

**P5 — jaccard conceded — as expected**, and the K arms concede far more:
jaccard 0.066/0.056 (less than half of base) with `nmae` 1.90/2.25 and `mse`
above the 0.02 guardrail.

## What is new

**`a90k300` posts `fid` 0.5168 — the highest DE-direction number this project
has measured**, +0.083 (+19%) over base, and it is an *interaction*: unanimity
alone (a90, 0.4254) and a 300-gene cut alone (k211's k500/k200, 0.4352/0.3930)
each do nothing. Unanimity **plus** a ~300-gene cut is what moves it. That is
exactly what the metric's definition predicts — `fid` is correct-sign count over
`max(|pred sig|, N_conf)`, so shrinking the asserted set onto genes whose
sources jointly vouch for the sign raises the yield.

The price is real and lands on different channels: `nmae` 1.012 → 1.898 (the
mass-preserving rescale inflates the survivors ~1.6×), `mse` 0.0093 → 0.0308
(above our guardrail), `jaccard` 0.147 → 0.066, `reach` −0.018.

So we have a **knob that trades three channels for one**, and no way yet to say
whether that trade is net positive, because the six raw metrics are not on a
common scale. That is the same lesson k208 taught in delta space: `fid` 0.5168
means nothing without its floor. cell-eval2's own docs define the scaled span as
`context_mean` baseline → measured replicate; we have never measured either arm
on this harness.

## Next

**k213 — anchors for the cell-level DE family.** Add a `context_mean` null arm
(predict the control mean for every target) and, if the DE engine allows it, a
same-cell-type replicate arm. Then every arm in k207–k212 can be read on the
scaled span instead of raw, and the `a90k300` trade becomes decidable rather
than merely describable.
