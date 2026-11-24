"""k207 — real cell-level score on the pinned cell-eval2 vcc2026 preset.

Every number engine v2 has produced so far is delta-space: per-target mean
effects compared to per-target measured means. That is a proxy. This runner
closes the gap — it generates predicted cells with the shipped generator and
scores them against **real held-out cells** with the same scorer family the
challenge and BioModelBench use.

Stages (each idempotent, volume-backed under /kytos-vol/k207-cell-score/):

    prep   download the K562 GWPS raw h5ad, subset to control cells + the
           held-out STATE targets that exist in it, write a compact h5ad
           (counts, gene axis, per-cell target label)
    score  generate 400 predicted cells per held-out target from the shipped
           effect (alpha * lfc_hat * de_prob) via src/kytos/models/dual_moment,
           write pred/real count h5ads, run `cell-eval2 run --preset vcc2026`,
           parse the aggregate metrics; repeat for a dense (unweighted) arm

Run:
    modal run tools/modal_k207_cell_score.py --stage prep
    modal run tools/modal_k207_cell_score.py --stage score --n-targets 40

Design notes:
- The generator is deliberately NOT the variable under test — it ships as is.
- Controls come from the same file, so real and predicted share a gene axis
  and a control distribution.
- The dense arm is the pre-k206 interface (effect = lfc_hat, no weight, no
  alpha), scored by the same code path, so the interface comparison is on the
  real scorer rather than the proxy.
"""

from __future__ import annotations

import json
from pathlib import Path

import modal

APP_NAME = "kytos-k207-cell-score"
OUT_ROOT = Path("/kytos-vol/k207-cell-score")
L1_ROOT = Path("/kytos-vol/k204-meta")
L2_ROOT = Path("/kytos-vol/k205-deset")
STORE_DATE = "20261124"
K562_URL = "https://ndownloader.figshare.com/files/35775507"
EXCL_LOCAL = Path(__file__).resolve().parent.parent / "data" / "exclusions" / "bmb"
EXCL_REMOTE = Path("/root/excl")
REPO = Path(__file__).resolve().parent.parent

N_TARGETS = 40
N_CELLS_PRED = 400
N_CONTROL = 500
N_CELLS_REAL_CAP = 400
SEED = 0
CELL_EVAL2_PIN = "5e64833518a6603a0301cbe28185d49c30f4a986"
PRESET = "vcc2026"
MAX_DOWNLOAD_GB = 12.0


def _excl_dir() -> Path:
    return EXCL_REMOTE if EXCL_REMOTE.exists() else EXCL_LOCAL


image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("git")
    # let the pinned scorer resolve its own stack: pdex 0.3.0 needs
    # anndata>=0.12.10, which conflicts with any hand-pinned anndata
    .pip_install(
        f"cell-eval2 @ git+https://github.com/ArcInstitute/cell-eval2@{CELL_EVAL2_PIN}",
        "pdex==0.3.0",
    )
    .add_local_dir(str(EXCL_LOCAL), "/root/excl")
    .add_local_file(
        str(REPO / "src" / "kytos" / "models" / "dual_moment.py"), "/root/dual_moment.py"
    )
)

app = modal.App(APP_NAME, image=image)
vol = modal.Volume.from_name("kytos-vcc", create_if_missing=True)


