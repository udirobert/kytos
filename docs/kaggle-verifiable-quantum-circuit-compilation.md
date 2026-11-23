# Kaggle — Google Verifiable Quantum Circuit Compilation

**Competition:** [Google Quantum AI — Verifiable Quantum Circuit Compilation](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation)
**Host:** Google Quantum AI · **Library:** `kickmix` (open source, C++20 + Python, part of Qualtran)

## Timeline (all 11:59 PM UTC)

- 2026-10-22 — Start
- **2026-11-20 — Mid-Competition Milestone Prize** (highest public score; notebook must be public) — *just passed*
- **2027-01-04 — Longest Leader Prize cutoff** (qualifying notebooks + datasets must be public)
- **2027-01-13 — Entry Deadline + Team Merger Deadline**
- **2027-01-20 — Final Submission Deadline**

## Task

Compress three fault-tolerant bottleneck subroutines; score = **geometric mean**
of each task's improvement vs baseline. Approximations within each benchmark's
accuracy bounds are allowed. No quantum physics background or hardware required —
the intended loop is AI coding agents + classical optimization inside the closed
kickmix verifier.

| Task | Benchmark | Cost driver |
|---|---|---|
| `invsqrt` | Fusion energy — fixed-point 1/√x phasing for pairwise Coulomb (alpha-particle stopping power, warm dense plasmas) | qubits × Toffolis per shot |
| `dqi` | Combinatorial optimization — reversible Reed–Solomon syndrome decoders for Decoded Quantum Interferometry | cost includes an **upper confidence bound on decoder failure rate** |
| `dfthcsos` | Quantum chemistry — FeMoCo nitrogenase Hamiltonian block encoding: co-optimize tensor factorizations, Givens rotation trees, QROMs | cost covers the **whole block encoding**, not just ANGLE circuits; **ANGLE circuit >128 qubits is rejected** |

## Submission format

Zip archive (file submission, not a notebook rerun; scoring takes ~45 min):

- `invsqrt.kmb` or `invsqrt.kmx`
- `dqi.kmb` or `dqi.kmx`
- `dfthcsos/` folder: `angle_k_0` … `angle_k_<n-1>` (`.kmb`/`.kmx`, numbered
  from 0, no gaps) **plus `submission.npz`** holding the factorization
  (`U, W, H2_I, H1_I, Hsym_lower`) and Givens tree (`tree_edges`)

Full metric implementation is linked from the competition Evaluation section.

## Why kytos

The Cleveland Clinic/GQAI workstream already does quantum circuit compilation:
Laplacian CTQW compiled to OpenQASM 2 and verified against `expm`
(Pearson 0.991), QPU tomography on `ibm_fez`, Qiskit experience. This comp is
the same compile→verify loop with a different target library and scorer.

Supporting references:
- `aeroloop` — self-improvement harness pattern for the agentic search loop.
- `ratiocine` — "Ration" signed logbook → audit trail for circuit candidates.
- `soldersight`/`basanos` — deterministic grading + prove-before-ship discipline.

## Workstreams

1. **Environment** — install Qualtran + kickmix; run the official verifier on
   the baseline circuits for all three tasks; replicate each cost model locally.
2. **Per-task analysis** — invsqrt and dqi are single-circuit targets; dfthcsos
   is the richest (factorization + Givens tree + QROM co-optimization, 128-qubit
   ANGLE cap). Start with invsqrt/dqi for fast iteration, then dfthcsos.
3. **Agentic search loop** — propose kickmix rewrites → verify → keep
   improvements; aeroloop-style get-better-every-run with a signed run log.
   Remember the Jan 4 "Longest Leader" rule: notebooks + datasets must be
   public, so build the pipeline to be publishable from day one.
4. **Submission** — zip assembly per the format above; scoring takes ~45 min,
   so batch validations and respect daily submission limits.

## Kaggle-specific notes

