# k225 — sign-head Gate B / P2b

Date 2026-12-15. The public contract is `docs/engine-v2-sign-head.md`; the
run-specific numeric predictions and wiring were sealed before compute as
`experiments/_private/k225-sign-head-gate-b/PREDECLARED.md`, final revision 2 at
2026-12-15T14:48:50Z. The implementation design and feature-level mechanism remain
private under `docs/publication-policy.md`; this receipt publishes the outcome,
evaluation frame, costs, and caveats without revealing that mechanism.
Machine-readable output is `remote-results/gate-b.json`; per-arm scorer outputs are
under `remote-results/score-results/`; the app-cost rows are
`remote-results/modal-cost-report.json`.

## Outcome

**Gate B fails decisively.** The pass rule required both P1 and P2 for the primary
fixed-breadth sign-wiring arm. Neither held in any context.

- **P1 — falsified.** The number of contexts where the primary arm improved both
  anchored `fid` span and anchored `reach` span by at least 0.05 was **0 of 4**.
  `fid` did improve in k562 (**+0.1394**) and rpe1 (**+0.1771**), but `reach` fell
  in all four contexts by **0.2129–0.2687** of span.
- **P2 — falsified.** The number of contexts where the primary arm did not fall more than
  0.02 below the matched base policy mean was **0 of 4**. The policy-mean losses were
  **0.3590–0.5399**, an order of magnitude beyond the allowed loss.
- **P3 — held, diagnostic only.** The dynamic-prefix diagnostic had a reach delta at
  least as large as the fixed-breadth primary in **3 of 4** contexts. This is a weak
  numeric hold: both arms' reach deltas were large negative numbers, so the dynamic
  arm was merely slightly less bad. It cannot rescue P1/P2.
- **P4 — held, diagnostic only.** Stacking the historical hard-agreement gate did
  not improve policy mean by more than 0.02 over the unstacked primary in **4 of 4**
  contexts. The stacked and unstacked sign arms are effectively the same downstream
  object at the aggregate level. This also cannot rescue P1/P2.

## Primary-arm gate table

All values are schema-v2 spans against the frozen per-context floor/ceiling anchors.
`Δ` is primary minus the same-run, same-target-list base arm.

| context | base fid span | primary fid span | Δ fid | base reach span | primary reach span | Δ reach | base policy | primary policy | Δ policy |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| k562 | 0.3527 | 0.4921 | **+0.1394** | 0.2184 | 0.0056 | **−0.2129** | 0.3043 | −0.1435 | **−0.4478** |
| rpe1 | 0.4934 | 0.6706 | **+0.1771** | 0.1980 | −0.0600 | **−0.2580** | 0.3337 | −0.0253 | **−0.3590** |
| jurkat | 0.7255 | 0.6833 | **−0.0423** | 0.2962 | 0.0275 | **−0.2687** | 0.3352 | −0.2047 | **−0.5399** |
| hepg2 | 0.7626 | 0.7412 | **−0.0214** | 0.2459 | −0.0121 | **−0.2580** | 0.3052 | −0.0685 | **−0.3737** |

Raw scorer means for the primary comparison are preserved here because the span
transform hides scale:

| context | arm | raw pds | raw fid | raw reach |
|---|---|---:|---:|---:|
| k562 | `base` | 0.8695 | 0.2689 | 0.2740 |
| k562 | `shk300` | 0.3863 | 0.3752 | 0.0912 |
| rpe1 | `base` | 0.8239 | 0.4054 | 0.2684 |
| rpe1 | `shk300` | 0.4575 | 0.5508 | 0.0378 |
| jurkat | `base` | 0.8708 | 0.5300 | 0.3468 |
| jurkat | `shk300` | 0.4776 | 0.4991 | 0.1187 |
| hepg2 | `base` | 0.8322 | 0.5298 | 0.3372 |
| hepg2 | `shk300` | 0.4690 | 0.5150 | 0.1306 |

