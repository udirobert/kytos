# VCC 2027 readiness program

Written **2026-11-26**, after k207–k213; status cross-checked **2026-12-15**.
Target: every dimension of the post-mortem rubric at **A** by the time the next
competition window opens, and a 2027 entry that is not limited by anything this
document can foresee. The 2026-12-15 metric-contract audit (k224) is now part
of the record and supersedes the schema-v1 aggregate readings quoted in the
2026-11-26 run receipts.

At writing, the 2027 window is assumed to open around mid-2027 with
finals in Oct–Nov; every phase below is dated against that, and each phase has a
gate that is measured, not asserted.

This program exists because the 2026 post-mortem grades were
`Measurement A−`, `Pre-registration B−`, `Anchors D`, `Signal C`,
`Transfer D`, `Execution D+` — and because we now know why: **we built the
instruments after the deadline.** The plan's job is to make that impossible to
repeat.

---

## The four rules this program runs on

1. **No metric is optimised before its floor and ceiling are measured.** k213
   showed `jaccard` sits at chance (0.14712 vs null 0.14667) and `nmae` at
   no-skill; we spent weeks tuning those during the challenge. A knob sweep on
   an unanchored metric is now a protocol violation, not a judgement call.
2. **No run without a filed prediction.** ≥2 numeric predictions, in the
   receipt, before the compute starts. Hit rate is recorded, not optimised.
3. **No constant ships without a receipt showing how it was fitted**, in the
   domain where it is used. The 2026 amplitude bug was a delta-space constant
   shipped into a count-domain generator.
4. **Every claim is span-relative and contract-aware.** Raw metric values are
   diagnostics; signed `(raw − floor) / (ceiling − floor)` spans are primary,
   and recipe comparisons use the schema-v2 `policy_mean` rather than a clipped
   aggregate.

---

## Dimension by dimension: what A means, and how it is verified

### 1. Anchors — from D to A

**A criterion.** Every metric we report has a stored floor and ceiling, and every
arm table in `experiments/` is span-normalised. A test fails if a quoted number
lacks an anchor.

**How.**
- `floor` = `context_mean` arm (k213, done for k562/rpe1 cell-level).
- `ceiling` = **split-half replicate**, which needs no new data: each real target
  has 40–400 cells, so two independent halves give a measured
  `fid`/`reach`/`jaccard`/`pds` ceiling — the same construction cell-eval2's own
  docs use for its scaled span.
- Delta-space: floor = mean-delta null (k208 pattern), ceiling = split-half of
  the measured per-target means.
- Stored as `anchors.json` per harness, versioned with the scorer revision.

**Verification.** `tests/test_anchor_contract.py`: the four context anchors use
the scored expression member, preserve signed spans, carry policy means, and tie
the k562 spans back to the exact scorer receipts. Coverage of arbitrary legacy
`facts.json` metric names is still partial; the table in the observatory does
not yet render these schema-v2 spans.

### 2. Measurement discipline — from A− to A+

**A criterion.** A silent numerical regression cannot ship. A golden arm
reproduces to `1e-12` in CI; the metric definitions we optimise are pinned to the
scorer revision and asserted.

**How.**
- Register k562 `w-4` / `base` as the golden regression fixture — a reproducibility
  fixture, not a post-k224 recipe endorsement: **done as a frozen scorer
  reference** in `experiments/anchors/k562-golden-arm-vcc2026.json`, with
  `tools/check_golden_arm.py` and `tests/test_golden_arm_contract.py` proving
  exact reproduction of the tracked receipt and detecting metric/recipe drift.
  Still missing is the executable CI job that regenerates a small slice through
  the full cell-generation/scoring path rather than comparing a rerun receipt.
- `docs/metric-contract.md`: **done 2026-12-15**. It pins the revision,
  preset, exact member definitions, scaling policies, and anchor migration
  rules; `tests/test_metric_contract.py` fails if the local pin and contract
  drift apart.
