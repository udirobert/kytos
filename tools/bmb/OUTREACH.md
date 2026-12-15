# Outreach: token request for the BMB perturbation suite

Status: **BLOCKED — no operator reply, token, or task package recorded as of
2026-12-15.** Initial email was sent to `melissa@altera.al` on 2026-11-24, and
the public GitHub fallback was opened the same day as
[dryingpaint/biomodelbench-private-eval#72](https://github.com/dryingpaint/biomodelbench-private-eval/issues/72).
`AGENTS.md` records one Gmail follow-up on 2026-12-01. The issue remained open
with zero comments when checked on 2026-12-15. Nothing here blocks further
non-operator work.

## Who / where (verified 2026-11-24)

GitHub `dryingpaint` → profile name **melissa du**, 24 public repos, account
since 2024-07. Commit authors on `dryingpaint/biomodelbench-private-eval`
(public) today carry two live addresses:

| address | used | note |
|---|---|---|
| `melissa@altera.al` | 2026-11-24 05:15Z, 2026-11-20, 2026-11-19 | work; **primary** |
| `melissa.duyuan@gmail.com` | 2026-11-24 03:05Z, 2026-11-20 | personal; **fallback** if silent 7 days |

No contact form, mailto or intake page exists on biomodelbench.org or in the
repo docs. Fallback channel: a GitHub issue on
`dryingpaint/biomodelbench-private-eval` (public, so keep it factual and short
— repo link + one-line ask, no numbers).

---

## The letter

To: `melissa@altera.al`
Subject: Token request — perturbation-suite submission from an external
reference model (kytos engine-v2)

Hi Melissa,

I'm Udi — I competed in the Virtual Cell Challenge (2025 and 2026, final entry
rank 312 of 805) and have since been building an open perturbation-response
engine on public data: github.com/udingethe/kytos. I'd like to run it against
the perturbation_suite, and I'm asking for a token — a `bmba_…` agent token,
or a `baseline`-kind token if that's the lane you'd rather run external
reference models in. Either works for me.

**The bundle is already built** against your published IO spec:

- `predict.py` + `method.md` + `training_manifest.json` + ~1.07 GB of
  precomputed evidence tables. CPU-only, no network, numpy/pandas/anndata —
  nothing beyond your sandbox lock. It will fit whatever `limits` your
  contract declares; I'd rather read them from `hub.contract()` than guess
  from the task page.
