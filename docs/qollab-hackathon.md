# Qollab 2026 — quantum-allostery follow-on

**Status (2026-11-25):** The [`papa/kytos` Qollab project](https://qollab.xyz/u/papa/kytos) is published as public **v1.0**. The hackathon submission window closed on October 11 and global winners were announced in late October, so the submitted project is now historical rather than frozen for judging. The current self-contained Python/Qiskit code is [`qollab/main.py`](../qollab/main.py). The active workstream is the post-submission hardware-measurement plan below; final public Run-button/MIT/team-submission verification is still not recorded here. This is separate from the VCC `kNNN-*` runs, the Cleveland `cNNN-*` runs, and the Google quantum-compilation `qNNN` analyses.

## Provenance and what ran

The pre-hackathon Cleveland work constructed protein contact graphs, computed active-site-conditioned CTQW and classical random-walk comparisons, packaged ideal Qiskit evolutions, and later ran Moth `graph-v1` coupling-map tomography on IBM `ibm_fez`. The Moth protocol is **not** the Qollab walk circuit; its hardware results do not validate this new circuit's biological predictions. See [`docs/cleveland/method-report.md`](cleveland/method-report.md), [`c008` report](../experiments/cleveland/c008-moth-qpu-tomography/narrative/report.md), and the [quantum exhibit](https://kytosapp.netlify.app/quantum/).

The Qollab addition embeds a disclosed, induced four-supernode slice of the **previously recorded** 20-node KRAS core ([source graph](../experiments/cleveland/c008-moth-qpu-tomography/metrics/graphs/kras_core.json)): original nodes `[0, 3, 11, 8]`, source node 0, known-pocket readout node 8, edges `[(0,1),(0,2),(1,2),(2,3)]` in local indices. The control deletes local edge `(0,2)`. This slice and readout were selected with knowledge of the graph and pocket; the highlighted time `t=2.0` is **illustrative, not pre-registered or blind**. It is not a full-protein site-ranking result.

Current code sends **one four-qubit circuit** containing two independent two-qubit Laplacian walks at `t=2.0` in one job, avoiding the multi-circuit job format rejected by Qollab's IonQ endpoint. A five-time table is computed exactly/classically and labeled a **reference sweep, not measurements**. The reference classical walker is `Q = D^-1 A - I` and the quantum walk uses `L = D - A`. Six local targeted tests and Ruff passed. An earlier 10-circuit variant succeeded on Qollab's free built-in simulator; the current single-circuit version passed locally on Qiskit's BasicSimulator and in a user-observed Qollab run on the **free IonQ Forte 1 remote noise-model simulator** (not physical IonQ hardware). On the IonQ run at 2,048 shots, recorded/altered readout probabilities at `t=2.0` were **0.19141 / 0.39551** versus exact ideal references **0.19051 / 0.40502**; corresponding classical references were **0.07991 / 0.05758**. Those numbers are a *single illustrative run*, not an estimate of predictive accuracy, noise advantage, or statistical significance. The initial one-qubit VQE toy was retired; it was not molecular chemistry.

**Licensing boundary:** The Kytos repository currently has no root `LICENSE`; being public is not MIT licensing. The Qollab project must be published under MIT to qualify. Link this repository as attributed **prior-work context**, not a runtime dependency or an asserted MIT-licensed submission repository. Do not relicense the whole Kytos repo as a hackathon shortcut. The Observatory exhibit is context, not a computational dependency.

## Landscape and research gap

- [Mohtashim et al. (2026)](https://arxiv.org/html/2604.17486v1) already studied CTQW centrality across about 150 protein residue networks and executed a proof-of-principle IBM hardware example. Its global centrality walk starts uniformly; it is not evidence that our localized-source method predicts a distal pocket. Do **not** claim first CTQW on proteins or first quantum hardware protein graph.
- [Amor et al. (2016)](https://www.nature.com/articles/ncomms12477) previously used *classical*, active-site-conditioned bond-to-bond graph propagation for allostery. Do **not** claim first source-conditioned allostery graph method.
- [AlloBench (2025)](https://par.nsf.gov/biblio/10594075-allobench-data-set-pipeline-development-benchmarking-allosteric-site-prediction-tools) offers active/allosteric-site annotations for a future broader benchmark. [AlloDyn (2026)](https://www.biorxiv.org/content/10.64898/2026.05.22.727284v1) warns that certain holo-structure evaluations with bound modulators leak labels. Use apo inputs and hold pocket labels out of selection when claiming prediction.
- Our existing [`c004`](../experiments/cleveland/c004-randomization/narrative/report.md) and [`c007`](../experiments/cleveland/c007-topology-levers/narrative/report.md) site-ranking variants did **not** clear their edge-rewire significance checks. `c008` did not establish site recovery; its role-level hardware correlations were inconsistent across targets. The current Qollab four-node contrast does not overturn these limitations.

**Proposed contribution, not yet an outcome:** Test whether *localized active-site CTQW* adds information about held-out distal pockets beyond classical diffusion, graph distance/degree, and matched rewired or decoy-pocket controls. Freeze graph construction, source definitions, time aggregation, and readouts **before** examining held-out labels. Evaluate all eligible apo proteins in a declared panel, report uncertainty and failures, and do not label a visually pleasing edge-deletion response 'biological causality'. A negative result with a reusable falsification harness is still a contribution; it is not quantum advantage. The present Qollab code is a runnable explanatory slice, **not** that benchmark. A larger AlloBench evaluation is future work, not a completed submission result.

## Product surface (deployed 2026-10-11)

The [`/quantum/` exhibit](https://kytosapp.netlify.app/quantum/) keeps the c008 Moth hardware story intact as **Chapter 1** and adds a separate, dated **Chapter 2** (`#qollab`). The hero has a two-card chapter strip linking to each. Chapter 2 is rendered by `render_quantum()` from `qollab/observed-run.json`. It contains a source→pocket diagram and a recorded / edge-(0,2)-deleted toggle. Next to them are measured, exact-quantum and classical readouts, plus a frozen five-point reference-sweep chart (t = 0.5, 1.0, 1.5, 2.0, 3.0 from `reference_sweep` in `observed-run.json`; connecting lines are reading aids, not additional measurements) with the single measured point marked. Badges distinguish **measured simulator**, **exact reference**, **earlier hardware (different protocol)** and **planned blind test**, and the caveats and the blind-panel next step are shown inline. The Qollab project link appears automatically once `project_url` is set in `observed-run.json`. The VCC home/runs surfaces are unchanged.

## Demo video

`chronicle/specimen-006-source-to-pocket-long/` is the 123-second 16:9 HyperFrames judge cut. It uses the established specimen format (Dr. Kytos anchor, mini intro, kinetic scenes, evidence cards, closing mission line) and includes screen captures of the Chapter 2 widget and a local `main.py` run, labelled as an ideal simulator. `chronicle/specimen-006-source-to-pocket/` is the ~65 s 9:16 derivative, which drops the circuit and terminal scenes. Both use the established `tts-1` / `shimmer` narration, not the earlier superseded voice. Per §8 of `docs/chronicle/context-layer.md`, renders are hosted on Grove, not in git.

Public replacements (2026-10-11): [judge demo, 123 seconds](https://api.grove.storage/55f966f13fe2776520a6725add61c69e7aea855ca562c0565c14df5058934140) · [vertical cut, 65 seconds](https://api.grove.storage/14c32a7a061e7f0b16a1c42c174ab348e71cb002c2cba7ad8f6f509252340737). The submitted project card links the same judge cut on YouTube: <https://youtu.be/hjB0799z8yc>. The former public 116-second cut did **not** satisfy Qollab's 2–3 minute requirement and is superseded; its immutable Grove URL remains accessible but should not be submitted.

## Post-submission experiment queue (prepared, not run on Qollab)

**Boundary:** submitted [`papa/kytos` v1.0](https://qollab.xyz/u/papa/kytos) remains the historical hackathon artifact. The variants below are exploratory, were not submitted, and should not be pasted into the existing public project or published as a replacement version. Run or publish them only as a separate fork/project with a separate card that labels them post-submission work.

- [`qollab/time_sweep.py`](../qollab/time_sweep.py) is prepared as a **20-qubit, one-job measured sweep**: ten disjoint two-qubit Laplacian evolutions measure the recorded and edge-removed graphs at `t = 0.5, 1.0, 1.5, 2.0, 3.0`. It is parallel experimental capacity, not a 20-node graph. Local checks at preparation time: `tests/test_qollab_time_sweep.py` reported 3 passed / 1 skipped because Qiskit is absent locally; Ruff passed. It still needs an actual Qollab built-in-simulator run before any hardware spend.
- Exact values predict a useful narrative if the sweep runs cleanly: the recorded graph has the higher quantum pocket readout at `t = 0.5, 1.0, 1.5`, while the edge-removed graph is higher at `t = 2.0, 3.0`. The classical reference remains higher for the recorded graph at every listed time. This is a transient quantum/classical divergence, not a predictor result.
- Local selection audit (classical `expm`, no quantum jobs), reproducible with [`tools/qollab_selection_audit.py`](../tools/qollab_selection_audit.py) and frozen at [`qollab/selection-audit.json`](../qollab/selection-audit.json): the recorded 20-node KRAS core contains **17 connected four-node induced slices** containing source node 0 and pocket node 8. Only **3** have a single-edge deletion that leaves the slice connected, yielding **9 edge-deletion controls per fixed time**. At `t=2`, 6/9 increased the exact quantum readout beyond a `1e-12` sign threshold and 3/9 produced the showcased pattern `quantum ↑ / classical ↓`. The selected slice/edge is tied with equivalent slices for the largest divergence, so the effect looks motif-like and time-dependent, but it remains selected and non-blind.
- [`qollab/edge_panel.py`](../qollab/edge_panel.py) is prepared as a **10-qubit, one-job all-edge-deletion panel** at `t=2`: the recorded graph plus every single-edge deletion. It includes an explicit zero-degree classical convention so the `(2,3)` deletion returns a zero source→pocket reference rather than producing `nan`.
- Exact `t=2` edge-deletion panel for the showcased slice:
  | control | exact quantum | exact classical | note |
  |---|---:|---:|---|
  | none | 0.19051 | 0.07991 | submitted case |
  | delete `(0,1)` | 0.19051 | 0.12461 | quantum unchanged; classical rises |
  | delete `(0,2)` | 0.40502 | 0.05758 | submitted divergence case |
  | delete `(1,2)` | 0.25978 | 0.10011 | both rise |
  | delete `(2,3)` | 0.00000 | 0.00000 | readout disconnected |
- [`qollab/source_panel.py`](../qollab/source_panel.py) is prepared as a **16-qubit, one-job source-conditioning panel** at `t=2`: recorded and altered graphs are each initialized from all four basis states with X gates before evolution. Exact references show why this is the most useful follow-up scientifically: the altered graph exceeds its classical reference only for localized sources 0 and 1, then reverses for sources 2 and 3.
- Exact `t=2` source-conditioning references:
  | graph | source | exact quantum | exact classical |
  |---|---:|---:|---:|
  | recorded | 0 | 0.19051 | 0.07991 |
  | recorded | 1 | 0.19051 | 0.07991 |
  | recorded | 2 | 0.14319 | 0.14339 |
  | recorded | 3 | 0.47580 | 0.25019 |
  | altered | 0 | 0.40502 | 0.05758 |
  | altered | 1 | 0.25978 | 0.10011 |
  | altered | 2 | 0.17735 | 0.21663 |
  | altered | 3 | 0.15784 | 0.30894 |
- Remaining post-judging candidates: a repeated-backend/noise-model comparison and, only if the prepared panels work, a Trotterized or 8-node scaling probe. Keep each result labelled as exploratory and preserve the same caveat stack.

## Hardware-credit allocation plan (2026-11-25)

**Decision:** Kytos is the primary use for Qollab/IonQ hardware credits because the prepared panels convert hardware spend into measurements rather than another simulator demo. The research value is not a claim of biological prediction or quantum advantage; it is a controlled comparison of physical noisy hardware, exact ideal evolution, classical diffusion, and the free IonQ noise-model simulator on the same predeclared panels.

**Run ladder:**

1. **Free validation, no credits:** run `source_panel.py`, `edge_panel.py`, and `time_sweep.py` on the Qollab built-in simulator and the IonQ Forte noise-model simulator. Do not spend credits until the output parses cleanly and approximates the exact references within the expected noise-model/shot-noise envelope.
2. **Low-cost hardware smoke test:** run the existing four-qubit `main.py` once on real hardware at roughly 100–256 shots. This validates compilation, output parsing, and the runner path. Below 500 shots IonQ debiasing is unavailable/off automatically.
3. **First meaningful hardware experiment:** run `source_panel.py` at 1,024 shots with debiasing enabled. It is the scientifically richest panel because it tests whether the quantum/classical contrast survives changes in source initialization rather than reproducing one selected contrast.
4. **Second meaningful hardware experiment:** run `edge_panel.py` at 1,024 shots with debiasing enabled. It tests whether the showcased `(0,2)` deletion is specific relative to the other single-edge controls.
5. **Narrative experiment:** run `time_sweep.py` at 1,024 shots with debiasing enabled if the first two panels produce usable measurements. This is the best visual/dynamic artifact, but scientifically it comes after source- and edge-conditioning.
6. **Replicate before expanding:** if credits remain, repeat the best panel on a different day or a different available Forte backend. Replication across time/backend is more valuable than simply doubling shots in one run.
7. **Do not use sharpening** for these panels. These experiments estimate relative probability distributions; plurality-vote aggregation would discard information the panels are meant to measure. See Qollab's [error-mitigation and debiasing notes](https://qollab.xyz/learn/docs/error-mitigation).
8. **Keep the runner allowance low** and inspect the quoted cost before approval. Hardware charges depend on the compiled gate count and shots, not just the source circuit width, and the final withdrawal can differ from the estimate. See Qollab's [credit-cost notes](https://qollab.xyz/learn/docs/how-credits-work).

**Allocation guide:** within a cross-project credit budget, target roughly **70% Kytos measurement panels**, **10% reserve** for failed/suspicious runs, and at most **15% Tieout** for one 28-qubit finance validation plus **5% GlyphGenesis** for hardware-provenance art runs. If the goal is maximum research value rather than portfolio spread, use **90% Kytos / 10% reserve**. Pinball-style gameplay and simulator-first QSVC/QML demos are poor uses of scarce hardware credits; the Google verifiable-compilation competition is classical resource optimization and does not need quantum hardware.

**Reporting contract for each hardware run:** record backend, date/time, shots, debiasing setting, quoted and actual credit cost, raw counts, parsed site marginals, exact quantum references, classical references, and free noise-model comparisons. Publish results as exploratory hardware measurements only; they do not validate the full-protein biological hypothesis, establish quantum advantage, or overturn the negative controls documented above.

## Submission status (historical checklist)

1. **Done:** The Qollab Project Card uses the source→pocket write-up, disclosing prior work, the selected slice/readout/time, simulator provenance, and the absence of a biological-validation or quantum-advantage claim.
2. **Done:** [`papa/kytos`](https://qollab.xyz/u/papa/kytos) is public as v1.0. Confirm in a signed-out session that the visible project is the default public version and that its MIT marker is present.
3. **Done:** The code ran on Qollab's free built-in simulator in the final pre-publication check (2,048 shots): recorded **0.18945**, altered **0.39746**, versus exact references **0.19051 / 0.40502**.
4. **Done:** A public 123-second demo video is linked on the card without sign-in.
5. **Not recorded here:** final public **Run on Qollab** button verification and the team-captain submission state. Publishing alone was not submission; do not infer either fact from this document.
6. Treat any next scientific comparison as a new, predeclared evaluation with classical and null controls, not as an after-the-fact interpretation of this slice.