## Full signed-channel table

The Gate B contract explicitly requires every signed channel and the policy mean,
not only `fid`/`reach`, so a channel reshuffle cannot be hidden. `mse` below is the
scored `expr_mse_unbiased_capped_norm` channel after local anchor normalization, not
the diagnostic uncapped MSE.

| context | arm | pds span | fid span | reach span | jaccard span | nmae span | mse span | policy mean |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| k562 | `base` | +0.8501 | +0.3527 | +0.2184 | +0.0873 | +0.1156 | +0.2015 | +0.3043 |
| k562 | `shk300` | −0.3452 | +0.4921 | +0.0056 | −0.4837 | −0.5296 | −3.6285 | −0.1435 |
| k562 | `shp90k300` | −0.3121 | +0.4972 | +0.0230 | −0.4908 | −0.5359 | −3.7320 | −0.1364 |
| k562 | `shk300a90` | −0.3724 | +0.4822 | +0.0244 | −0.4844 | −0.5214 | −3.5714 | −0.1453 |
| rpe1 | `base` | +0.7719 | +0.4934 | +0.1980 | +0.2328 | +0.1796 | +0.1262 | +0.3337 |
| rpe1 | `shk300` | −0.0494 | +0.6706 | −0.0600 | +0.2414 | −0.9546 | −5.3374 | −0.0253 |
| rpe1 | `shp90k300` | −0.0401 | +0.6527 | −0.0573 | +0.2415 | −0.9588 | −5.1554 | −0.0270 |
| rpe1 | `shk300a90` | −0.0496 | +0.6691 | −0.0546 | +0.2430 | −0.9579 | −5.2788 | −0.0250 |
| jurkat | `base` | +0.8508 | +0.7255 | +0.2962 | +0.0249 | +0.1135 | −0.7073 | +0.3352 |
| jurkat | `shk300` | −0.1551 | +0.6833 | +0.0275 | −0.2856 | −1.4984 | −16.0422 | −0.2047 |
| jurkat | `shp90k300` | −0.1318 | +0.6737 | +0.0306 | −0.2749 | −1.5118 | −15.6597 | −0.2024 |
| jurkat | `shk300a90` | −0.1604 | +0.6856 | +0.0255 | −0.2846 | −1.4858 | −15.8728 | −0.2033 |
| hepg2 | `base` | +0.8593 | +0.7626 | +0.2459 | +0.0240 | −0.0606 | −0.6265 | +0.3052 |
| hepg2 | `shk300` | −0.0830 | +0.7412 | −0.0121 | −0.0023 | −1.0547 | −8.4366 | −0.0685 |
| hepg2 | `shp90k300` | −0.0661 | +0.7411 | −0.0178 | −0.0009 | −1.0534 | −8.5477 | −0.0662 |
| hepg2 | `shk300a90` | −0.0736 | +0.7400 | −0.0205 | −0.0020 | −1.0431 | −8.3051 | −0.0665 |

## What ran

The evaluation used the frozen k217 leave-one-context-out models, the corrected
per-context amplitude/interface baselines, the same seeded 150-target panels as the
schema-v2 anchors, pinned `cell-eval2` revision
`5e64833518a6603a0301cbe28185d49c30f4a986`, `pdex==0.3.0`, and the `vcc2026` preset.
There were four arms per context, **16 scored arms total**. All four arms in every
context scored the same ordered 150-target list; coverage was **150/150 everywhere**,
so no context approached the 145-target validity floor.

The base arms reproduced the corrected k224 policy means exactly at displayed
precision — k562 **0.3043**, rpe1 **0.3337**, jurkat **0.3352**, hepg2 **0.3052** —
so the comparator is the established operating point rather than a weakened control.

