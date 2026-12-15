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

- Anchored means only, per row, against `experiments/anchors/<ctx>-cell-vcc2026.json`.
- Report `n_scored` per cell: donor coverage differs by context and a row that
  silently scored 60 of 150 targets is not comparable to one that scored all.
- A cell where the donor covered <50 targets is reported as under-covered, not
  ranked.

## Status amendment 2026-12-15 — do not run as originally parameterized

k224 changed the amplitude record before any matrix compute ran. The operating
amplitudes named above (`k562 4, rpe1 1, jurkat 4, hepg2 4`) were inherited from
schema-v1 aggregate readings and are no longer a settled interface choice. The
implementation constant is also inconsistent with the filed text (`DE_AMP` still
uses hepg2 `1.0`). A same-day implementation audit found a second violation:
`donor_build` pools every usable store for a donor without enforcing the
one-`lfc_kind` rule above, so the mixed-kind jurkat donor would not mean what
this document says it means. Raising the Modal cap alone is therefore **not
sufficient**: before `donor_build`/`matrix` starts, file a dated amendment
selecting the dense amplitude/interface from the schema-v2 anchors, update
`DE_AMP` to match, implement and verify the donor-unit selection rule, and state
how donor magnitudes are normalized across unlike `lfc_kind`s. No prediction
above has been scored; editing the interface before compute is a transparent
pre-run amendment, not a post hoc repair.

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

Unblock: file the 2026-12-15-required amplitude/interface amendment, update the
implementation constants to match, raise the workspace spend limit (or add
credits), and only then run `--stage donor_build` followed by `--stage matrix`.
