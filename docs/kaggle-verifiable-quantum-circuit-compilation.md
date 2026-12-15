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

## Status (2026-11-24) — every axis closed by a measurement

**Our portfolio: 33.17029 (entry `58802070`). Plateau band 33.17067. Leader 34.1528.
Public optimum: ours, on all three tasks.**

| axis | closed by | number |
|---|---|---|
| invsqrt precision bits | q007/q008 | champion is the minimum of `Q×C` over the lattice; 5 feasible alternatives 2.3–4.0% worse |
| invsqrt qubit count | q022 | reference family bottoms at `Q=258`, **32.4× worse**; accuracy within one bit of its floor |
| invsqrt C | q023 | 1,406.31 Toffolis (90.55% of static) + 240.38 synthesis; perfect accuracy recovers only 83.8 C, and buys less than the bits cost |
| dqi qubit count | q014 | 840 of 900 mandatory; `peak_live == Q` exactly, zero fragmentation, all 60 ancillas live simultaneously |
| dqi error factor | q014 | `R` = 1.1912604648 = `repetition_overhead`(Clopper–Pearson at 0 failures) — a benchmark constant |
| dqi Toffoli count | q016 | 189,147 unique ANDs (1.69× repeat, 152,019 singletons), runs of 1–2, no multiplier trees, 84% unconditional |
| dqi gate cancellation | q024 | **zero cancelling pairs in 318,972 gates** — the circuit is parity-clean |
| chemistry factorisation | q012 | residuals 0.019999998/0.020 and `E_gap` at its floor — no accuracy slack |
| chemistry stream width | q013 | J=4 costs +22.6% T for −1.7% Q; per-circuit cost is `A−2`, J-independent |
| chemistry loaders | q015 | **128/128 qubits**, ~186 free Clifords per charged Toffoli; naive QROAM is 1.8× worse |
| chemistry `k2` | q016 | the model's own heuristic picks 4; reaching 3 needs `β≤3` or `R·C·B≤2,304` — a +2.5 geomean that no submission can reach |
| public inventory | q017–q020 | 40 datasets, 1,840 circuits, 367 families; best public submission **31.69** |

**What reaching the leader would take:** ~9.15% off one task term (+0.98). The
nearest concrete targets are `C ≤ 1,599.35` on invsqrt (a 71× better error margin,
unreachable), −28,950 Toffolis/shot on dqi (a 9% cut in a parity-clean
straight-line decoder), or −90 Toffolis/circuit on chemistry inside the 128-qubit
cap. All three are new constructions, not searches — and no public artifact has
more than 1% on us in any direction, so the leader's artifact is private.

**The one documented gain left** is the nine-Toffoli dqi rewrite the plateau's v12
ships (+0.0004, joining the tie band). `q024` rules out recovering it by
cancellation; it is a semantic zero-test rewrite, and the gap it closes (0.00038)
is 100× smaller than a single salt draw's effect on a dqi score (+0.46%).

## Round 3 — the plateau is architectural, not a precision tune (2026-11-23)

**Our position.** `q003_r1_champ` (ref `58787769`, submitted 2026-11-23 16:49 UTC,
COMPLETE) scored **public 1.02274**. Leaderboard top is **34.1528**; the visible
top 200 all sit in a 33.17–34.15 band, and dozens of teams are on *exactly*
**33.17067**.

**The metric is a geomean of three per-task improvement ratios**, verified against
our own submission: `(2072622.89 / 1941280.56) ** (1/3) = 1.0221` reproduces the
1.02274 we got with the baseline dqi and dfthcsos files. Consequences:

- A win on one task cannot move the board: perfect invsqrt alone caps at ~1.07.
- 33.17067 needs a ratio product of `33.17067 ** 3 = 36,494`, i.e. roughly
  **33× per task**. The two tasks we never touched are where the entire gap is.

**What the plateau actually is.** It is a *public, collaborative artifact stack*,
each file pinned by sha256 and reused by everyone:

| Task | Public artifact | Cost | Our submitted file |
|---|---|---|---|
| invsqrt | `bb676b95` (varianceofx's edit of rithvikredrouthu's `d2148a7c`) | **37 qubits** | 256 qubits, 7,327 Toffolis |
| dqi | `4b572141` (tonylica), 10 gate rewrites | **900 qubits, 316,124 Toffolis/shot** | baseline: 1,893 qubits, 5,725,110/shot |
| dfthcsos | maoxin123 3,357-T loaders + prvsiyan-refit table | 3,357 T/pass | baseline loaders |

The documented 33.17 build (`goodpjw2008/qcc-dqi-zero-test-cuts-lb-33-17067`,
v12) wins **+0.0004 over its own previous version** by removing nine Toffolis per
shot, from rewriting zero-test gates whose control is implied by the others.
That is the resolution the field is competing at.

**Reproduced and measured (`q009`, 2026-11-24).** The three artifacts were
located across 8 public Kaggle datasets by SHA-256 (no filename trusted) and
scored with the **unmodified official verifiers**:

| Task | Public artifact, measured | Baseline | Ratio |
|---|---|---|---|
| invsqrt | **60,927.58** · Q=37, C=1,646.7 | 2,072,622.89 | **34.02×** |
| dqi | **3.0504e11** · Q=900, T=316,131, R=1.1913 | 2.4439e13 | **80.12×** |
| dfthcsos | **2.5109e8** · λ_eff 46.918, T_tot 13,214, Q_tot 405 | 3.3556e9 | **13.36×** |
| **geomean** | | | **33.148** |

**Submitted and scored 33.17029** (entry `58802070`, 2026-11-24 00:22 UTC;
Kaggle rejects the upload unless the file is literally named `submission.zip`).
The 0.022 gap between prediction and outcome has a clean explanation: q001's
locally measured invsqrt baseline (2,072,622.89) sits **0.200% below the
competition's published reference** (2,076,774.23). Redo the same arithmetic with
the published baselines and it gives **33.17033** — a 0.0001% match. The cost
model and the verification pipeline are sound; one baseline constant was stale.

Standing: 106 teams tie at 33.17067 and the visible top 200 are all above us, so
this ranks just outside — by **0.00038**, which is exactly what the plateau
notebook's v12 release bought by deleting nine Toffolis per shot. Our portfolio
*is* its v11. The gap between 1.02274 and the plateau was three files; the gap
between us and the plateau is one documented gate rewrite.

Two measured caveats. The public invsqrt sits at
`worst_error_over_tolerance` **0.99947** — 99.95% of its budget, designed to the
boundary, so it has no headroom for edits. And re-running the same dqi file under
a second salt (`--salt kytos-probe-1`) drew one failed shot and moved the score
**+0.46%** (3.0504e11 → 3.0644e11, R 1.1913 → 1.1967): the private score of a
dqi file is partly a draw, worth ~±0.15% on the geomean.

**So our q002–q004 axis is dead, and the diagnostic says so numerically.** Round
2 spent 8 candidates on register-bits tuning; all 8 were rejected by the
fixed-point model before a circuit was built (`MODEL_FAIL`). `q007` re-adjudicated
them over the full 3,133,452-point domain: every one exceeds tolerance
(err_ratio 1.057–2.374). The model is *exact*, not optimistic — the champion
models 0.9251 and the verifier measured `worst_error_over_tolerance` 0.9251, the
reference models 0.4769 against the paper's 0.4765. The champion sits at 92.5% of
its error budget; every one-bit cut of sb/pb/rb at `delta_bits=12` is out.

`q008` then built and smoke-verified the five configurations that the sweep said
were feasible — including `delta_bits=13` with `square_bits=27`, a knob neither
earlier round had in its lattice. **All five are worse (2.3–4.0%), and the
reason is structural:** the workspace register is
`max(square_bits, product_bits+2, result_bits+1)`, so at the champion's corner
(pb=27, rb=28) the workspace is pinned at 29 by pb+2 = rb+1, and cutting
`square_bits` buys no qubit. The five builds land at Q=258–259, never 255. The
champion is the **minimum of Q×C over the precision lattice** — a real optimum,
not luck. Axis closed.