@app.function(volumes={"/kytos-vol": vol}, timeout=7200, cpu=(8.0, 8.0), memory=(49152, 49152))
def prep(n_targets: int = N_TARGETS, n_control: int = N_CONTROL, url: str = K562_URL) -> dict:
    """Pull the raw K562 GWPS file and cut it down to what scoring needs."""
    import anndata as ad
    import numpy as np
    import pandas as pd
    import urllib.request

    rng = np.random.default_rng(SEED)
    out = OUT_ROOT / "data"
    out.mkdir(parents=True, exist_ok=True)
    raw = out / "k562_gwps_raw.h5ad"

    if not raw.exists():
        print(f"downloading {url} ...", flush=True)
        with urllib.request.urlopen(url, timeout=600) as r, open(raw, "wb") as f:
            total = 0
            next_mark = 5e8
            while True:
                chunk = r.read(1 << 24)
                if not chunk:
                    break
                f.write(chunk)
                total += len(chunk)
                if total >= next_mark:  # progress: 0.5 GB cadence
                    print(f"  ... {total / 1e9:.2f} GB", flush=True)
                    next_mark += 5e8
        print(f"downloaded {total / 1e9:.2f} GB", flush=True)
    else:
        print("raw file cached", flush=True)
    size_gb = raw.stat().st_size / 1e9
    if size_gb > MAX_DOWNLOAD_GB:
        return {"status": "abort", "reason": "raw file larger than budget", "size_gb": size_gb}

    a = ad.read_h5ad(raw)
    print(f"raw shape {a.shape}", flush=True)
    obs = a.obs
    # find the perturbation column and the control label
    tcol = None
    for c in ("gene", "target", "perturbation", "perturbation_name", "gene_id"):
        if c in obs.columns:
            tcol = c
            break
    if tcol is None:
        return {
            "status": "abort",
            "reason": "no perturbation column",
            "obs_cols": list(obs.columns),
        }
    labels = obs[tcol].astype(str).values
    uniq = pd.Series(labels).value_counts()
    ctrl_candidates = [
        c for c in uniq.index if str(c).upper() in {"NTC", "CONTROL", "CTRL", "NT", "NON-TARGETING"}
    ]
    ctrl_label = ctrl_candidates[0] if ctrl_candidates else str(uniq.index[0])
    print(f"pert col={tcol} control={ctrl_label} n_labels={len(uniq)}", flush=True)

    held = [ln.strip() for ln in (_excl_dir() / "state_test_k562.txt").read_text().splitlines()]
    held_present = [g for g in held if g in uniq.index]
    chosen = held_present[:n_targets]

    ctrl_idx = np.flatnonzero(labels == ctrl_label)
    if ctrl_idx.size > n_control:
        ctrl_idx = rng.choice(ctrl_idx, n_control, replace=False)
    keep_idx = list(ctrl_idx)
    for g in chosen:
        idx = np.flatnonzero(labels == g)
        if idx.size > N_CELLS_REAL_CAP:
            idx = rng.choice(idx, N_CELLS_REAL_CAP, replace=False)
        keep_idx.extend(idx.tolist())
    keep_idx = np.array(sorted(set(keep_idx)))
    sub = a[keep_idx].copy()
    sub.obs["is_control"] = (sub.obs[tcol].astype(str) == ctrl_label).values
    sub.obs["pert"] = sub.obs[tcol].astype(str).values

    ev = out / "k562_heldout_cells.h5ad"
    sub.write_h5ad(ev)
    vol.commit()
    rep = {
        "status": "ok",
        "raw_shape": list(a.shape),
        "subset_shape": list(sub.shape),
        "pert_col": tcol,
        "control_label": ctrl_label,
        "n_control_cells": int((sub.obs["is_control"]).sum()),
        "held_out_in_file": len(held_present),
        "targets_kept": len(chosen),
        "targets": chosen,
        "path": str(ev),
        "raw_gb": round(size_gb, 3),
    }
    (OUT_ROOT / "prep.json").write_text(json.dumps(rep, indent=2))
    print(json.dumps({k: v for k, v in rep.items() if k != "targets"}, indent=2), flush=True)
    return rep


def _shipped_effect(target: str, arm: str):
    """Per-gene effect for one target, on the union axis, from the shipped store."""
    import numpy as np

    l1 = np.load(L1_ROOT / "bmb-k562-20261123" / "stats.npz")
    l2 = np.load(L2_ROOT / f"bmb-k562-{STORE_DATE}" / "stats.npz")
    t_idx = {t: i for i, t in enumerate(l2["targets"].astype(str))}
    j = t_idx.get(target)
    if j is None:
        return None
    genes = l2["genes"].astype(str)
    if arm == "shipped":
        v = np.asarray(l2["lfc_cal"][j], dtype=np.float64)
    else:  # dense = pre-k206 interface
        l1_idx = {t: i for i, t in enumerate(l1["targets"].astype(str))}
        k = l1_idx.get(target)
        if k is None:
            return None
        v = np.asarray(l1["lfc_hat"][k], dtype=np.float64)
    return genes, v


