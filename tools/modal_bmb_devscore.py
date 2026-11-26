"""Dev-score BMB evidence slices with the real cell-eval 0.8.2 metric
implementations on Modal.

For each context we feed per-target MEAN expression rows in delta space:
  X_real = measured delta (truth npz),  X_pred = predicted delta,
  control row = zeros for both.
cell-eval then computes delta-space metrics (pearson_delta, mae_delta,
mse_delta) with the same code BMB's scorer uses. DE-based metrics (DES,
pdex) and PDS are skipped — they need per-cell data; our top-k DE overlap
proxy from build_evidence stands in until controls/held-out cells ship.

Usage:
  modal run tools/modal_bmb_devscore.py            # all ctxs with truth
  modal run tools/modal_bmb_devscore.py --ctx k562
"""

import json
from pathlib import Path

import modal

APP_NAME = "kytos-bmb-devscore"
VOL_NAME = "kytos-vcc"
EVID_ROOT = Path("/kytos-vol/bmb-bundle/evidence")
OUT_ROOT = Path("/kytos-vol/bmb-bundle/devscore")

CTXS = ["k562", "rpe1", "jurkat", "hepg2", "h1", "norman"]

image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install("cell-eval==0.8.2")
    .add_local_file(str(Path(__file__).resolve()), "/root/modal_bmb_devscore.py")
)

app = modal.App(APP_NAME, image=image)
vol = modal.Volume.from_name(VOL_NAME, create_if_missing=True)


@app.function(
    cpu=(2.0, 2.0),
    memory=(16384, 16384),
    timeout=3600,
    volumes={"/kytos-vol": vol},
)
def score_ctx(ctx: str) -> dict:
    import anndata as ad
    import numpy as np
    from cell_eval import MetricsEvaluator

    ev = np.load(EVID_ROOT / f"{ctx}.npz", allow_pickle=False)
    tp = EVID_ROOT / f"{ctx}.truth.npz"
    if not tp.exists():
        return {"ctx": ctx, "status": "no-truth"}
    tr = np.load(tp, allow_pickle=False)

    genes = ev["genes"].astype(str)
    g_idx = {g: i for i, g in enumerate(genes)}
    t_idx = {t: i for i, t in enumerate(ev["targets"].astype(str))}

    # --- align held-out truth targets to pred rows ---
    truth_targets = tr["targets"].astype(str)
    shared = [(t_idx[t], i) for i, t in enumerate(truth_targets) if t in t_idx]
    if not shared:
        return {"ctx": ctx, "status": "no-shared-targets"}
    p_rows = np.array([u for u, _ in shared])
    e_rows = np.array([e for _, e in shared])
    names = np.array([truth_targets[e] for _, e in shared])

    # truth npz stores true deltas over the TRUTH gene axis — remap onto the
    # shared evidence gene axis
    tg = tr["genes"].astype(str)
    keep = np.array([g_idx.get(g, -1) for g in tg])
    col_map = np.flatnonzero(keep >= 0)
    tgt_cols = keep[col_map]

    G = len(genes)
    n = len(shared)
    D_real = np.zeros((n, G), np.float32)
    D_real[:, tgt_cols] = tr["lfc_true"][e_rows][:, col_map].astype(np.float32)
    D_pred = np.zeros((n, G), np.float32)
    pred_key = next(k for k in ("delta", "lfc_cal", "lfc_hat") if k in ev.files)
    D_pred[:] = ev[pred_key][p_rows].astype(np.float32)
    D_pred[~np.isfinite(D_pred)] = 0.0
    D_real[~np.isfinite(D_real)] = 0.0

    # cell-eval requires non-negative expression input and computes deltas
    # internally vs the control row. A shared per-gene baseline B cancels:
    # (B + d) - B = d. B lifts every row >= 0.
    B = 1.0 + np.maximum(0.0, -np.minimum(D_real.min(0), D_pred.min(0)))
    ctrl_row = B[None, :].astype(np.float32)
    X_real = np.maximum(0.0, B[None, :] + D_real).astype(np.float32)
    X_pred = np.maximum(0.0, B[None, :] + D_pred).astype(np.float32)

    def _mk(X: np.ndarray, pert_names: np.ndarray) -> ad.AnnData:
        obs_names = np.concatenate([["ctrl"], pert_names])
        a = ad.AnnData(
            X=np.vstack([ctrl_row, X]).astype(np.float32),
            obs={"target": obs_names},
            var={"gene": genes},
        )
        a.obs.index = [f"c{i}" for i in range(a.n_obs)]
        a.var.index = genes
        return a

    a_real = _mk(X_real, names)
    a_pred = _mk(X_pred, names)

    evl = MetricsEvaluator(
        adata_pred=a_pred,
        adata_real=a_real,
        control_pert="ctrl",
        pert_col="target",
        num_threads=2,
        outdir=f"/tmp/celleval-{ctx}",
        allow_discrete=True,  # skip lognorm-scale gate; deltas are store-native units
        skip_de=True,
    )
    res, _ = evl.compute(
        profile="minimal",
        skip_metrics=[],
        write_csv=False,
        break_on_error=False,
    )
    rows = res.to_dicts() if hasattr(res, "to_dicts") else res
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    (OUT_ROOT / f"{ctx}.json").write_text(json.dumps(rows, default=str, indent=2))
    vol.commit()
    return {"ctx": ctx, "status": "ok", "n_targets": int(n), "metrics": rows}


@app.local_entrypoint()
def main(which: str = "all") -> None:
    todo = CTXS if which == "all" else [which]
    calls = [(c, score_ctx.spawn(c)) for c in todo]
    for c, fc in calls:
        print(json.dumps(fc.get(), default=str))
