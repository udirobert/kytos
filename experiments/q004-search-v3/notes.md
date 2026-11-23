# q004-search-v3 — correction note (2026-11-23, supersedes the reading in `summary.json`)

`summary.json` records eight `MODEL_FAIL` rows with no scores and no circuit
paths. This should **not** be read as a broken harness or as a lost run.

`q007-invsqrt-frontier` re-adjudicated the same eight candidates over the full
verifier domain (3,133,452 values of x, no sampling). Every one exceeds the
`2**-24` relative tolerance, with `err_ratio` between 1.057 and 2.374 — so
`MODEL_FAIL` was a correct rejection of candidates that could not have passed,
not a failure to build them.

Two further corrections to the round-1/round-2 interpretation:

- The pre-filter was never "too optimistic". It was **sampled** in round 1
  (5,500 points) and **full-domain** in round 3 (`q004` used the full domain
  too). The champion's model ratio (0.9251) matches the official verifier's
  measured `worst_error_over_tolerance` (0.9251) exactly; the reference circuit
  models 0.4769 against the paper's 0.4765. Round 1's "model says 0.826 but full
  verification failed" was the *sample* missing the worst x, not the model
  lying.
- The champion is at 92.5% of its error budget. Every one-bit reduction of
  sb/pb/rb at `delta_bits=12` is out of tolerance, which is why the axis
  produced no yield — the precision space is genuinely exhausted, not
  under-explored.

The one unexamined knob is `delta_bits`: `db=13` with `sb=27` is feasible
(err_ratio 0.7888) and was never in either round's lattice. `q008-search-v4`
builds and verifies it. Nothing here changes `summary.json`; this note is the
dated interpretation.
