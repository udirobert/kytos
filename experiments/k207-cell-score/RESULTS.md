# k207 / k207b — the first real score, and what the amplitude sweep did to k206

> **Correction (k224, 2026-12-15):** the raw `pds` amplitude-flat findings and bit-determinism stand, but aggregate operating-point language in this receipt predates the metric-contract migration. Under schema-v2 policy means the best corrected amplitude reading is `w-2p0` on k562 and `u-2p0` on rpe1, not the `s=4`/`s=1` story below. Use `experiments/anchors/` and `docs/metric-contract.md` for current comparisons.


Run **2026-11-24**. Tool: `tools/modal_k207_cell_score.py`. Pre-declaration:
[`PREDECLARED.md`](PREDECLARED.md) (written before each stage).
Raw aggregates: [`agg-shipped-40.csv`](agg-shipped-40.csv),
[`agg-dense-40.csv`](agg-dense-40.csv), 16 sweep arms in [`sweep/`](sweep/) and
[`sweep-facts.json`](sweep-facts.json).

Scorer: pinned cell-eval2 `5e648335…` + `pdex==0.3.0`, `vcc2026` preset,
**CPU DE backend** (the container has no CUDA, so cell-eval2 logs the gpudge
fallback). Data: Replogle22 K562 **essential** screen
(`ReplogleWeissman2022_K562_essential.h5ad`, 310,385 × 8,563 — a 1.55 GB file
that contains **968/968** of the held-out STATE genes, unlike the 65.8 GB GWPS
raw). Predictions: `src/kytos/models/dual_moment.py` unchanged, 400 cells per
target, seeded. Controls: 500 real `non-targeting` cells, shared by the real
and predicted matrices.

**Sample caveat:** the 40 targets are the first 40 *alphabetically* from the
STATE list (AAAS…ASF1B), not a random draw. Nothing here should be quoted as a
population estimate until re-run on a random sample.

## k207 — six metrics, shipped vs dense (mean over 40 targets)

| metric | shipped (`α·lfc_hat×de_prob`, α=0.0414) | dense (`lfc_hat`) |
|---|---|---|
| `pds_cosine` | 0.6885 | 0.7346 |
| `expr_mse_unbiased` | **0.0053** | 0.0222 |
| `de_wilcoxon_lfc_nmae` | 0.9979 | 0.9226 |
| `de_wilcoxon_direction_fidelity_yield_raw` | 0.0187 | 0.3645 |
| `de_wilcoxon_direction_reach_raw` | 0.1894 | 0.3725 |
| `de_wilcoxon_sig_jaccard` | 0.2750 | 0.0446 |

Pre-declared outcomes: **P1 held** (all six metrics, after fixing the control
label — the preset requires exactly `non-targeting` — and dropping a manual
`anndata` pin that conflicts with `pdex`). **P2 falsified upward**: `pds` 0.688,
above my 0.45–0.65 band and above our VCC 2026 final (0.600). **P3 and P4
falsified**: the dense arm wins `pds`, `fid`, `reach`, `nmae`; the shipped arm
wins `mse` and `jaccard`. **P5 held**, sharply — `jaccard` mean 0.275 with
median 0.000, `reach` mean 0.189 with median 0.0008, `nmae` ≈ 1.

## k207b — amplitude sweep (mean over the same 40 targets)

`s` = generator amplitude on `effect = s · lfc_hat [· de_prob]`.

| arm | pds | fid | reach | jac | nmae | mse |
|---|---|---|---|---|---|---|
| u-0.0625 | 0.731 | 0.019 | 0.183 | **0.275** | 0.995 | 0.0116 |
| u-0.25 | 0.733 | 0.023 | 0.277 | 0.279 | 0.979 | 0.0152 |
| u-0.5 | 0.731 | 0.136 | 0.321 | 0.192 | 0.958 | 0.0179 |
| u-1 | 0.735 | 0.364 | 0.373 | 0.045 | **0.923** | 0.0222 |
| u-2 | 0.737 | 0.520 | **0.425** | 0.049 | 0.926 | 0.0319 |
| u-4 | **0.738** | **0.541** | 0.411 | 0.037 | 1.270 | 0.0623 |
| u-8 | 0.726 | 0.528 | 0.405 | 0.030 | 3.093 | 0.1614 |
| u-16 | 0.699 | 0.520 | 0.377 | 0.028 | 7.874 | 0.4149 |
| w-0.0625 | 0.731 | 0.019 | 0.184 | 0.275 | 0.996 | **0.0070** |
| w-0.25 | 0.751 | 0.020 | 0.241 | 0.276 | 0.991 | 0.0127 |
| w-0.5 | 0.756 | 0.066 | 0.237 | 0.257 | 0.981 | 0.0141 |
| w-1 | 0.750 | 0.147 | 0.267 | 0.239 | 0.963 | 0.0162 |
| w-2 | 0.753 | 0.269 | 0.341 | 0.214 | 0.935 | 0.0188 |
| w-4 | 0.753 | 0.430 | 0.349 | 0.150 | 1.019 | 0.0232 |
| w-8 | **0.758** | 0.539 | 0.391 | 0.068 | 1.239 | 0.0325 |
| w-16 | **0.758** | 0.531 | 0.408 | 0.047 | 2.283 | 0.0559 |