**Where the next point actually lives (`q010`, before doing any of it).** The
score is a geomean of ratios, so a unit of each cost term is worth
`G/3 x dR/R`. At the plateau that is brutally asymmetric:

| Task | −1 Toffoli (or T-equiv) | −1 qubit | a qubit equals |
|---|---|---|---|
| invsqrt | +6.7e-3 | **+0.2986** | **45** C-units |
| dqi | +3.5e-5 | +0.0246 | **703** Toffolis/shot |
| dfthcsos | +8.4e-4 | +0.0273 | 33 Toffolis |

The field's current frontier — the gate rewrite in v12 — is worth **+3.5e-5**,
i.e. their entire nine-gate release bought +0.0003, while **one invsqrt qubit
would buy +0.30, 8,500x more**. Nobody is working where the score is. The caveat
is feasibility, not value: the public invsqrt is at 0.99947 of its error budget,
so a qubit there is a redesign; dfthcsos `Q_tot`=405 is a *modelled* workspace
(uncapped by the 128-qubit rule), which is the cheapest place to test the
hypothesis first.

**And chemistry is where that value actually sits (`q011`).** Decomposing the
shipped dfthcsos artifact with the verifier's own formula:

```
Q_total 405 = outer_p 40 + inner_p 43 + J*brot 35 + max_temp 287
T_total 13,214 = angles 6,714 + outer 337 + inner 4,213 + givens 1,950
```

The **uncapped modelled workspace is 71% of Q_total** (inner state prep, 287),
while the 128-qubit ANGLE circuits — the cap the task description leads with —
contribute 82. Inverting the cost model on the measured Toffolis pins the shipped
factorization to **(R, B, C) = (46, 127, 9)** at N=76, β=7, χ=10. `B` is a
submission parameter, and shrinking it improves *both* cost terms (the QROAM word
narrows and the sequence shortens):

| B | inner_temp | Q_total | T_total | predicted Δgeomean |
|---|---|---|---|---|
| **63** | 270 | 388 | 11,405 | **+2.17** |
| 95 | 287 | 407 | 12,322 | +0.73 |
| 127 (shipped) | 287 | 407 | 13,214 | −0.05 |

**But the feasible set is empty there (`q012`).** The verifier's own metrics on
that artifact, at nine significant figures:

| Constraint | Value | Bound | Used |
|---|---|---|---|
| Frobenius residual 1 | 0.019999998 | 0.020 mHa | **99.99999%** |
| Frobenius residual 2 | 0.019999998 | 0.020 mHa | **99.99999%** |
| E_gap | 3.914898003 | 3.914898 | **100.0000001%** |
| Λ | 283.10 | 49.0 | 578% (slack) |

Both residuals and the gap floor are pinned to the last digit — the artifact
rides the constraint surface, which is exactly right for minimising
`λ_eff = √(Egap(2Λ−Egap))`. `B` is what buys accuracy, so with zero residual
slack a coarser expansion has nowhere to go: the whole `B`-sweep is **outside**
the feasible set. Chemistry *factorization* axis closed; the earlier "wrong side
of the curve" reading was right about the arithmetic and wrong about feasibility.

**The last accuracy-neutral lever also loses (`q013`).** `J` (the ANGLE stream
width) is 7 qubits each in `Q_total`, so shrinking it looked free. Measured on
the reference loader builder with the official verifier:

| J | circuits | per-circuit T | T_total | Q_total | S |
|---|---|---|---|---|---|
| 5 (shipped) | 15 | 1,217 | 43,010 | 405 | 8.17e8 |
| 4 | 19 | 1,217 | 52,746 | 398 | 9.85e8 |

−1.7% qubits for **+22.6%** Toffolis: shipping J=4 would have cost **2.0 geomean
points**. The per-circuit cost is *identical at both J* and equal to `A−2`
(1,217 at A=1,219) — the segment tree is paid once per circuit, so
`T_angles = 2·⌈75/J⌉·1217` and J=3, 2, 1 are worse by construction, no runs needed.

