# Engine v2 — the sign head (program P2)

Status: **Gate A passed 2026-12-15; Gate B/P2b failed decisively in k225 the
same day**. Owner dimension: *signal* (C+ at best, not shippable). Written
2026-11-26, before any head was trained, so that its gates could not be moved
after the numbers arrived. The
numerical motivation below was revised after k224. The Gate A result is now
public in `experiments/k217-sign-head/`; the mechanism remains sealed. The wired
downstream gate below was still the decision that counted, and it failed: see
`experiments/k225-sign-head-gate-b/RESULTS.md`.

**Disclosure (policy: `docs/publication-policy.md`).** What is public here is the
*contract*: what the head must predict, why it targets those channels, the
leakage rules, and the gates it must pass. What is **not** public is how we would
build it — feature engineering, model family, fold construction, wiring and cost
live in a sealed design note whose digest is committed in
`experiments/_seals.jsonl` (`run_id: sign-head`, sealed 2026-11-26T15:07Z). The
first version of this document, published earlier the same day, described more;
git history keeps it, and that is stated rather than hidden. Everything below is
the part we are willing to defend in public before running it.

## Why this and not something else

Post-k224 schema-v2 spans say where the directional room is. At the best
corrected amplitude arm in each context, `pds` is already 0.77–0.86 of span,
while `reach` has only 0.20–0.30 of span. The magnitude/signature channels are
context-specific and must not be treated as free or dead; they are separate
problems. The directional gap this head targets is nevertheless consistent:

| context | best corrected amplitude arm | `fid` span | `reach` span | unearned `reach` |
|---|---|---:|---:|---:|
| k562 | `w-2p0` | 0.353 | 0.218 | 0.782 |
| rpe1 | `u-2p0` | 0.493 | 0.198 | 0.802 |
| jurkat | `u-2p0` | 0.726 | 0.296 | 0.704 |
| hepg2 | `u-2p0` | 0.763 | 0.246 | 0.754 |

Both direction channels are **read from the sign of the ranking head**, not from
magnitude (k211 established this from the pinned scorer):

- `fid` = (genes whose predicted-sign DE is correct) ÷ `max(|predicted sig|, N_conf)`.
  It is a *yield*: it moves when the fraction of correctly-signed significant genes
  rises, or when fewer genes are called.
- `reach` = the deepest `p_adj` prefix whose **running directional purity** stays
  ≥ `REACH_PURITY_FLOOR = 0.9`; below the floor it scores **zero**. It is a
  *ranking* metric: a prefix is worth more the deeper it stays clean.

Magnitude knobs cannot touch either (k211's 8 arms: γ and top-K both reproduced the
k038 frontier). What can is a per-gene, per-target estimate of **which way the gene
moves and how sure we are** — which is what this head is.

## What the head predicts

For a target `t` in a context `C` (unseen at fit time) and gene `g`:

```
s(t, g) ∈ [-1, 1]     signed confidence that g moves up (+1) or down (-1) in C
```

Two consumers, deliberately one score:

- **`reach`** ranks genes by `|s|` and walks the prefix, so a well-ordered `s` buys
  depth. The purity floor means a single confident-but-wrong gene near the top is
  expensive, so calibration matters more than recall.
- **`fid`** takes the top-K by `|s|` with `sign(s)` as the call. The existing
  agreement gate stays as a *feature*, not a competitor: after k224 it is positive
  only in rpe1 over its same-amplitude base and negative in k562/jurkat, because
  it removes genes rather than reordering them. A ranking head can keep the genes
  and fix their order.

## Features, in outline

Only what a submission can compute at inference time from things we already hold:
per-gene evidence statistics from the L1/L2 stores, **cross-donor sign
consistency** (the k019 finding in feature form — a gene whose sign flips between
cell lines is exactly where a borrowed donor fails), basal statistics from the
target context's own control block, a small number of target-side flags, and a
**self-gene indicator that is always reported separately**.

The specific columns, transformations, interactions and model choice are in the
sealed design note. The public commitment is the category list above: if a
proposed feature needs anything beyond stores, controls and target identity, it is
out of scope for this head.

## Labels and the leakage rules

- Labels are **measured signs** from the L0 evidence layer: `sign(z)` for
  `|z| > 1.96`, per (context, target, gene), context taken from the store manifest.
- Sign is used, not magnitude: `lfc` units differ by `lfc_kind`
  (`log1p-sc`, `log1p-norm-mean`, `norm-mean-diff`), so any magnitude target would
  need a per-kind rescale we have not validated.
- **LOSO by context.** Fit on the measured signs of three contexts, score the
  fourth's held-out targets. A context's own masked rows are never features: the
  `bmb-<ctx>` mask exists exactly to keep those out.