(`u` = unweighted, `w` = `× de_prob`. The "shipped" point is `w-0.0414`,
between the first two rows; the "dense" point is `u-1`.)

## What this settles

1. **My k206-derived amplitude was wrong by ~2 orders of magnitude.** The
   delta-space fit (α = 0.0414) put the generator almost at control: excellent
   `mse`, no recoverable DE. In the count domain the operating point for
   direction work is `s ≈ 2–8`, not `0.04`. The fit was in the wrong domain —
   pseudobulk log-deltas against store units, not counts whose DE calls are what
   gets scored.
2. **`de_prob` weighting is not a regression — it is the better interface.**
   At every amplitude `w` beats `u` on `pds` (0.750–0.758 vs 0.699–0.738) and on
   `jaccard` at matched reach (e.g. reach ≈0.39: jac 0.068 vs 0.037). k207's
   "dense wins" reading was an amplitude artefact, exactly as the sweep was
   designed to detect. Q4 and Q5 held; Q3 was wrong in the same way P2 was.
3. **No single scalar serves all six metrics, and the trade is steep.** `jaccard`
   wants `s ≈ 0.06` (0.279), `nmae` wants `s ≈ 1` (0.923), `fid`/`reach` want
   `s ≈ 2–8` (0.54 / 0.43), `mse` wants `s ≤ 0.06`. A naive equal-weight
   composite prefers `u-2` (0.462), then `w-4` (0.440) and `w-2` (0.437) — so
   the practical operating point is **`s ≈ 2–4` weighted**, with `jaccard`
   conceded to buy `fid`/`reach`.
4. **Against our own VCC 2026 final** (different panel, different cells —
   context only): `pds` 0.75 vs 0.60, `fid` 0.27–0.43 vs 0.036, `reach` 0.34 vs
   0.072, `jaccard` 0.21 vs 0.0015, `mse` 0.019 vs 0.0147, `nmae` 0.935 vs
   0.105 (not comparable — CPU `pdex`, and the panel differs). On four of the
   six, the engine we built after the challenge beats the one we shipped during
   it, on held-out genes with same-context evidence masked out.

## Next

- **k207c**: repeat `w ∈ {2, 4, 8}` on a **random** 150–200 target sample, and
  on a second context (rpe1), before any of these numbers leave the repo.
- Then refit the shipped store's α in the count domain and re-run the store
  acceptance, so `k205-deset/bmb-*` stops shipping the 0.04 slice.
- The operator letter's delta-space paragraph should be corrected if she
  replies; the honest claim is now stronger than the one we sent.

---

# k207c — the random sample, and what the alphabetical one cost us

Run **2026-11-26**. Same tool, same pinned scorer, same generator. Only the
sample changed: **150 targets drawn at random** (`--sample random`, `SEED=0`,
`rng.choice` over the 968 held-out STATE genes present in the essential screen)
instead of the first 40 alphabetically. 8 arms: `s ∈ {1, 2, 4, 8}` ×
{`u` = dense `lfc_hat`, `w` = `lfc_hat × de_prob`}.