Incidental: those loaders cost **1,217 Toffolis/circuit against the shipped
artifact's ~224** — a 5.4× leaner design that spends 82 ancillas on batching.
The plateau artifact beats the platform's own reference generator by 5×; anyone
starting from the reference loader starts 5× behind.

**Chemistry is exhausted at parameter level** — factorization locked by the
accuracy bounds (q012), streaming a losing trade (q013). Remaining upside needs a
loader that amortises the tree across circuits.

**The audit for a cheap term came back empty (`q014`).** Four questions, four
measurements:

| Question | Answer |
|---|---|
| Is there a fourth task family we have not entered? | **No.** The score is a geomean of exactly three; our own 1.02274 reproduces as `(2072622.89/1941280.56)^(1/3)` |
| Are there free qubits (padding, fragmentation)? | **No.** `peak_live` equals `Q` exactly on both artifacts, zero untouched indices, zero fragmentation — a qubit-permutation relabel cannot lower `Q` at all |
| How much of `Q` is mandated? | invsqrt **22/37** (`x` = 2·n_p+2); dqi **840/900** (`S0..S69` × 12 bits; `E*` are classical) |
| Is the dqi error factor movable? | **No.** `R` = 1.1912604648 is exactly `repetition_overhead(Clopper-Pearson at 0 failures, 102,400 shots, δ=2⁻¹²⁸)` — the artifact is a perfect decoder |

Since `km.Circuit` has no gate iterator, the liveness measurement used
`to_file(format='kmx')`, which round-trips exactly (37 qubits both ways,
identical `operation_statistics`) and exposes each instruction in text. The
dqi scratch is exactly the extended-Euclid working set (A,B,U,V at 13 bits plus
counters), and all of it is live simultaneously — real workspace, not
bookkeeping.

The DQI test distribution also closes the decoder fast-path idea: `k` (errors per
shot) is drawn with probability `w_k²` from the eigenvector of the DQI matrix,
which concentrates at **31–32 of the 35** correctable errors (mean 31.05, 77.5%
of shots at k ≥ 30, P(k ≤ 10) ≈ 1.6e-12). There is nothing to skip, and the
artifact already skips almost nothing (mean 316,131 vs static 318,972 Toffolis).

**And chemistry's closure now has a mechanism per axis, not just a sweep.** The
cost model reproduces the shipped artifact from `(R,B,C,N,χ,β) = (46,127,9,76,10,7)` —
`inner_temp` 287 (QROAM 282 + uniform 5) and `outer_persistent` 40 exactly — and
then every parameter in it is pinned by a named constraint: `N`=76 is the
Hamiltonian, `χ`=`KEEP_BITS`=10 is fixed by the competition, `β`=brot is pinned
by `error_1` = 0.019999998/0.020 (it is the only metric that shrinks with brot),
`B` by `error_2` at the same ratio, `E_gap` rides its strict floor, and Λ=283.10
is a *cost* of the factorization (λ_eff increases in Λ) rather than slack —
the 49.0 floor is a lower bound. Even the cost model's internal QROAM factor
`k2`=4 is forced: `k2`=5 would need `β(N−1)` ≤ 569 and landing on `k2`=3 would
need `β` ≤ 3, which `error_1` forbids.

**What it costs to matter.** Since the board is a geomean of three: 1% off any
task's gate channel is **+0.111**; 1% off `Q` is +0.111 (invsqrt, dfthcsos) or
**+0.221** (dqi, `Q²`). The leader is 1.0915× the plateau, i.e. **~9.15% off one
task term = +0.98**. Joining the 33.17067 band is the documented nine-Toffoli
dqi rewrite (+0.0004); beating it is a dqi inner-loop rewrite (9% of 316,131
Toffolis) or an invsqrt redesign that buys 3.3 of its 15 scratch qubits inside
2⁻²⁴ tolerance. Both are research-level.

**The loaders — the one term the verifier measures rather than models — are at
128/128 qubits (`q015`).** `T_angles` is 6,714 of `T_total` 13,214 (51%) and it
is the only cost term the verifier *measures*, so it is the last place a
submission has freedom. Reading all 15 shipped circuits:

