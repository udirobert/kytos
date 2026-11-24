"""Kytos engine-v2 BioModelBench bundle — perturbation suite adapter.

Contract (biomodelbench.org/tasks/perturbation_suite):
    load_model(inputs_dir) -> object          (optional)
    predict(df, inputs_dir) -> pandas.DataFrame

Called once per dataset per half. `df` rows come from the task's
test_inputs.parquet; `inputs_dir` holds that dataset's support files
(controls.h5ad, gene_names.csv, normalization.json, contract.json).

Output: one row per input row, same order; columns per contract —
`expr` (full expression vector, normalized space) and `de_genes`
(ranked list of predicted DE gene names).

Model: control mean + context-masked L1 consensus delta weighted by the L2
DE head (`lfc_hat * de_prob`, k206), DE ranking from the same product. All
weights/tables ship inside the bundle; no network, CPU-only,
numpy+pandas(+anndata for controls).

NOTE: evidence npz built before 2026-11-24 carried `lfc_cal`, which k206
measured as a regression against the unshrunk consensus; rebuild the slices
off `lfc_hat * de_prob` before packaging (see experiments/k206-l3-swap).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

MODEL_DIR = Path(__file__).resolve().parent
EVID_DIR = MODEL_DIR / "evidence"  # <ctx>.npz: genes, targets, lfc_cal, de_prob

_STATE = {}


def _load_ctx(ctx: str) -> dict:
    if ctx in _STATE:
        return _STATE[ctx]
    npz = np.load(EVID_DIR / f"{ctx}.npz", allow_pickle=False)
    st = {
        "genes": npz["genes"].astype(str),
        "targets": npz["targets"].astype(str),
        # shipped effect = lfc_hat * de_prob**alpha (k206b) when the slice
        # carries `delta`; raw lfc_cal is kept for comparison only
        "lfc_cal": npz["delta"] if "delta" in npz.files else npz["lfc_cal"],
        "de_prob": npz["de_prob"],
    }
    st["t_idx"] = {t: i for i, t in enumerate(st["targets"])}
    st["g_idx"] = {g: i for i, g in enumerate(st["genes"])}
    if "int_res_genes" in npz:
        irg = npz["int_res_genes"].astype(str)
        st["int_res"] = {g: npz["int_res"][i] for i, g in enumerate(irg)}
    _STATE[ctx] = st
    return st


def _ctx_of(df: pd.DataFrame, inputs_dir: Path) -> str:
    if "dataset" in df.columns:
        ds = str(df["dataset"].iloc[0]).lower()
    else:
        cf = Path(inputs_dir) / "contract.json"
        ds = json.loads(cf.read_text()).get("dataset", "").lower() if cf.exists() else ""
    for key in ("norman", "k562", "rpe1", "jurkat", "hepg2", "h1"):
        if key in ds:
            return key
    raise KeyError(f"no evidence context for dataset={ds!r}")


def _combo_parts(lab: str):
    for sep in ("_", "+"):
        if sep in lab:
            parts = [p for p in lab.split(sep) if p]
            if len(parts) == 2:
                return parts
    return None


def _norman_delta(st, tgt):
    """norman19_combo: delta = d_A + d_B + 0.5*mean partner-interaction
    residual (self-seeded eval: median Pearson 0.93 on 31 held-out combos;
    store = /kytos-vol/bmb-norman/, singles + A_B labels on one axis)."""
    parts = _combo_parts(tgt)
    ti = st["t_idx"]
    if parts is None:
        return np.nan_to_num(st["lfc_cal"][ti[tgt]]) if tgt in ti else None
    a, b = parts
    if a not in ti or b not in ti:
        return None
    pred = np.nan_to_num(st["lfc_cal"][ti[a]]) + np.nan_to_num(st["lfc_cal"][ti[b]])
    if "int_res" in st:
        rs = [st["int_res"].get(k) for k in (a, b)]
        rs = [r for r in rs if r is not None]
        if rs:
            pred = pred + 0.5 * np.nan_to_num(np.mean(rs, axis=0))
    return pred


def _control_mean(inputs_dir: Path, genes: np.ndarray) -> np.ndarray:
    """Mean expression over the shipped controls.h5ad, in the task's
    normalized space, reindexed onto our gene axis."""
    import anndata as ad  # provided in sandbox

    ctl = ad.read_h5ad(Path(inputs_dir) / "controls.h5ad")
    x = ctl.X
    x = x.mean(axis=0)
    x = np.asarray(x).ravel()
    var_names = np.asarray(ctl.var_names.astype(str))
    # TODO(normalization.json): if the task expects target_sum scaling
    # different from the control file's space, rescale here per
    # normalization.json (e.g. x / x.sum() * target_sum).
    idx = {g: i for i, g in enumerate(var_names)}
    out = np.zeros(len(genes), dtype=np.float64)
    for j, g in enumerate(genes):
        i = idx.get(g)
        if i is not None:
            out[j] = x[i]
    return out


def load_model(inputs_dir):
    return {"inputs_dir": Path(inputs_dir)}


def predict(df: pd.DataFrame, inputs_dir) -> pd.DataFrame:
    inputs_dir = Path(inputs_dir)
    ctx = _ctx_of(df, inputs_dir)
    st = _load_ctx(ctx)
    ctrl = _control_mean(inputs_dir, st["genes"])

    tcol = next(
        c for c in ("perturbation", "target", "target_gene", "gene", "pert") if c in df.columns
    )
    n_de = 50  # TODO(contract): required de_genes list length

    expr_rows = np.tile(ctrl.astype(np.float32), (len(df), 1))
    de_rows = []
    for i, tgt in enumerate(df[tcol].astype(str)):
        j = st["t_idx"].get(tgt)
        delta = (
            _norman_delta(st, tgt)
            if ctx == "norman"
            else (st["lfc_cal"][j] if j is not None else None)
        )
        if delta is None:
            de_rows.append([""] * n_de)
            continue
        ok = np.isfinite(delta)
        expr_rows[i][ok] = np.expm1(np.clip(np.log1p(ctrl[ok]) + delta[ok], 0.0, 30.0))
        prob = st["de_prob"][j] if j is not None else 1.0
        w = np.where(ok, np.abs(delta) * prob, -np.inf)
        top = np.argsort(-w)[:n_de]
        de_rows.append([str(st["genes"][k]) for k in top if np.isfinite(w[k])])

    out = df.copy()
    out["expr"] = list(expr_rows)
    # list outputs travel as dicts of named scalar arrays per contract.py
    out["de_genes"] = [{"gene": r + [""] * (n_de - len(r))} for r in de_rows]
    return out
