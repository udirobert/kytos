# Store audit — the four `bmb-<ctx>` L1 stores are one pooled donor

Date 2026-11-26. Read this before quoting any "per-context" delta claim from
k207c/e or k218–k221.

## What the stores actually are

| store | n_stores | store list sha256 | masked rows |
|---|---|---|---|
| `bmb-k562-20261123` | 25 | `b9948045870f6207` | 968 (k562, replogle-ess, ess-bulk, gwps-bulk) + 34 (adamson-s10) |
| `bmb-rpe1-20261123` | 25 | `b9948045870f6207` | 1061 (replogle22rpe1-bulk, replogle22rpe1-raw) |
| `bmb-jurkat-20261123` | 25 | `b9948045870f6207` | 1084 (nadig24-jurkat) |
| `bmb-hepg2-20261123` | 25 | `b9948045870f6207` | 945 (nadig24-hepg2) |

All four are built by `tools/modal_k204_meta.py::bmb_meta(ctx)`, whose only
context-dependent input is which rows to **mask** (the context's own held-out
genes, removed from that context's own sources so validation is not leaked). The
**source pool is identical**: the same 25 L0 stores, the same 18,853-target ×
18,533-gene union axis, the same DerSimonian–Laird pooling.

## Consequences

1. **k218–k221 measured one donor on four cell lines, not four contexts' deltas.**
   That is still the right number for a challenge-style panel — you get public
   donors and unfamiliar contexts — but it must not be described as "in-context
   transfer". The differences we measured across k562/rpe1/jurkat/hepg2 are
   properties of the **cells**, not of a per-cell-line delta store.
2. **A transfer matrix cannot use these stores as its source axis.** With
   identical sources, every off-diagonal cell would be measuring the same thing.
3. The per-context masking is **tiny** (1–9 masked targets visible in
   `masked_targets`; the row counts above are the masked cell rows across that
   context's own stores). So the four stores are near-identical, and any
   comparison between them is a comparison of the mask, not of the biology.

## What the real matrix needs

Donors must come from the **L0 evidence layer** (`/kytos-vol/k201-evidence`),
pooling only stores whose manifest `context` matches the donor. Availability on
the volume (audited via `--stage donors`):

| donor context | usable stores | datasets | lfc_kind | covers 150 k562 held-out |
|---|---|---|---|---|
| k562 | 7 | adamson16 (s1/s5/s10), datlinger21, k562, norman19, replogle22-ess | log1p-sc | 150 |
| rpe1 | 1 | replogle22rpe1-raw | norm-mean-diff | 150 |
| jurkat | 2 | datlinger17-jurkat, nadig24-jurkat | log1p-sc, log1p-norm-mean | 142 |
| hepg2 | 1 | nadig24-hepg2 | log1p-norm-mean | 141 |
| hct116 | 1 | hct116 | log1p-sc | 140 |
| hek293t | 1 | hek293t | log1p-sc | ≥140 |

Coverage is therefore not the constraint; **unit heterogeneity is**. k562 and
hct116 donors are `log1p-sc`, rpe1's is `norm-mean-diff`, hepg2's is
`log1p-norm-mean`. The initial `donor_build` implementation did **not** enforce
the one-kind design rule; under Amendment A1 (2026-12-15, before compute) it now
selects exactly one kind per donor by union-target coverage and names the
excluded stores. Comparing *across* donors carries a second units caveat:
`pds` is scale-invariant, `mse`/`nmae`/`fid` are not. A1 therefore rescales
every donor target vector to the target-context pooled-L1 L2 norm over shared
finite genes before applying the fixed dense amplitude. The matrix measures
pattern/sign transfer with pooled-reference magnitude calibration; it must not
be read as a comparison of raw unlike units.

## Cost note (why the first attempt failed)

L0 `stats.npz` members are **full T×G matrices**. The first donor loader read
`z["lfc"][i]`/`z["se"][i]` per target, which decompresses ~1.4 GB for one row; 20
arms × 150 targets made no visible progress in 25 minutes and the run was
stopped. The fix is `--stage donor_build`, which reads each member once and
writes a compact `donors/<ctx>.npz` (~40 MB) that the arms then read.