- File submission, not a notebook — local compute does the work; Kaggle only
  scores the zip. This favors Modal-heavy search (kytos' existing pattern).
- Milestone prize (Nov 20) already passed — no prize for early leaderboard, but
  early public score still informs the Longest Leader race.
- Entry deadline Jan 13 is *after* work can start — but rules must be accepted
  before then; don't wait.

## Strategy (grounded in kytos VCC 2026 postmortem)

- **Geomean = weakest-link optimization.** Per-task improvement ratios are the
  components; the worst task dominates. Track all three ratios separately and
  focus search where the geomean actually gains — never trade one task for
  another (the one-metric-model failure in reverse).
- **Replicate cost models locally first.** The k037 lesson: byte-exact local
  scorer mirror before any optimization. Understand the verifier's statistical
  bounds (fuzz testing, bounded-error approximate correctness) before
  optimizing against it — don't overfit the fuzz distribution.
- **Harvest the rewrite space.** All kickmix/Qualtran transformations, prior
  comp results, and literature circuits are sources — the 222-datasets lesson.
- **Hard constraints are design inputs.** 128-qubit ANGLE cap, `submission.npz`
  factorization + Givens tree format, ~45-min scoring → batch validations,
  respect submission limits.
- **Build publishable from day one.** Jan 4 Longest Leader requires public
  notebooks + datasets — the pipeline must be shareable, not just the result.
- **Cut fast:** if a rewrite family yields no verified improvement in days,
  close the axis; file submission means Modal does the compute — spend it on
  verified candidates only.

## Research findings (Tavily sweep, 2026-11-22)

**Companion paper (arXiv 2610.23832, Khattar et al.):**
- kickmix gate set = reversible classical logic + diagonal phases +
  measurement-based uncomputation; builds/simulates >10⁸-gate circuits on one
  CPU core.
- **Verifier detail that matters:** non-interactive, seeds test inputs with a
  salted hash of the *submitted circuit* (Fiat-Shamir) — you cannot overfit
  to known test inputs; correctness is approximate within bounded error.
- **ecdsa.fail precedent:** the same workflow already ran as a public
  competition — **>100 participants, most with no quantum background, used AI
  agents to roughly halve Toffoli counts.** The agentic-search approach is
  proven at scale; this comp is the same loop on three new benchmarks.

**Practical resources:**
- `quantumlib/Qualtran` → `kickmix/` — official package + docs.
- `manwithacat/kickmix-macos` — memory-lean macOS fork (local dev on this
  Mac without WSL).
- `manas-vamsi/quantum-circuit-compilation` — a competitor's **public working
  repo**: `docs/scoring.md` (scoring reverse-engineered from official
  verifier), dated `notes.md` log, per-task folders, WSL setup scripts.
  Useful reference for repo layout and verify-script patterns — not for
  copying solutions.
- Data sizes: baseline `dqi.kmb` ≈ **886 MB**; invsqrt full verify ≈ 18 min
  CPU (20-sec smoke via `--max-x 65536`).
- Nature MI: *Quantum circuit optimization with AlphaTensor* — learned
  rewrite policies as an alternative search strategy.

## Compute placement (space-constrained Mac)

This Mac is storage/compute constrained — **all circuit build/verify/search
runs remote** per kytos AGENTS.md §1–3 (Modal first; the `dqi.kmb` baseline
alone is ~886 MB and a full invsqrt verify is ~18 min CPU — neither belongs
on this disk). The `kickmix-macos` fork exists for emergencies only.

- **Remote (Modal volumes):** comp dataset (`kickmix/`, `sample_submission/`,
  `verifiers/`), candidate circuit generation, fuzz-verify batches, the
  agentic search loop, submission zip assembly.
- **Local OK:** reading `docs/scoring.md`-style verifier source, small
  `.kmb` inspection, docs/run-log updates, orchestrating remote jobs.
- Follow kytos' existing external-compute order and guardrails; keep this
  comp's artifacts in their own namespace (§"Kytos rules compliance" below).

## Kytos rules compliance

This is a new external competition — keep it in its own doc namespace. Do NOT
reuse `cNNN-*` run prefixes, do not touch `experiments/_embargoed/`, and record
only public-leaderboard facts. Quantum work stays consistent with the existing
GQAI isolation rules (Qiskit/kickmix envs separate from `.venv`).

## Evolution

Kytos gains a circuit-compilation-for-cost track: the compile→verify→audit
plumbing built here is directly reusable for future quantum algorithm work,
and the agentic search loop generalizes to other verifiable-optimization comps.