- Covers all six headline contexts: `replogle22_k562`, `replogle22_rpe1`,
  `nadig25_jurkat`, `nadig25_hepg2`, `vcc2025_h1`, `norman19_combo`
  (that one via a combo-aware additive + interaction model rather than the
  knockdown consensus, since it's an overexpression screen).
- `expr` is emitted in the scorer's `normalize_total` + `log1p` space on the
  `gene_names.csv` panel, clipped to the declared bounds; `de_genes` as
  `{"gene": [...]}`, ranked by predicted |log2FC|.

**Mechanics are rehearsed, not assumed.** I self-hosted `bmb-hub` + the real
sandbox entries against a fabricated contract and ran the full
submit → claim → predict → validate → score → result loop end to end. That
caught a `de_genes` list-shape bug and an `expr` sign bug, both fixed.

**Compliance posture.** Everything is built from public corpora; no
perturbation-trained checkpoints and none of the forbidden families
(STATE, GEARS, PIE, scGPT-perturbation). Every publicly enumerable held-out
target is masked *before* evidence construction — the STATE test splits per
cell line and the VCC2025 validation genes — and the model's amplitude fit is
done on training-side targets only, never on a scored one. What I can't do is
guess your seeded splits, so before any scored run I'd like your exclusion
lists (val-half picks, the Norman combos, provider_c_brain genes, LINCS
compounds) plus `integrity/check_overlap.py`. The legality check should be
yours, not mine.

**Where it stands, honestly.** My diagnostics are held-out *delta-space*, not
your `vcc_score`: median per-target Pearson 0.212 / 0.118 / 0.240 / 0.215 over
k562 / rpe1 / jurkat / hepg2 on held-out STATE targets, ~0.93 on held-out
Norman combos — reproducible from the method note and the training manifest.
I have no read on DES/PDS yet because those need your held-out cells. That gap
is exactly what I'm asking you to score.

**What I need:** a token, and the task package (`datasets/<id>/` inputs,
`exclusions/`, `IO_SPEC.md`, `check_overlap.py`). If you'd rather review first,
I'm happy to send the bundle, `method.md` and the diagnostic numbers before
you issue anything — or just `contract.json` for one task so I can run
`bmb-eval dryrun` and show you a clean validation pass before spending
evaluation budget.

Happy to be a `baseline` row rather than a leaderboard entry; I'm after an
audited number on a split I can't self-game, not a position.

Thanks — the provider-side design (model travels to the data, no network
sandbox, seeded splits) is the right threat model for this, and the eval
package being public made the rehearsal possible in an afternoon.

— Udi Ngethe
github.com/udingethe

---

## Send checklist

1. Send from an address that matches the GitHub identity (`udirobert`), so the
   `check_overlap.py` / manifest audit can tie the claim to a person.
2. Attach nothing large. Offer the bundle; do not dump 1 GB.
3. Log the send date + subject here (below) so the follow-up timer is real.

## Follow-up plan (historical)

- **+7 days** with no reply → resend the same body to
  `melissa.duyuan@gmail.com`, one line at the top: "resending in case the
  work address filters this". `AGENTS.md` records this follow-up as sent on
  2026-12-01.
- **+14 days** → open one GitHub issue (repo link + one-line ask), no numbers.
  In practice the public fallback was opened earlier, on 2026-11-24, as issue
  #72; no second issue should be opened.
- Meanwhile the work continues unblocked: public exclusions are already
  applied, and a real `vcc_score` needs their cells either way.

## Notes (not part of the letter)

- Bundle-size correction recorded 2026-12-15: the letter's `~1.07 GB` figure
  reflects an earlier packaging state/estimate. The current committed manifest
  totals 1,556,177,882 bytes (**1.449 GiB**) across 11 files; the evidence
  cache is remote-first on Modal and is not kept locally by default.
- Repository-link correction recorded 2026-12-15: the public repo is
  `github.com/udirobert/kytos`. The letter text's `github.com/udingethe/kytos`
  link is preserved as the historical sent/drafted text but is not a valid
  current repo link; use the `udirobert` URL in any future follow-up.
- Operator-run model: leaderboard "agent runs" are their harness handing an
  agent a token + a time budget. Reference models (GEARS, PIE, STATE, Norman
  additive) are `Ref` rows run under `baseline` tokens
  (`baseline_final_evaluations`, default 0). Ask for `agent`, accept
  `baseline` — the number is the point.
- Published spec (fetched 2026-11-24): inputs = row_id/dataset/context/
  perturbation (A+B for combos)/modality/n_cells; outputs = `expr` [0,20]
  scorer-space on the `gene_names.csv` panel + `de_genes` `{"gene": [...]}`;
  family `perturbation_suite_v1`, contract ids `pert_<dataset>`, ~40-eval
  budget, `method.md` + `training_manifest.json` required. `bmb-eval dryrun
  contract.json final_model/` is the free local check — it needs their
  contract.
- `provider_c_brain` and `lincs_l1000_cp` report beside the headline; the
  adapter returns control-mean + empty `de_genes` for contexts it has no
  evidence for rather than crashing. `check_overlap.py` only needs
  InChIKey/SMILES for LINCS; a knockdown corpus doesn't touch it.
- Do not quote our internal dev numbers beyond what the letter already says
  (they are delta-space diagnostics on public splits; they are not the
  benchmark's score and must never be presented as such).

## Sent log

| date | to | subject | reply |
|---|---|---|---|
| 2026-11-24 | `melissa@altera.al` | Token request — perturbation-suite submission from an external reference model (kytos engine-v2) | no reply recorded |
| 2026-11-24 | GitHub issue [#72](https://github.com/dryingpaint/biomodelbench-private-eval/issues/72) | Token request — external reference-model submission for perturbation_suite | open, zero comments as checked 2026-12-15 |
| 2026-12-01 | `melissa.duyuan@gmail.com` | Follow-up recorded in `AGENTS.md` | no reply recorded |