@app.function(volumes={"/kytos-vol": vol}, timeout=10800, cpu=(8.0, 8.0), memory=(32768, 32768))
def score(n_targets: int = N_TARGETS, arm: str = "shipped") -> dict:
    """Generate predicted cells for the held-out targets and score them."""
    import subprocess

    import anndata as ad
    import numpy as np

    import dual_moment as dm

    ev = OUT_ROOT / "data" / "k562_heldout_cells.h5ad"
    a = ad.read_h5ad(ev)
    obs = a.obs
    targets = [
        t for t in obs["pert"].unique() if not bool(obs.loc[obs["pert"] == t, "is_control"].iloc[0])
    ]
    targets = sorted(targets)[:n_targets]
    genes = np.asarray(a.var_names.astype(str))
    ctrl_mask = obs["is_control"].values.astype(bool)
    X = a.X
    X = X.toarray() if hasattr(X, "toarray") else np.asarray(X)
    X = np.asarray(X, dtype=np.float64)
    ctrl = X[ctrl_mask]
    ctrl_depths = ctrl.sum(axis=1)
    ctrl_prob = ctrl.sum(axis=0) + 1e-9
    ctrl_prob = ctrl_prob / ctrl_prob.sum()

    rng = np.random.default_rng(SEED)
    pred_blocks, real_blocks, pred_labels, real_labels = [], [], [], []
    used = []
    for t in targets:
        eff = _shipped_effect(t, arm)
        if eff is None:
            continue
        e_genes, vec = eff
        # map the store's union axis onto the raw file's gene axis
        idx = {g: i for i, g in enumerate(e_genes)}
        e = np.zeros(len(genes), dtype=np.float64)
        hit = 0
        for i, g in enumerate(genes):
            k = idx.get(g)
            if k is not None and np.isfinite(vec[k]):
                e[i] = vec[k]
                hit += 1
        if hit < 1000:
            continue
        prob = dm.desired_mean_from_effects(ctrl_prob, e, space="bulk_delta", amplitude=1.0)
        tmpl_idx = rng.choice(ctrl.shape[0], N_CELLS_PRED, replace=True)
        template = ctrl[tmpl_idx]
        depths = rng.choice(ctrl_depths, N_CELLS_PRED, replace=True).astype(int)
        counts = dm.dual_moment_counts(
            template, prob, prob, depths=depths, seed=SEED, iterations=60, tolerance=5e-4
        )
        pred_blocks.append(np.asarray(counts, dtype=np.float32))
        pred_labels.append(np.full(N_CELLS_PRED, t))

        real = X[obs["pert"].values == t]
        if real.shape[0] > N_CELLS_REAL_CAP:
            real = real[rng.choice(real.shape[0], N_CELLS_REAL_CAP, replace=False)]
        real_blocks.append(real.astype(np.float32))
        real_labels.append(np.full(real.shape[0], t))
        used.append(t)
        print(f"  {t}: genes_hit={hit} pred={N_CELLS_PRED} real={real.shape[0]}", flush=True)
    if not used:
        return {"status": "abort", "reason": "no target produced a usable effect"}

    def mk(blocks, labels, ctrl_block):
        X_ = np.vstack([ctrl_block.astype(np.float32)] + blocks)
        obs_ = {
            "target": np.concatenate([np.full(ctrl_block.shape[0], "NTC"), np.concatenate(labels)])
        }
        b = ad.AnnData(X=X_, obs=obs_, var={"gene": genes})
        b.obs.index = [f"c{i}" for i in range(b.n_obs)]
        b.var.index = genes
        return b

    workdir = OUT_ROOT / f"score-{arm}"
    workdir.mkdir(parents=True, exist_ok=True)
    pred_path = workdir / "pred.h5ad"
    real_path = workdir / "real.h5ad"
    mk(pred_blocks, pred_labels, ctrl).write_h5ad(pred_path)
    mk(real_blocks, real_labels, ctrl).write_h5ad(real_path)

    run_dir = workdir / "run"
    argv = [
        "cell-eval2",
        "run",
        "-ap",
        str(pred_path),
        "-ar",
        str(real_path),
        "--preset",
        PRESET,
        "-o",
        str(run_dir),
    ]
    print(" ".join(argv), flush=True)
    proc = subprocess.run(argv, capture_output=True, text=True, timeout=7200)
    (workdir / "cell_eval2.log").write_text(proc.stdout + "\n--- stderr ---\n" + proc.stderr)
    rep = {
        "status": "ok" if proc.returncode == 0 else "scorer-failed",
        "arm": arm,
        "n_targets": len(used),
        "targets": used,
        "returncode": proc.returncode,
        "stderr_tail": proc.stderr[-3000:],
    }
    agg = run_dir / "agg_results.csv"
    if agg.is_file():
        import csv

        with open(agg) as f:
            rows = list(csv.DictReader(f))
        rep["agg"] = rows
        rep["metrics"] = {k: v for k, v in rows[0].items()} if rows else {}
    (workdir / "result.json").write_text(json.dumps(rep, indent=2, default=str))
    vol.commit()
    print(json.dumps({k: rep[k] for k in ("status", "arm", "n_targets", "returncode")}, indent=2))
    return rep


@app.local_entrypoint()
def main(stage: str = "prep", n_targets: int = N_TARGETS, arm: str = "shipped") -> None:
    if stage == "prep":
        print(json.dumps(prep.remote(n_targets), indent=2, default=str))
        return
    print(json.dumps(score.remote(n_targets, arm), indent=2, default=str))