| circuit | Q | Toffolis | CX | CZ | Z | HMR |
|---|---|---|---|---|---|---|
| `angle_k_0` | **128** | 245 | 41,757 | 8,293 | 1,449 | 147 |
| `angle_k_1` | **128** | 240 | 40,959 | 8,340 | 1,438 | 144 |
| `angle_k_2` | **128** | 217 | 30,638 | 82 | — | 82 |

Every circuit is at **exactly the 128-qubit cap** and spends ~186 free Clifford
gates per charged Toffoli. That is the whole design philosophy: only
Toffoli-like gates are charged, and the ANGLE circuits' own qubits are not
charged in `Q_total` at all (their 82-qubit workspace is below the inner prep's
287, which sets the max), so the cap is the only thing stopping a submission
from buying Toffolis with qubits — and it is fully spent.

There is no parameter move left here, and the axis is expensive to misread in
both directions: a naive QROAM over the same 1,219-address table with the same
35-bit output floors at **398** Toffolis (k=3), 1.8× *worse* than the shipped
224, so the shipped loaders already exploit table structure. Matching the leader
needs **−90 Toffolis/circuit inside 128 qubits** (224 → 134, a 40% cut), which
is a new construction, not a sweep. This also hardens `q013`: the J conclusion
was measured on the reference construction, and the shipped one is likewise
~J-independent per circuit (217–245 across all 15), so the sign does not change.

**And dqi has no surgical target either (`q016`).** Its `T` is the only term on
the board with theoretical room, so the shipped 617 MB circuit was mapped line by
line (69,836,333 instructions): **only 0.457% of them are charged.**

| opcode | count | charged |
|---|---|---|
| CX | 38,856,018 | no |
| BIT_INVERT | 20,687,847 | no |
| BIT_STORE0 | 5,425,604 | no |
| CZ / Z / SWAP / X / HMR / R | 3,059,521 | no |
| **CCX** | **312,254** | **yes** |
| CCZ | 6,718 | yes |

The metric rewards exactly this design: 20.7M free classical-control inverts and
38.9M free CX per 312k ANDs. And the ANDs are **not** a periodic unroll —
189,147 distinct `(c₁,c₂,t)` triples (1.69× repeat, 152,019 singletons), AND-runs
dominated by length 1–2 with no multiplier trees anywhere, 84% of them
unconditional. There is one ~126-fold repeated sub-block (~9% of the CCX), which
is the only periodic structure present. The circuit is also *not* the platform's
reference decoder scaled down (that one is 5,725,110 Toffolis at 1,893 qubits):
its author already re-derived the algorithm.

**The largest number found all session is on chemistry, and it is not
reachable.** The cost model's inner QROAM factor is a piecewise trade with a far
better point than the one the shipped artifact sits on:

| `k2` | `inner_temp` | `T_total` | `Q_total` | `λ·T·Q` |
|---|---|---|---|---|
| 4 (shipped) | 287 | 13,214 | 405 | 5.35e6 |
| **3** | **144** | 16,382 | **262** | **4.29e6** (−20%) |

That is **+2.5 geomean — a clear lead at 35.7**. But `k2` is not a submission
parameter: `verify.py` builds `SpinFreeData_V1(optimize_qubits=True)` and its
helper scans `k2` downward from 6, breaking at the first value whose temporary
fits under `β(N−1) = 525`. To land on 3 it would have to skip `k2`=4 (282 ≥ 525
is false), so it can only happen if the QR start is already ≤ 3 —
`R·C·B ≤ 2,304` against the accuracy-pinned 52,578 — or if `β ≤ 3`, which
`error_1` forbids. **The plateau's chemistry point is the verifier's own
heuristic choice, and it costs every team the same 20%.**

**Then we went looking for inventory instead of engineering — and found the field's
own ledger (`q017`–`q020`).** The competition publishes *corpora*, not single
submissions: a keyword sweep finds **40 live VQCC datasets**, and
`asteriospanoras/qcc-circuit-atlas` ships a complete map —

