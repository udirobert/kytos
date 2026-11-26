# k219 — does the k212 sign gate still pay in jurkat?

Filed **before** compute. Run dir `experiments/k219-jurkat-sign-gate/`.

## Why

k212 (k562) and k215 (rpe1) both found that the cross-source agreement gate plus
a top-K cut (`a90k300`) is an interaction that lifts `de_wilcoxon` direction
fidelity: 0.434 → 0.517 in k562 (+19%), 0.071 → 0.183 in rpe1 (+156%). k218 then
showed jurkat is a very different baseline: at the shipped operating point
(`s=4` weighted) jurkat's un-gated fid already reaches 0.359 raw (0.491 of span),
versus 0.434 raw in k562 and 0.071 in rpe1.

If the gate's gain comes from removing incorrectly-signed genes, a context whose
raw signal is already sign-accurate has little to remove — and the top-K cut could
even cost recall. This run tests that directly, on jurkat, at the k218 amplitude.

## Design

`--stage sign --context jurkat` (DE_AMP jurkat = 4.0, from k218) runs four arms on
the same 150 held-out targets: the base interface (`w`, no gate), unanimity only
(`a90`), top-300 only (`k300`), and both (`a90k300`). Same generator, same seeds,
same scorer as k212.

## Predictions

**P1 (the gate still helps, but by less than +0.15 fid).** `a90k300` beats the base
interface on `de_wilcoxon_direction_fidelity_yield_raw` by between +0.01 and +0.15.
*Falsified* if the gain is ≥ +0.15 (k562-scale, meaning jurkat had the same
incorrectly-signed mass to remove) or if it is ≤ 0 (the gate has no headroom at all
here, which would make it a k562/rpe1-only mechanism).

**P2 (the interaction holds).** Neither `a90` alone nor `k300` alone reaches half of
whatever `a90k300` achieves on fid, i.e. the components are only useful together,
as in k212. *Falsified* if either single component recovers ≥ 50% of the combined
gain, which would mean a simpler mechanism suffices in this context.

**P3 (pds does not fall by more than 0.02).** The gate removes low-agreement genes,
and k212's k562 read showed pds roughly flat. *Falsified* if `a90k300`'s pds is
more than 0.02 below the base arm's, which would say jurkat's direction channel
depends on the genes the gate removes.

## Read rules

- Rank on span against `experiments/anchors/jurkat-cell-vcc2026.json`, never raw.
- A gain that appears in fid but not in reach is a yield shift, not a deeper
  signal — report both.