**Pre-declaration honesty.** k207c had **no separate numeric pre-declaration**.
Its gate existed only as a status-board question in
[`docs/engine-v2-plan.md`](../../docs/engine-v2-plan.md) ("do the numbers
survive a random sample + second context?"). That is thinner than the standing
rule asks for, and the k207b ordering claims below are therefore *post hoc*
until the rpe1 leg lands. Recorded, not glossed.

Receipts: [`sweep-random/`](sweep-random/) (`result-<arm>.json` per arm, the
scorer's own `agg_results.csv` rows, `agg-random-150.csv`,
`sweep-random-facts.json`).

## The sample mattered more than expected

| arm | `pds_cosine` | `fid` | `reach` | `jaccard` | `nmae` | `mse` |
|---|---|---|---|---|---|---|
| u-1 (dense) | 0.8414 | 0.3398 | 0.3075 | 0.0644 | 0.9060 | 0.00717 |
| u-2 | 0.8434 | 0.5502 | 0.3451 | 0.0726 | 0.9195 | 0.01579 |
| u-4 | 0.8394 | 0.5619 | 0.3662 | 0.0632 | 1.4432 | 0.05463 |
| u-8 | 0.8218 | 0.5402 | 0.3750 | 0.0568 | 3.5375 | 0.18764 |
| w-1 | 0.8638 | 0.1173 | 0.2207 | **0.1672** | 0.9569 | **0.00554** |
| w-2 | 0.8695 | 0.2689 | 0.2740 | 0.1605 | 0.9349 | 0.00592 |
| **w-4** | **0.8752** | 0.4337 | 0.2940 | 0.1471 | 1.0121 | 0.00931 |
| w-8 | 0.8751 | 0.5414 | 0.3487 | 0.0847 | 1.4785 | 0.02390 |

(150 targets, mean row of `cell-eval2`'s `agg_results.csv`, CPU `pdex`.)

**`pds` moved from 0.69–0.76 to 0.82–0.88 on the same code path.** The
alphabetical head of the STATE list is not a random subset of it — those are
early-alphabet, largely essential genes whose measured responses are harder for
a borrowed consensus to hit. Every k207/k207b `pds` number is an
*understatement of the population value*, and the size of the understatement
(~0.10 absolute) is bigger than any single mechanism we tested this week. This
is exactly why the caveat existed; it is now measured rather than suspected.

## Direction, at matched amplitude (`w − u`)

| s | Δ`pds` | Δ`fid` | Δ`reach` | Δ`jaccard` | Δ`mse` |
|---|---|---|---|---|---|
| 1 | **+0.0224** | −0.2225 | −0.0868 | **+0.1029** | −0.00164 |
| 2 | **+0.0260** | −0.2812 | −0.0712 | **+0.0879** | −0.00987 |
| 4 | **+0.0358** | −0.1282 | −0.0722 | **+0.0839** | −0.04532 |
| 8 | **+0.0533** | +0.0012 | −0.0263 | **+0.0279** | −0.16375 |

`de_prob` weighting wins `pds` at every amplitude on the random sample too, and
wins `jaccard` at every amplitude, and is cheaper on `mse` at s ≤ 4. It loses
`fid`/`reach` below s ≈ 8 and converges there. **k206's L3 interface survives
the random sample**; the k207 "dense wins" reading was amplitude, not
interface, exactly as k207b found.

Rank-sum over the six columns (lower is better, `nmae`/`mse` flipped): `u-2`
23, `w-2` 24, **`w-4` 24**, `w-8` 25, `w-1` 26, `u-1` 27, `u-4` 30, `u-8` 37.
Still a near-tie at the top and still the same structural trade — but the
practical operating point is confirmed at **`s = 4` weighted**: best-or-tied
`pds`, third-best `jaccard`, `nmae` still ≈ 1.0 and `mse` under 0.01.

## What changed in the plan

1. **The operating point stands: `s ≈ 2–4` weighted**, now on a random sample.
2. **`w` (the k206 interface) is not a regression** at any amplitude — the
   claim k207b made on 40 alphabetical targets holds on 150 random ones.
3. **No single scalar serves all six metrics** — confirmed; `jaccard` still
   wants `s ≈ 0.06` and `nmae` still breaks above `s ≈ 4` in the dense arm.
4. **Population `pds` for the shipped interface is ~0.86–0.88, not ~0.69.**
   The honest headline for the operator letter, once rpe1 lands.
5. Still missing before any number leaves the repo: **the second context**.

## Next

- **k207d** (rpe1): prep + the same 8 arms, launched 2026-11-26. The count
  domain has no shared scalar across contexts (α in delta space spans 0.041 →
  1.75), so the per-context sweep is the only trustworthy calibration.
- Then refit each shipped store's α in the count domain and re-run k206b
  acceptance, so `k205-deset/bmb-*` stops shipping the delta-space slice.

---

# k207d — second context (rpe1): the amplitude does NOT come from α

Run **2026-11-26**. Same tool, same scorer, same generator, same
`--sample random` 150-target draw, context `rpe1`
(`ReplogleWeissman2022_rpe1.h5ad`, 1.24 GB, **1061/1061** held-out STATE genes
present, control label `non-targeting`, 500 controls). Receipts:
[`sweep-random-rpe1/`](sweep-random-rpe1/).
Predictions were filed **late** — see
[`PREDECLARED.md`](PREDECLARED.md) `## k207d`; the verdicts below are against
that text, not against hindsight.

| arm | `pds_cosine` | `fid` | `reach` | `jaccard` | `nmae` | `mse` |
|---|---|---|---|---|---|---|
| u-1 | 0.8268 | 0.1580 | 0.2477 | 0.0693 | 0.9187 | 0.02423 |
| u-2 | 0.8239 | 0.4054 | 0.2684 | 0.0952 | 0.8895 | 0.02563 |
| u-4 | 0.8157 | 0.5844 | 0.2599 | 0.1065 | 0.9721 | 0.03844 |
| u-8 | 0.7956 | 0.5954 | 0.2513 | 0.1002 | 1.7291 | 0.10129 |
| **w-1** | **0.8919** | 0.0714 | 0.2187 | 0.0658 | 0.9420 | 0.02485 |
| w-2 | 0.8903 | 0.1350 | 0.2454 | 0.0905 | 0.9209 | 0.02443 |
| w-4 | 0.8874 | 0.2575 | 0.2734 | 0.1128 | 0.9495 | 0.02571 |
| w-8 | 0.8823 | 0.4310 | 0.2876 | **0.1262** | 1.2316 | 0.03558 |

## Verdicts

**P1 — "the grid is ~25–50× too small, expect an inconclusive leg with the
best arm at `s = 8`" — FALSIFIED, in the opposite direction.** `pds` *falls*
monotonically with amplitude in both arms (`w` 0.892 → 0.882, `u` 0.827 →
0.796); there is no interior peak and the best point is the grid's **low**
edge. The inference behind P1 — that the store's α ratio (1.7452 vs 0.0414)
means rpe1's `lfc_hat` rows are ~42× smaller — is **wrong**. α is a
least-squares scale against delta-space values of a different nature; it is not
a magnitude estimate for the count domain. The `mse` floor confirms this: rpe1
runs 0.0249 even at `s = 1` where k562 ran 0.0055, i.e. rpe1's store rows hit
the control distribution *harder*, not softer. **The count-domain amplitude
must be swept per context; it cannot be transferred from either α or from
k562's `s`.**

**P2 — "`w` beats `u` on `pds` wherever anything moves" — HELD, and much
harder than on k562:** +0.065 / +0.066 / +0.072 / +0.087. k206's interface is
the better interface in a *second* context, on a random sample, by a margin
2–3× the k562 one. This is now the most-replicated finding the engine has.

**P3 — "best rpe1 `pds` below k562's 0.875" — FALSIFIED:** `w-1` reaches
**0.8919**, above k562. Delta-space Pearson ordering (rpe1 0.118 < k562 0.212)
does not predict count-level discrimination, the same way delta-space α did
not predict amplitude. Third independent case of a delta-space proxy
mis-ordering a count-domain fact.

**P4 — "`fid`, `reach` < 0.30 at the best-`pds` arm" — HELD** (0.0714 /
0.2187). The cheap-pds arm is cheap on direction; the direction is bought with
amplitude instead.

**P5 — "`mse` ≤ 0.02 at the best-`pds` arm" — FALSIFIED:** 0.02485. Every
rpe1 arm is 2–4× costlier on expression than the corresponding k562 arm.

## What this adds up to

1. **`w` = `lfc_hat × de_prob` is the interface, twice replicated.** pds
   advantage in both contexts, every amplitude, random samples. Nothing else
   we have tested replicates like this.
2. **Amplitude is a per-context fit, full stop.** k562 optimum ~4 weighted
   (with 2 close); rpe1 optimum at or below 1 weighted. A single shipped
   count-domain constant would have cost ~0.06 `pds` on rpe1 — the α-based
   guess would have cost more.
3. **The same six-metric trade reappears, at a different place.** `pds` wants
   small `s`, `fid`/`jaccard` want large `s`, `nmae` breaks above ~4, and on
   rpe1 `reach` is almost flat (0.219 → 0.288) — the channels are not equally
   weighted in the engine's favour, and the ranking of arms depends on which
   one you care about. `w-1` (best pds) and `w-8` (best jac/fid) are the two
   ends of the same curve.
4. **Kept from the k562 leg:** no single scalar; proxy ≠ count domain.

## Next

- **rpe1 low grid** (`{0.25, 0.5, 1, 2}`, `--grid`) launched 2026-11-26 to find
  the actual peak and floor of the `pds` curve. Without it, "at or below 1" is
  still an edge, not a bracket.
- Then: per-context count-domain α refit into `k205-deset/bmb-*` (k207e), with
  the sweep table as the receipt — and only then can the operator letter quote
  a rpe1 number.
- k562's low end deserves the same bracket (its peak at `s = 4` sits between a
  flat 2 and 4; the curve may also be declining into 1).

---

# k207e — rpe1 low grid: the `pds` peak is bracketed at `s ≈ 1`

Run **2026-11-26**. Same 150 random rpe1 targets, `--grid 0.25,0.5,1,2`. This is
the bracket the k207d leg left open ("at or below 1" was an edge, not a peak).
Receipts: [`sweep-random-rpe1-low/`](sweep-random-rpe1-low/).

| s (weighted) | `pds` **w** | `pds` u | `fid` w | `reach` w | `jac` w | `mse` w |
|---|---|---|---|---|---|---|
| 0.25 | 0.8876 | 0.8275 | 0.0054 | 0.1541 | 0.0184 | 0.02563 |
| 0.5 | 0.8896 | 0.8273 | 0.0238 | 0.1829 | 0.0328 | 0.02533 |
| **1** | **0.8919** | 0.8268 | 0.0714 | 0.2187 | 0.0658 | 0.02485 |
| 2 | 0.8903 | 0.8239 | 0.1350 | 0.2454 | 0.0905 | 0.02443 |
| *(4, from k207d)* | *0.8874* | *0.8157* | *0.2575* | *0.2734* | *0.1128* | *0.02571* |
| *(8, from k207d)* | *0.8823* | *0.7956* | *0.4310* | *0.2876* | *0.1262* | *0.03558* |

**rpe1's `pds` peak is interior and bracketed: `s ≈ 1` weighted**, 0.8919, with
both neighbours lower (0.8876 and 0.8903) and a monotone decline above it. The
dense arm's `pds` is **amplitude-flat** (0.8275 → 0.8239 across a 4× range) — so
the `w` advantage, **+0.060 … +0.066**, is not something amplitude tuning buys or
erases. That is now the strongest single claim the engine has: it survives two
contexts, two samples, and a 32× amplitude range.

**One free reproducibility check.** The four arms at `s ∈ {1, 2}` ran in both
sweeps. `pds` came back **bit-identical** in all four (`u-1` 0.8267561521252796,
`u-2` 0.8238926174496645, `w-1` 0.8919463087248323, `w-2` 0.8903355704697986).
The generation path (seeded template draw + dual-moment solve + scorer) is
deterministic across separate containers and separate calendar runs. That makes
future single-arm probes comparable without re-running a grid.

**A new mechanical finding: rpe1's `mse` is not amplitude-driven.** Across
`s ∈ {0.25 … 8}` rpe1's `mse` stays at 0.0242–0.0257 until `s = 8` breaks to
0.0356 (`w`) / 0.1013 (`u`). k562's `mse` moves 0.0055 → 0.0239 over the same
range. So rpe1's expression cost is **baseline/dispersion mismatch in the
generator for that context, not effect amplitude** — the amplitude knob cannot
fix it, and the fix (if any) lives in the control template or the dual-moment
fit for rpe1. Worth its own run before any rpe1 number is quoted.

**Trade, unchanged:** `pds` peaks at `s ≈ 1` while `fid` (0.005 → 0.431),
`jaccard` (0.018 → 0.126) and `reach` (0.154 → 0.288) all rise monotonically
across the whole 32× range. Any single shipped amplitude is a position on this
curve, and the position should be chosen against the metric that carries the
score, not by proximity to another context's.

## Next

1. **k207f — per-context count-domain α.** `k205-deset/bmb-*` still ships the
   delta-space α. Each context now has a measured pds-optimal amplitude
   (k562 `s = 4`, rpe1 `s = 1`), so the refit has a receipt instead of a guess.
2. **rpe1 baseline/dispersion.** Diagnose the 0.024 `mse` floor: control
   template, library-size spine, or dual-moment convergence. It is 4.5× k562's
   and it is not the effect.
3. Still not quotable outside the repo: any number stated as a population
   estimate without a second random seed.
