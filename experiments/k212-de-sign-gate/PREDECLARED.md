# k212 — does cross-source sign agreement buy head purity?

Written **2026-11-26, before the run.**

## Reframed target

k211 established what the scored DE metrics actually read (from the pinned
scorer's `docs/metrics.md`):

- `fid` = correct-sign count ÷ `max(|pred significant|, N_conf)`;
- `reach` = deepest prefix of the p_adj ranking whose running **directional
  purity** stays ≥ 0.9, and **zero** below that floor.

Both are won or lost on the **sign of the head of the ranking**. Magnitude
knobs (γ, top-K) cannot move them — measured, twice. So the question becomes:
do we own a per-gene signal that predicts *sign correctness* on unseen targets?

We do, and it has never been used for selection: the L1 store's
`votes_pos` / `votes_neg` / `n_voting`, aggregated over the sources behind each
context. `agree = max(pos, neg) / n_voting` is 1.0 when every source votes the
same way and 0.5 when they split. k040 used it to *shrink magnitudes*; nothing
has used it to *decide which genes to assert*.

## Design

k562, 150 random held-out targets, amplitude fixed at `s = 4`, pinned `vpc2026`
scorer. Gate: keep genes with `agree ≥ agr_min`, zero the rest, rescale kept
entries so `Σ|effect|` is unchanged (same mass-preserving construction as k211,
so amplitude is not a confound). With 5 sources, `agree ≥ 0.9` means
**unanimous**.

Arms: `base` (no gate), `a75`, `a90` (unanimous), `a90k300`, `a90k150`
(unanimity then top-K by `agree·|lfc_hat|`).

## Predictions

**P1 (instrument).** `base` reproduces k211's `base` exactly: `pds` 0.87517,
`fid` 0.43373, `reach` 0.29400, `jaccard` 0.14712.
*Falsified by any difference at 5 decimals — this also proves the new
per-container store cache is numerically inert.*

**P2 (agreement predicts sign correctness).** `a90` raises **both** `fid` and
`reach` over `base`, each by **≥ 0.02**. This is the whole hypothesis: the
unanimous subset's signs are right more often, so the head's purity holds
deeper and the correct-sign yield rises.
*Falsified if either `fid` or `reach` fails to rise.*

**P3 (the gate is genuinely selective).** `a90` keeps **≤ 70%** of `base`'s
non-zero genes, and its `mse` stays within 0.02 of base (mass-preserving
rescaling inflates the survivors, which can cost expression).
*Falsified if the retained fraction is above 0.7 or `mse` moves by more than
0.02.*

**P4 (the two metrics want different sizes).** `fid(a90k150) > fid(a90k300)`
— the yield denominator prefers fewer asserted genes — while
`reach(a90k300) ≥ reach(a90k150)` — depth prefers more. If both hold, the pair
of metrics is a size trade, not a size win, and the ship point must be chosen
against whichever the operator weights.
*Falsified if either inequality reverses.*

**Note, not a prediction (secondary, conceded).** `jaccard` may fall; it is not a
target here, since k211 showed it moves opposite to `fid`/`reach` and
contributed 0.0015 on the 2026 panel. This was originally filed as "P5" and
carried no falsifier — `tools/check_preregistered.py` flagged it on 2026-11-26,
after the run, and it is demoted here rather than given an invented refutation
criterion. The four predictions above are the ones that were tested.

## Decision rule

If P2 holds, the shipped effect gains a `sign_gate` term and the DE family gets
its first *content* lever rather than a reshuffle. If P2 fails, cross-source
agreement does not predict sign on unseen targets, and the honest conclusion is
that we cannot manufacture confidently-signed genes from what we already have —
at which point the only remaining move is new labelled signal (k210 bulk
sources, or a sign-supervised head trained on the four contexts we hold).

---

## Amendment — two defects found while running (recorded, not edited away)

Both surfaced before any tested arm produced a score, and neither changed a
prediction above; they are data-contract bugs that would have silently
manufactured a "no effect" answer.

1. **Units error in the agreement term.** I first computed
   `agree = max(votes_pos, votes_neg) / n_voting`. `votes_pos`/`votes_neg` count
   **sources** with a significant z (`|z| > 1.96`); `n_voting` accumulates each
   source's **sample** count (median 598). The ratio therefore read ~0.002
   everywhere and every gated arm aborted with "no target produced a usable
   effect". Correct definition, now implemented: unanimity among the sources
   that actually called the gene significant,
   `agree = max(pos, neg) / (pos + neg)`, with `n_sig = pos + neg` as a
   corroboration count. On covered genes this reads median **1.0** with ~62%
   unanimous — a usable signal, unlike the broken version.
2. **NaN poisoned the keep set.** The effect vector carries NaN for *uncovered*
   (target, gene) pairs, not zeros. `np.flatnonzero(v)` therefore admitted NaN
   entries, the mass became NaN, the rescale turned the whole vector NaN, and
   the target was skipped. Fixed by excluding non-finite entries from both the
   keep set and the mass.

Both were caught by the abort path returning early rather than by the metrics
looking odd — which is the right failure mode, and the reason every arm reports
`n_targets` and `status` in its receipt.