- Prevalence is reported with every AUC: most genes are unchanged, so AUC is
  computed on the significant subset and the base rate is printed next to it.

## Evaluation, in two stages with separate gates

**P2a — delta-space gate (cheap, Modal CPU, no cell scoring).**
LOSO AUC of `s` against measured sign, per fold. Report AUC on the significant
subset and **excluding the self-gene**. The k217 run-specific filing, sealed
before compute, refined the broad all-genes diagnostic into a deterministic
finite-z diagnostic sample because insignificant signs are noisy measurements
rather than clean binary labels; that clarification is now public in
`experiments/k217-sign-head/RESULTS.md`.

> Gate A: AUC ≥ 0.65 in ≥3 of 4 LOSO folds **and** AUC ≥ 0.60 excluding the
> self-gene row in ≥3 folds.
> Kill if AUC < 0.60 in ≥2 folds, or if the self-gene-excluded AUC is < 0.55
> anywhere (the head is then only learning the mechanical self effect).

**P2b — wired downstream gate (the only gate that counts).**
Wire `s` into the harness as `--stage signhead`, keep everything else identical,
and run 4 arms × 4 contexts at an amplitude/interface frozen in the P2b
predeclaration. The current corrected amplitude readings are `w-2p0` for k562 and
`u-2p0` for rpe1/jurkat/hepg2, but k224 reopened the amplitude/interface axis, so
the P2b filing must state the choice rather than inherit the withdrawn `s=4`/`s=1`
story:

1. base (today's shipped interface),
2. base + top-K by `|s|`,
3. base + `reach`-style prefix by `|s|`,
4. the best of the two, with the agreement gate stacked.

> Gate B: anchored `fid` **and** `reach` each improve by **≥ 0.05** in **≥ 2 of 4**
> contexts, with no context losing more than 0.02 of schema-v2 policy mean.
> Kill the axis in writing if `fid` + `reach` gains do not both appear, or if the
> gain lives only in the self-gene row.

2026-12-15 outcome note: the k225 Gate B numeric predeclaration was sealed in
`experiments/_seals.jsonl` (`run_id: k225-sign-head-gate-b`) before inference or
scoring. It froze the exact top-K/prefix/agreement-stack interpretation, the
per-context corrected amplitude/interface baselines, target agreement rules, and
a hard cost bound; the exact wiring remains private under the publication policy.
**Gate B then failed decisively:** P1 and P2 were falsified in 0/4 contexts. The
primary arm raised `fid` span in k562/rpe1 but lowered `reach` span by 0.21–0.27
in every context and lost 0.36–0.54 policy mean everywhere. The k225 fixed sign
wiring is therefore killed; any future use of the Gate A sign information is a
new calibration/interface hypothesis requiring its own predeclaration. One
metric-contract clarification remains important: the pinned scorer excludes the
current target gene from DE metrics and all panel target genes from `pds`, so a
self-gene row cannot directly drive the scored Gate B channels. The
self-exclusion burden remains decisive at Gate A, where the head itself was
evaluated.

**Known trap to avoid**: a head can raise raw `fid` while making the total recipe
worse. Any P2b arm must report every signed channel and the schema-v2 policy mean,
not only `fid`, or we will repeat k214's mistake of shipping a channel reshuffle.

## Staging and gates

| stage | work | decision |
|---|---|---|
| P2a | build features + labels, four LOSO fits, AUC | **Gate A — passed in k217** |
| P2b | 16 harness arms, wired | **Gate B — failed in k225; fixed wiring killed** |
| P2c | only if both pass: fold into the shipped recipe and re-anchor | ship |

If Gate A had failed, P2b would not have run and the signal dimension would have
stayed at C with a written reason. Gate A instead passed, but that only makes
P2b eligible for a separate predeclared decision; it does not authorise the
expensive wiring compute by itself. Splitting them is the point: the expensive
step is gated by the cheap one. Gate B has now failed, so P2c is closed unless
and until a new predeclared calibration/interface hypothesis earns its own cheap
gate. (Effort and cost estimates are in the sealed note; the actual Gate A cost
is published in the k217 receipt.)

## Why the axis might still be dead, in advance

- k033's trained State-class models lost to the transplanted consensus at Gate B
  (proxy wins that did not transfer). A head fitted inside the same corpus inherits
  that risk; the LOSO split is the mitigation, not a proof.
- The 2027 panel is *unfamiliar* contexts, so `s` must generalise to a cell line
  that is in no training fold. LOSO over four lines is the closest test we can run
  now, and it is weaker than the real thing. Stated here so a Gate A pass is not
  read as a guarantee.
- The self-gene effect is mechanical and free. If the head's value concentrates
  there, the axis is a repackaging of the consensus, not new signal.
