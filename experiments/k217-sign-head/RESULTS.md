# k217 — sign-head Gate A

Date 2026-12-15. The public contract is `docs/engine-v2-sign-head.md`; the
run-specific numeric predictions were sealed before compute as
`experiments/_private/k217-sign-head/PREDECLARED.md`, final revision 3 at
2026-12-15T13:05:22Z. The implementation design and feature-level mechanism remain
private under `docs/publication-policy.md`; this receipt publishes the outcome,
evaluation frame, costs, and caveats without revealing that mechanism.
Machine-readable output is `remote-results/gate-a-summary.json`; the app-cost rows are
`remote-results/modal-cost-report.json`.

## Outcome

**Gate A passes.** All three filed predictions held in all four leave-one-context-out
folds.

- **P1 — held.** Primary significant-subset AUC was at least 0.65 in **4 of 4**
  folds: k562 **0.7304**, rpe1 **0.7577**, jurkat **0.7739**, hepg2 **0.7709**.
- **P2 — held.** With the self-gene row excluded, AUC was at least 0.60 in **4 of 4**
  folds and no fold fell anywhere near the 0.55 kill line: k562 **0.7301**, rpe1
  **0.7575**, jurkat **0.7737**, hepg2 **0.7707**. The minimum self-excluded AUC was
  **0.7301**.
- **P3 — held.** The combined signed score was within 0.02 of the sign-only
  diagnostic, or better, in **4 of 4** folds. The largest absolute difference was
  approximately **0.00016**, so the combination is neutral at this AUC level — not
  evidence yet that the rank component helps downstream.

Mean primary significant-subset AUC across folds: **0.7582**. Mean self-excluded
AUC: **0.7580**. Mean finite-z diagnostic-sample AUC: **0.7258**.

## Fold table

`primary` is the predeclared significant measured-sign subset. `self-excluded` is
the decisive readout. `diagnostic` is the deterministic finite-z diagnostic sample:
all significant rows plus a fixed sample of non-significant finite-z rows. It is not
an all-genes AUC; insignificant signs are noisy measurements rather than clean binary
labels.

| held-out context | primary n | primary prevalence up | primary AUC | self-excluded AUC | diagnostic AUC |
|---|---:|---:|---:|---:|---:|
| k562 | 1,275,816 | 0.2671 | **0.7304** | **0.7301** | 0.7007 |
| rpe1 | 1,860,245 | 0.3727 | **0.7577** | **0.7575** | 0.7339 |
| jurkat | 1,125,461 | 0.2709 | **0.7739** | **0.7737** | 0.7307 |
| hepg2 | 1,312,221 | 0.3077 | **0.7709** | **0.7707** | 0.7377 |

The self-only rows are mechanically one-class in this evaluation — every significant
self-gene label is downward — so their binary AUC is undefined. That is why the
predeclaration made the self-excluded readout decisive rather than averaging in a
self-only score.

## What ran

Feature extraction covered the full held-out STATE target lists, not the smaller
cell-scoring samples:

| context | held-out targets | feature rows | significant rows | diagnostic insignificant rows |
|---|---:|---:|---:|---:|
| k562 | 968 | 1,469,416 | 1,275,816 | 193,600 |
| rpe1 | 1,061 | 2,072,445 | 1,860,245 | 212,200 |
| jurkat | 1,084 | 1,342,261 | 1,125,461 | 216,800 |
| hepg2 | 945 | 1,501,221 | 1,312,221 | 189,000 |
| **total** | **4,058 target-context pairs** | **6,385,343** | **5,573,743** | **811,600** |

The run executed in three stages on Modal CPU: cache preparation, four parallel
feature builds, and four LOSO fits/evaluations. A first invocation failed during
container startup because of a runner path bug before any scientific compute; it is
included in cost and excluded from evidence.

| stage | Modal app | cost (credits) |
|---|---|---:|
| failed startup, excluded | `ap-dXvM52eKPJqZ84GosOukLj` | $0.000798 |
| prepare | `ap-m8MXBhUqNsZ9zpHZb8WlH1` | $0.020176 |
| features | `ap-eMe4dQqLacKsh1dML1SGTl` | $0.052588 |
| train/evaluate | `ap-0oL76HK9vg3qrAErDCIZDs` | $0.080055 |
| **total** | | **$0.153617** |

Costs are exact app-attributed Modal billing-report values for the completed
2026-12-15 13:00–14:00 UTC hourly interval. The approved spend ceiling was $15;
actual usage was far below it. **Cost correction, 2026-12-15:** the first receipt
read the train row before that hourly billing interval had fully settled and
undercounted it by $0.001271; the finalized train and total costs are shown here
and in `remote-results/modal-cost-report.json`. Scientific outcomes are unchanged.

## Interpretation

1. **Cross-context sign information is real and much stronger than the kill line.**
   The result is not marginal: every self-excluded fold is above 0.73.
2. **The effect is not just the mechanical self row.** Removing the self row costs
   only about 0.0002–0.0003 AUC, and the self-only AUC is undefined because that row
   is one-class.
3. **This is still only Gate A.** It does not show that wiring the score into the
   generator improves anchored `fid` or `reach`. Gate B / P2b requires its own
   predeclaration before any cell-level scoring.
4. **The rank/score combination is not yet proven useful.** P3 establishes only
   that it is not harmful for sign discrimination. The rank ordering that matters
   for `reach` remains a downstream question.
5. **LOSO over these four contexts is weaker evidence than a genuinely unfamiliar
   2027 context.** It is the correct cheap gate, but not a guarantee of panel
   generalisation.

## Caveats and boundary conditions

- Feature/model details are deliberately not in this public receipt. The seal ledger
  proves the numeric predictions existed before compute; the mechanism stays sealed
  under the publication policy.
- Donor and basal caches remain volume-side artifacts; large `.npz` and model files
  are not committed.
- This run used the full held-out STATE target lists. It is therefore broader than
  the 150-target cell-scoring samples, but the labels are still measured signs from
  public evidence rather than official hidden-test outcomes.
- Insignificant measured signs are noisy. The diagnostic sample is useful for
  orientation, but the primary significant-subset and self-excluded rows are the
  predeclared evidence.
- k222 separately exposed cross-context magnitude/expression calibration as an open
  problem. A strong sign head does not close that gap.

## Next decision

Gate A passing authorises the program to consider P2b/Gate B, but **does not
pre-authorise the compute**. The next run must file its own numeric predeclaration
covering the frozen amplitude/interface choice, wiring arms, contexts, cost bound,
and the required anchored `fid` and `reach` gains.