| stage | Modal app | cost (credits) |
|---|---|---:|
| effects / all-gene inference | `ap-fs1yVl3sMV1ZqscLthtg28` | $0.093347 |
| four base arms | `ap-daGtVD2DNaD1Rzd6hqp7nO` | $0.146970 |
| twelve sign-head arms | `ap-ByDmYlpKLRCxYSTm0wxIFg` | $0.516358 |
| analysis | `ap-aEj6vuwarJ5oUjsOfwgCrZ` | $0.000176 |
| **total** | | **$0.756851** |

Costs are app-attributed Modal billing-report values for the completed
2026-12-15 17:00–18:00 UTC hourly interval. The predeclared hard cap was **$10**;
actual usage was far below it. No cost-stop abort triggered.

## Interpretation

1. **The wired sign score does not buy directional depth.** The clearest result is
   not the partial `fid` increase; it is that `reach` collapses in every context.
   `reach` requires a deep ranked head to remain directionally pure at the pinned
   0.9 purity floor. AUC-level sign discrimination at Gate A did not imply that the
   hard signed wiring would produce a 90%-pure downstream head.
2. **The apparent `fid` gain is not shippable evidence.** In k562 and rpe1 the
   primary arm raises `fid` span by 0.14–0.18, but this is a yield metric measured
   while the same arm destroys reach, expression calibration, and policy mean. In
   jurkat and hepg2, where the base is already sign-accurate, even `fid` moves
   negative.
3. **This is exactly the channel-reshuffle failure Gate B was designed to catch.**
   The primary arm drives `pds` below floor in every context and pushes `nmae`/`mse`
   far below floor. The failure is therefore not “`fid` gained but a dead channel
   was free”; it is a broad regression across the live measurement contract.
4. **The mass-preserving sparse wiring is magnitude-calibration hostile.** The
   diagnostic effect inspection showed the sign arms concentrating the preserved
   mass into a narrow head and amplifying surviving per-gene effects by roughly an
   order of magnitude, while broadly overwriting base signs. That is consistent with
   the expression-channel collapse and with k222's independent warning that
   cross-context magnitude/expression calibration is unresolved.
5. **The hard agreement gate adds nothing after learning.** P4 held in 4/4 contexts;
   the stacked and unstacked arms are aggregate near-duplicates. This closes that
   particular rescue path rather than leaving it as a plausible untested arm.
6. **The dynamic prefix diagnostic does not vindicate prefix calibration.** P3 is
   technically held in 3/4 contexts, but the winning comparison is between two large
   negative reach deltas. It should be read as evidence that both frozen sparse
   wirings fail downstream, not as a recommendation to ship the diagnostic.

## Decision

**The k225 fixed sign-wiring axis is killed.** Gate A remains positive evidence
that cross-context sign information exists, but this receipt is decisive negative
evidence for the frozen downstream use of that signal. The broader sign-information
axis is narrowed to a calibration/interface problem: it may re-enter only through a
new predeclaration that first addresses amplitude/magnitude calibration and the
0.9-purity ranking requirement. There is no additional wiring sweep under this run,
and P3/P4 cannot convert the failure into a pass.

## Caveats and boundary conditions

- Feature/model details and the exact private wiring text remain sealed under the
  publication policy. The public ledger proves the final numeric filing existed
  before Gate B compute.
- This failure does **not** logically prove that no possible use of cross-context
  sign information exists. It falsifies the predeclared wired interface. Any future
  interface is a new hypothesis requiring its own cheap calibration evidence and
  downstream predeclaration.
- Large effect caches, generated `.h5ad` files, scorer working directories, donor
  caches, and model artifacts remain volume-side and are not committed. Copied
  Modal logs have local machine paths redacted and trailing whitespace normalized;
  application IDs and package pins are unchanged.
- The scorer outputs in `remote-results/score-results/` are aggregate result JSONs,
  not target-level hidden biological evidence; the pinned public panels are the same
  held-out STATE panels used by the anchors.
- The self-gene-row concern is structurally excluded from the scored DE metrics by
  the pinned contract. Gate A's self-excluded LOSO result remains the relevant
  leakage evidence.