- Keep the abort-fast convention: an arm that produces nothing must return
  `status=abort` (k212's two bugs were caught this way, not by noisy numbers).

### 3. Pre-registration — from B− to A

**A criterion.** ≥ 90% of runs carry numeric predictions filed before launch,
and the ledger shows a recorded hit rate we are willing to publish.

**How.**
- `experiments/_ledger.md`: one row per run — date, predictions, verdicts,
  hit/miss.
- `tools/check_preregistered.py` + `tests/test_preregistered.py`: a run needs
  `experiments/<run>/PREDECLARED.md` with ≥2 numeric, falsifiable predictions (or
  an explicit `measurement_only` flag), and it is checked twice more so the
  record cannot drift — every declared `**Pn` must have an entry in
  `facts.json.prediction_outcomes` (or an explicit `pending`), and any `a*` arm
  the document names must exist in a `tools/*ARMS` table. That last check exists
  because k219's second prediction named an arm the stage never defined and was
  only half-testable as a result. Receipts that predate the convention are
  reported, never rewritten; `--strict` promotes them to failures.
  Mechanical, because intent alone failed twice in one week (k207c: none;
  k207d: late).
- **Sealed pre-registration for unshipped mechanisms**
  (`tools/seal_preregistration.py`, policy `docs/publication-policy.md`): the text
  stays in gitignored `experiments/_private/` while its digest and UTC timestamp
  go into the tracked `experiments/_seals.jsonl`. Filing order is provable, the
  mechanism is not published, and the checker enforces that a private run is
  sealed and unmodified. Reveal after the 2027 window closes.
- Publish the hit rate in the observatory. A low hit rate is fine and
  informative; an unstated one is not.

### 4. Transfer — from D to A. **This is the program.**

**A criterion.** Cross-context prediction quality is *measured* on real cells,
per context, on the anchored six, and the in-context → cross-context gap is
treated as the primary number of the project.

Today: raw `fid` reached 0.517 in one measured in-context k562 arm versus
**0.0355 on the 2026 panel**. That gap is the competition, and we have never
measured transfer in a controlled way.

**How.**
- **A cell-level leave-one-context-out benchmark.** For each context with real
  cells, predict its held-out targets using evidence that *excludes* that
  context, score on its cells. **All four contexts are already on the volume**
  (verified 2026-11-26, `modal volume ls kytos-vcc refs`, inspected with h5py):

  | context | file | cells × genes | perturbation labels |
  |---|---|---|---|
  | jurkat | `refs/jurkat.h5ad` (1.32 GB) | 262,956 × 8,882 | `gene_name`, `is_control`, `perturbation_type`, `sgID_AB` |
  | hepg2 | `refs/hepg2.h5ad` (0.87 GB) | 145,473 × 9,624 | same schema |
  | k562 | `ReplogleWeissman2022_K562_essential` | 310,385 × 8,563 | `gene`, `non-targeting` |
  | rpe1 | `ReplogleWeissman2022_rpe1` | (prep on volume) | `gene`, `non-targeting` |

  **Caveat established 2026-11-26:** the four `bmb-<ctx>` L1 stores are *not*
  per-context — they pool the same 25 L0 sources and differ only by a 1–9 target
  mask (`experiments/k222-transfer-matrix/STORES-AUDIT.md`). The matrix's donor
  axis therefore comes from the L0 corpus, pooled per manifest context, and the
  in-context numbers already measured are the pooled-consensus arms.

  These are the same four contexts as the L1/L2 stores. The realized k222
  instrument used six donor contexts (the four panel lines plus hek293t/hct116
  negative controls) by four target rows, skipping the diagonal: **20
  cross-context cells**, with the already measured pooled arms as controls.
  Panel coverage is irrelevant here: the benchmark needs real perturbed cells
  and target labels, not panel targets — which is why the k039 finding (no
  public corpus covers panel targets in the missing lineages) does not block it.
- Report a 2×2…4×4 transfer matrix with anchors, refreshed on every engine
  change. This table, not the in-context table, is the one that predicts a
  competition score.
- Kill criterion (narrowed by the 2026-11-26 inventory; **avoided** — k222
  produced the full normalized matrix on 2026-12-15): the data exists, so the
  risk was build cost rather than procurement. If the matrix had not landed by
  2027-01-31, the fallback would have been two directions (k562↔rpe1) — the
  point is to have the
  number, not the largest possible table.

### 5. Signal content — from C to A

**A criterion.** The engine's inputs beat the *transplant* baseline on held-out
contexts, by a span-measured margin, and each addition is independently
pre-registered.

Evidence says the binding constraint is content, not the generator: k022 put
borrowed signatures at roughly half of measured transfer; k211/k212 showed
shaping knobs cannot manufacture direction.

**How, in priority order.**
1. **A sign-supervised head.** We own features that speak to sign correctness
   and have never been trained on it: cross-source agreement (`agree`,
   `n_sig`), z magnitude, `n_sources`, basal expression, network degree, and
   per-sample agreement from k036 (currently only hct116/hek293t — extend to all
   six sources). Target: predict "is this gene's sign right in a held-out
   context", trained LOSO across contexts, evaluated **only** cross-context.
   *Gate:* cross-context AUC ≥ 0.65 **and** a held-out `fid` gain ≥ 0.05.
   *Kill:* AUC ≤ 0.55 → sign confidence is not learnable from our features;
   stop, and spend the quarter on data instead. This is the single highest-value
   modelling bet on the board: `fid`/`reach` carry consistent unearned directional
   span and both read head purity. The signature/magnitude channels are real but
   separate contract-specific problems, not free channels.
2. **One bulk source (k210)**, priced end to end, adopted only if it moves the
   L1 consensus on covered targets by more than the mean-delta null.
3. **A second-lineage cell-level source** — the only thing that can raise the
   transfer number itself rather than the ranking inside a context.

### 6. Competitive execution — from D+ to A

**A criterion.** A full submission rehearsal, run three times on synthesised
panels, with no manual steps and a verified receipt; and a cadence discipline
that spends every available slot on a pre-declared probe.

**How.**
- `tools/rehearse_submission.py` — **built 2026-11-26 (k223) for the half we
  control:** it builds a synthetic panel, drives the shipped generator, writes
  the submission artifact, reads it back, and checks 11 contract properties
  (integer counts, gene axis, control block, exact library sizes, effect actually
  applied, h5ad round-trip), byte-identically across three repeats. It fails
  closed — five tampered artifacts are rejected — and its receipt names what it
  does **not** rehearse (`vcc prep`, scoring, upload, the real panel axis).
- Still to build for the A criterion: the same harness driving `vcc prep
  --dry-run` → `limits` → submit → poll → component capture, on a machine with
  the CLI. Until that exists, execution is C, not A.
- Hard check: any shipped amplitude/constant must have a count-domain sweep
  receipt (this one rule would have caught the 2026 bug).
- Slot discipline: one in flight, probes pre-declared, `limits` checked before
  assuming a slot was spent.

---

## Sequence

| phase | window | work | gate |
|---|---|---|---|
| **P0 instruments** | 2026-12-01 → 2026-12-19 | k214 scaled span; split-half ceilings; `metric-contract.md` + golden-arm CI; pre-registration enforcement + ledger backfilled; k212 ship decision | **mostly landed 2026-12-15 (k224):** all four anchors schema-v2, contract + static golden drift tests green; still open: executable golden-arm regeneration in CI and observatory/facts coverage |
| **P1 transfer benchmark** | **2026-11-27 → 2026-12-19** (moved ahead — the data is verified on the volume) | 4-context cell-level LOSO harness (k562, rpe1, jurkat, hepg2); multi-donor transfer matrix with anchors | transfer matrix published; in-context vs cross-context gap stated per context. **Done 2026-12-15:** k222 P1/P3 falsified, P2 held; magnitude/expression calibration exposed as the gap |
| **P2 sign head** | 2026-12-20 → 2027-03-15 (pulled forward to follow P1) | spec and cheap gate: **`docs/engine-v2-sign-head.md`**, k217 Gate A; wired downstream gate k225 | **Gate A passed early on 2026-12-15, but Gate B failed the same day:** LOSO sign AUC 0.730–0.774 in 4/4 folds, yet the frozen wired arm improved `fid`+`reach` together in 0/4 contexts and avoided a >0.02 policy-mean loss in 0/4 contexts. The fixed sign-wiring axis is killed; future use requires a new calibration/interface predeclaration |
| **P3 content** | 2027-01-15 → 2027-06-30 | k210 bulk source; any new cell-level lineage source; consensus rebuild with anchors | each source beats the null on covered targets, measured |
| **P4 rehearsal** | 2027-07-01 → 2027-08-31 | submission rehearsal ×3, mock panels end to end; runbook rewrite | three clean rehearsals, receipts on disk |
| **P5 window** | 2027-09-01 → close | pre-declared probes at the daily cadence; final entry chosen on anchored span, not vibes | last submission is the best anchored arm |

BMB remains a parallel but externally blocked track: its operator protocol is a
second, externally authored benchmark, but the initial outreach and public
fallback issue were opened 2026-11-24, one Gmail follow-up is recorded on
2026-12-01, and no reply/token/task package is recorded as of 2026-12-15. The
track reactivates if the operator supplies the token and package.

---

## What A would look like, numerically

| dimension | today (2026-12-15) | A target |
|---|---|---|
| anchors | **A−** — floor **and** ceiling for k562, rpe1, jurkat, hepg2 on the scored six-member contract; schema-v2 signed span tables; per-arm source receipts | every metric, every context, span-normalised (done); refresh automatically on engine change |
| discipline | **A−** — metric contract pinned and tested; frozen golden scorer reference exact; bit-determinism confirmed repeatedly; executable end-to-end golden regeneration is still environment-gated rather than CI | golden-arm digest in CI; metric contract pinned to the scorer revision |
| pre-registration | **A (going forward)** — enforced by `tools/check_preregistered.py` + a test; ledger published with held/falsified counts; run-level `measurement_only` escape | ≥90% filed, hit rate published, mechanically enforced |
| transfer | **B−** — the normalized 4×4 off-diagonal matrix has run once with anchors (k222): directional transfer is real, pooled superiority is context-dependent, and magnitude/expression calibration is the exposed gap | 2–4 context LOSO matrix, refreshed on every engine change |
| signal | **C+** — the learned sign head passes cheap Gate A with cross-context AUC 0.730–0.774 in all four folds and is not driven by the self row, but k225 shows the frozen wired interface destroys `reach` and policy mean; there is still no shippable downstream sign mechanism, and amplitude/interface conclusions remain reopened by k224 | sign head with cross-context AUC ≥0.65 and a held-out `fid` gain; ≥1 audited new source |
| execution | **C** — the artifact contract is rehearsed and fails closed (k223: 11/11 checks, byte-identical ×3, 5 tamper cases rejected); `vcc prep`, scoring and upload are still unrerehearsed | rehearsal ×3, constants gated by count-domain receipts |

---

## The things that could invalidate this program

- **VCC 2027 may not run, or may change metric family.** The instruments and the
  transfer benchmark are format-independent; the rehearsal and cadence are not.
  Re-check the format in 2027-Q2 before P4.
- **The transfer benchmark may be impossible** (no second-lineage cell-level
  data). The P1 kill criterion exists to surface that in January, not in
  September.
- **The sign head may fail.** k225 has now failed the first wired interface:
  direction was detectable at Gate A but the hard downstream wiring destroyed
  `reach` and the total recipe. Unless a new predeclared calibration/interface
  hypothesis passes cheaply before expensive scoring, the honest conclusion is
  that direction is not recoverable from public evidence at our scale, and the
  2027 bet becomes a data-acquisition program, not a modelling one. k225 has
  surfaced that decision early rather than leaving it until April.
