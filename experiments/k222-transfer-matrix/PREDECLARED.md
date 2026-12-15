# k222 — the P1 transfer matrix: can one cell line predict another's cells?

Filed **before** compute. Run dir `experiments/k222-transfer-matrix/`.

## What forced this design

The four `bmb-<ctx>` L1 stores were audited first and are **not** per-context: all
four are the same pool over the same 25 L0 sources, differing only by a 1–9 target
mask (`masked_rows` 968/1061/1084/945, and the store list is byte-identical across
the four manifests). So everything measured in k207c/e and k218–k221 applied **one
pooled donor** to four different cell lines. That is a legitimate number — it is the
situation a challenge panel puts you in — but it is not a transfer matrix, and the
source axis cannot come from those stores.

The matrix therefore takes its **donors from the L0 evidence layer**
(`/kytos-vol/k201-evidence`), pooling each donor context's own measured deltas by
inverse variance over its own stores only, never mixing `lfc_kind`. Bulk assays are
excluded (a bulk log-FC is a different estimand). The diagonal (`target == donor`)
is skipped as leakage: in-context numbers come from the pooled arms already measured.

Interface held fixed across every cell: **dense** (no `de_prob` weighting, since that
weight is a property of the pooled store, not of the donor) at the target's own swept
amplitude (k562 4, rpe1 1, jurkat 4, hepg2 4), 150 held-out targets per row.
**Superseded before compute by Amendment A1 below.**

## Predictions

**P1 (the pooled donor beats every single cell line by ≥0.04 anchored mean, in ≥3 of
4 rows).** A single screen is one assay of one line; the challenge-relevant donor is
the pooled one. *Falsified* if any single-cell-line donor lands within 0.01 of the
pooled dense arm in ≥2 rows.

**P2 (k562 is the top single donor for at least 2 of {rpe1, jurkat, hepg2}).** k562
contributes 8 of the 25 sources and the largest target coverage, so if any single
line is a general donor it is this one. *Falsified* if k562 is the top single donor
in ≤1 of those three rows.

**P3 (unrelated lines are negative controls: hek293t and hct116 donors sit ≥0.05
below the pooled arm in every row).** They share neither lineage nor assay family
with the panel-side contexts. *Falsified* if either reaches within 0.05 of the pooled
arm in any row — which would say transfer is generic and donor choice barely matters.

## Read rules

- Schema-v2 `policy_mean` values only, per row, against
  `experiments/anchors/<ctx>-cell-vcc2026.json`.
- Report `n_scored` per cell: donor coverage differs by context and a row that
  silently scored 60 of 150 targets is not comparable to one that scored all.
- A cell where the donor covered <50 targets is reported as under-covered, not
  ranked.

## Amendment A1 — normalized matrix, accepted before compute 2026-12-15

This amendment supersedes the original amplitude and donor-unit implementation
before any matrix arm has run. It is a transparent pre-run amendment, not a post
hoc repair; P1–P3 remain the filed predictions.

**Interface.** Every matrix cell is dense (no `de_prob` weighting) at amplitude
**`s = 2.0`** in every target context. This is the best schema-v2 dense policy
mean in all four contexts (k562 0.2470, rpe1 0.3337, jurkat 0.3352, hepg2
0.3052). The implementation uses `MATRIX_AMP`, not the older weighted-experiment
`DE_AMP` constants.

**Donor-unit selection.** A donor may use exactly one `lfc_kind`. For each donor
the implementation chooses the kind with the largest distinct coverage of the
held-out target union; ties break by store count, then kind name. Stores of other
kinds are excluded and named in the `donor_build` receipt. This matters most for
jurkat, whose small `datlinger17` `log1p-sc` store must not be pooled with the
much larger `nadig24` normalized-mean store.

**Magnitude normalization.** Raw donor magnitudes are not comparable across
`lfc_kind`s. Before applying `s`, each donor target vector is rescaled to the
target-context pooled L1 raw `lfc_hat` vector: the scale factor is

```text
||pooled_lfc_hat||2 / ||donor_lfc||2
```

computed only over genes present and finite in both vectors. The factor then
multiplies the donor vector on its full donor axis. A target fails closed —
reported as under-covered/zero-norm, not silently rescaled — when fewer than
1000 shared finite genes are available or either norm is zero/non-finite. The
matrix therefore measures donor pattern/sign transfer with magnitude calibrated
to the public pooled reference; it does not claim that raw unlike units are
comparable. Every scored receipt records the scaling-policy summary and factor
distribution.

**Why this amendment exists.** k224 withdrew the schema-v1 amplitude readings
used in the original design. A same-day implementation audit also found that
`DE_AMP` disagreed with the filed hepg2 amplitude and that `donor_build` did not
yet enforce the one-kind rule. Those defects are corrected in the implementation
before compute. At the time this amendment was accepted, the remaining blocker
was the Modal workspace spend cap and no k222 matrix compute had run.

## Status 2026-11-26

Filed, tooling built, **not run**. The Modal workspace hit its spend limit
(`Workspace ac-nkZHV4604xFXDKVAUm6j5A has exceeded its spend limit`) on the
`donor_build` stage, so no matrix arm has been produced and no prediction has
been scored. Nothing above is evidence yet.

Built and verified before the block:

- `--stage donors` — donor availability audit (`STORES-AUDIT.md` has the table).
- `--stage donor_build` — writes compact `donors/<ctx>.npz` per donor cell line
  from L0, one full-matrix read per store instead of one per target.
- `--stage matrix` — spawns the off-diagonal cells, skipping `target == donor`.

Unblock: raise the workspace spend limit (or add credits), then run
`--stage donor_build` followed by `--stage matrix` under Amendment A1.

## Completion 2026-12-15

The normalized matrix has now run under Amendment A1 and the predictions are
scored in `RESULTS.md`: **P1 falsified, P2 held, P3 falsified**. Nothing in the
prediction text above was edited after compute. The accidental 40-target pilot
is preserved but excluded; the filed 150-target matrix is the evidence.
