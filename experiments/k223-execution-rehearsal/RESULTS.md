# k223 — execution rehearsal ×3 (program: execution dimension)

Date 2026-11-26. No compute, no submission, no scorer. This is the harness half of
"rehearsal ×3, constants gated by count-domain receipts"
(`docs/vcc-2027-program.md`).

## What ran

`tools/rehearse_submission.py` builds a synthetic panel (2 contexts × 3 targets × 400
genes × 64 cells, seed 0), drives the **shipped** generator
(`kytos.models.effect` → `kytos.models.dual_moment`), writes the artifact a
submission would carry, reads it back, and checks the contract. Three consecutive
runs, byte-identical.

```
ok: true · digest 6cc9884b4218c9e9195560af74d3029fea8d900729eab99bbc675c5cf4b26f09
repeats 3 · distinct digests 1 · artifact 448 × 400 int64
```

Checks, all passing (`rehearsal.json`): `integer_counts`, `non_negative`, `no_nan`,
`gene_axis_exact`, `shape_matches_panel`, `control_block_present`,
`every_target_present`, `library_sizes_preserved`, `effect_actually_applied`,
`artifact_round_trip`, `byte_identical_repeats`.

## Why the checks, not just "it ran"

Each one earns its place against a failure we have actually had or nearly had:

- `artifact_round_trip` — k218's jurkat prep wrote a gene axis that overlapped the
  store in **0 of 8,882** genes and every arm aborted silently. Nothing in memory
  saw it; only a re-read of the written file does.
- `effect_actually_applied` — a generator that quietly returned controls passes every
  structural check. This one requires the predicted blocks' column means to differ
  from the control block's.
- `library_sizes_preserved` — the constraint that broke the first version of this
  harness: a template whose rows carried 10× the passed `depths` made the
  moment-matching fight itself (a 290 s timeout at 120 genes; 3 s once the
  multinomial gave rows that sum to the depth).
- `byte_identical_repeats` — the discipline claim we make in docs; now measured.

The gate also **fails closed**, proven by five tests: float counts, a wrong gene
axis, a missing control block, a control-only output, and a dropped index are each
rejected (`tests/test_rehearse_submission.py`).

## What this does not rehearse

Stated in the receipt itself so a passing rehearsal is not over-read:

- `vcc prep` packaging of the `.vcc` container (needs the CLI and its 29 GB peak),
- cell-eval2 scoring (needs the pinned scorer image),
- submission upload (needs credentials and a daily slot),
- the real panel's gene axis and context count (synthetic here).

So execution moves off "ad hoc" but is **not** at the A criterion yet: the parts
above still need a real run on a machine with the CLI, and that is the next step
when compute returns.