| table | rows | what it carries |
|---|---|---|
| `circuits.csv` | 1,840 | every public circuit, with `qubits`, `toffoli_static`, author, `verified_score` |
| `public_manifest.csv` | 444 | every submission with `R,B,C,J,brot,KEEP_BITS,error_1,error_2,Λ,E_gap,λ_eff,T_total,T_angles,Q_total` |
| `families.csv` | 367 | chemistry families with loader sha256s and verified scores |

**Our three files are the cheapest published on every task.**

| task | best public (their own verified numbers) | ours | advantage |
|---|---|---|---|
| invsqrt | 78,673.6 (and their own `best/` 44-qubit file at 75,170) | **60,927.58** | 1.29× |
| dqi | 3.738e11 (`dqi_zero_failure_cost`) | **3.0504e11** | 1.23× |
| dfthcsos | 2.9498e8 | **2.5109e8** | 1.17× |

Their best assembled submission is **31.69054**; we are at 33.17029. The atlas
does not even contain a 37-qubit invsqrt (its minimum is 46), which is precisely
why its frontier sits two points below us. **The leader's 34.1528 is not in the
public record.**

The ledger also closes `J` from the field's side: 313 of 367 chemistry families
use 15 loaders, and **all ten families with a verified score use 15 loaders**.
The alternatives exist (19, 25, 30, 11, 10, 9, 8, 4, 1 loaders) but are
unverified, and the geometry says why — at `brot`=7 the word registers alone are
`7J` qubits, so `J`>16 cannot fit the 128-qubit cap, and the 19- and 75-loader
builds must run at `brot`≤5, which `error_1` forbids.

**And the one candidate that looked like an upgrade lost for a nameable reason.**
Screening all 23 published invsqrt circuits on `Q·(Toffoli+T/4)` ranked
`alt_tony_0023` (39 qubits, 1,452 Toffolis) *above* our 37-qubit champion
(56,637.75 vs 57,553.50 static). Full official verification:

```
status PASS · score 61,696.23 · num_qubits 39 · worst_error_over_tolerance 0.99982
toffoli_count 1,339.88 · toffoli_equivalent 1,581.95  ->  242.07 of synthesis T
```

The 242 C-units are **rotation-synthesis T** (`0.56·log2(1/ε)+5.3` per
non-Clifford rotation), invisible in `num_t_like`. Our champion's `C` is almost
pure Toffoli (1,646.69 = 1,644.19 + 10 T/4): its angles are all Clifford/T, so it
pays *no* synthesis. The candidate's 6% gate saving is eaten by that plus the two
extra qubits, and shipping it would have taken us **down to 33.032**.

**The 30-qubit invsqrt is closed by the reference's own model (`q022`).** The
target was 30 qubits at `C ≤ 2,031.95`. The platform's reference generator ships a
*classical* fixed-point model of its own arithmetic, so 21 precision schedules
were scored over the full 3,133,452-point domain in numpy and the 11 that pass
were built for exact counts:

| schedule | err/tol | Q | Toffolis | `Q·C` |
|---|---|---|---|---|
| reference defaults (14/17/28/28/29) | 0.477 | 260 | 7,735 | 2,011,165 |
| **best in family** (14/17/28/**27**/29) | 0.920 | **258** | 7,645 | **1,972,475** |
| square 26 / product 26 / delta 12 / coef 16 | **>1 (fails)** | — | — | — |
| **our champion** | 0.99947 | **37** | **1,553** | **60,927.58** |

The family is **32.4× worse at its best point**, and every width is within one
bit of failing — so there is no over-provisioned precision to trade for qubits.
The reason is structural: the pipeline holds `x` (22) + a unary leading-zero
register (10) + `y0` (17) + `y0²` (28) + `M·y0²` (28) + the result (29) at once.

Reading the champion's 60,789 instructions explains the 37 qubits: **1,278 `HMR`
sites and 2,271 condition blocks**. Measurement-based uncomputation replaces the
reference's full reverse pass, which is what lets registers be reused instead of
held. Its 15 scratch qubits are live through ~98% of the circuit and `peak_live`
is exactly 37, so there is no scheduling slack — the 37 is an algorithmic
achievement, 32× cheaper in qubits *and* 5× cheaper in gates than the reference.

**Correction, and the exact decomposition of invsqrt's C (`q023`).** The claim in
`q022` that the champion's executed Toffoli count is 5.9% *above* its static count
was wrong: I compared the verifier's `toffoli_equivalent` (1,646.69) with the
static count (1,553) and read the difference as execution overhead. The verifier's
own `toffoli_count` is **1,406.31**, i.e. **90.55%** of static — conditional
execution *saves* 9.4%, exactly as it should. There is no inflation to remove.

`C = 1,646.69` decomposes as:

| component | C-units | share |
|---|---|---|
| mean Toffolis/shot | 1,406.31 | 85.4% |
| rotation-synthesis T (961.5 T over 55 `Z_POW`, 17.48 T each, ε ≈ 2.8e-7) | 240.38 | 14.6% |

The synthesis term is the only movable part, and it is **shallow**: ε scales with
the leftover tolerance, and the champion has spent all but 0.053% of it, so

| simulated accuracy margin | synthesis C recovered | geomean |
|---|---|---|
| ×2 | 7.7 | 33.22 |
| ×10 | 25.6 | 33.34 |
| ×1000 | 76.7 | 33.70 |
| perfect (unreachable) | **83.8** | 33.75 |

Buying that margin with extra fixed-point bits loses outright — a 10× error cut
costs ~3.3 bits, ≈140–280 Toffolis in a 35-bit pipeline = 35–70 C, against the
25.6 it recovers. And the angle-LP route was already run by another team
(minimum margin 22,067,537 → 22,102,972 units, +0.16%), because the residual
error is structural truncation, not angle choice. Matching the leader from this
task alone needs **−47.34 C**, i.e. a margin 71× better than the champion has —
which is why invsqrt is closed at both ends.

**And the mechanical half of the nine-gate rewrite yields nothing (`q024`).** A
sound Toffoli-parity pass — identical `CCX`/`CCZ`/`CSWAP` on the same qubit tuple,
nothing touching those qubits in between, condition stack unchanged, both
occurrences deleted — swept all 69,836,333 instructions and **318,972 charged
gates and found zero pairs.** The circuit is parity-clean, so the v12 gain came
from semantics (controls implied by the enclosing branch), not cancellation, and
it is not reachable by optimising the gate list. Two bugs in my own first pass were
caught before the number was trusted: it deleted only one occurrence of a pair, and
its soundness test could never fire — both are recorded in
`experiments/q024-dqi-peephole/facts.json`.

**Revised plan (replaces "search the precision space").**

1. ~~Reproduce the public artifacts and verify them with the unmodified official
   verifiers~~ **done — `q009`, geomean 33.148 reproduced.** Attribution matters:
   these are rithvikredrouthu/varianceofx (invsqrt), tonylica (dqi),
   maoxin123/prvsiyan (chemistry), Apache-2.0 via syed3000's generator line.
2. Our own search goes on top of them: gate-implied-control rewrites (the current
   frontier, +0.0004/version), then cost-model structure.
3. Integrity gate: `alexchilton/33-17-lb-which-circuits-survive-private-salt`
   exists because the private re-verification re-draws the salt — a public score
   can be a lucky draw. Anything we ship must be verified under multiple seeds,
   not one.
4. Do not rebuild a from-scratch decoder again. Three days of round 1–2 produced
   −7% on one task against a field that is 33× ahead on three.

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

This is a new external competition — keep it in its own doc/run namespace. Do
not reuse `cNNN-*` run prefixes, and do not use the retired VCC
`experiments/_embargoed/` mechanism: the Longest Leader prize requires public
artifacts, so `qNNN` receipts are public by design and rendered in the
Observatory's quantum-compilation chapter. Quantum work stays consistent with
the existing GQAI isolation rules (Qiskit/kickmix envs separate from `.venv`).

## Evolution

Kytos gains a circuit-compilation-for-cost track: the compile→verify→audit
plumbing built here is directly reusable for future quantum algorithm work,
and the agentic search loop generalizes to other verifiable-optimization comps.
