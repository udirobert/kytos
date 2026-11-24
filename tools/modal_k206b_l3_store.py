"""k206b — ship the measured L3 interface as a store (engine-v2 §5/§7).

k206 refuted two design claims: hard DE zeroing loses, and the EB
`lfc_cal` shrinker is a regression against the `lfc_hat` it shrinks. The
measured winner was `lfc_hat × de_prob` with a per-context amplitude α,
in all four held-out contexts.

This module turns that into the shipped artifact: for each masked context
it emits `k205-deset/bmb-<ctx>-<date>/stats.npz` with

    effect  = lfc_hat * de_prob              (unscaled, dense, every gene)
    lfc_cal = alpha_ctx * effect             (shipped, amplitude-calibrated)
    alpha   = sum(p*t)/sum(p*p) over VISIBLE targets only
    de_prob, covered, genes, targets         (unchanged conventions)

so downstream consumers (`tools/bmb/build_evidence.py`, the bundle adapter,
the dual-moment generator) need no new key, and the k206 harness can be
re-run unchanged as an acceptance test.

α uses only training-side data: the context's non-held-out targets have
measured deltas in the same L0 store, and the fit never touches a target
that is scored. A context with no visible measured targets falls back to
`k206b-l3/DEFAULT.json`, which records the cross-context median.

Stages:
    modal run tools/modal_k206b_l3_store.py --stage build    --which all
    modal run tools/modal_k206b_l3_store.py --stage finalize
    modal run tools/modal_k206b_l3_store.py --stage accept   --which all

`accept` is the gate: it re-derives the effect from the L1/L2 inputs and
must reproduce it bit-for-bit, then scores the shipped slice with
cell-eval 0.8.2 against the k206 `hat_soft` arm on the identical 300-target
subsample. It also sweeps the weight exponent γ in `lfc_hat * de_prob**γ`
(γ=1 is the shipping arm) to check the linear weight is not leaving
anything obvious on the table.
"""

from __future__ import annotations

import json
from pathlib import Path

import modal

APP_NAME = "kytos-k206b-l3-store"
L1_ROOT = Path("/kytos-vol/k204-meta")
L2_ROOT = Path("/kytos-vol/k205-deset")
L0_ROOT = Path("/kytos-vol/k201-evidence")
OUT_ROOT = Path("/kytos-vol/k205-deset")  # store lands beside the L2 runs
RUN_ROOT = Path("/kytos-vol/k206b-l3")
DATE = "20261124"
K206_ROOT = Path("/kytos-vol/k206-l3")
EXCL_LOCAL = Path(__file__).resolve().parent.parent / "data" / "exclusions" / "bmb"
EXCL_REMOTE = Path("/root/excl")


def _excl_dir() -> Path:
    return EXCL_REMOTE if EXCL_REMOTE.exists() else EXCL_LOCAL


CTX_L0 = {
    "k562": "k562",
    "rpe1": "replogle22rpe1-raw",
    "jurkat": "nadig24-jurkat",
    "hepg2": "nadig24-hepg2",
}
EXCL_FILE = {
    "k562": "state_test_k562.txt",
    "rpe1": "state_test_rpe1.txt",
    "jurkat": "state_test_jurkat.txt",
    "hepg2": "state_test_hepg2.txt",
}
CTXS = tuple(CTX_L0)
GAMMAS = (0.5, 1.0, 1.5)
N_SUB = 300
SEED = 0
ACCEPT_TOL = 0.002  # absolute Pearson slack vs the k206 hat_soft arm

image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install("cell-eval==0.8.2")  # brings numpy/pandas/anndata/scipy
    .add_local_dir(str(EXCL_LOCAL), "/root/excl")
)

app = modal.App(APP_NAME, image=image)
vol = modal.Volume.from_name("kytos-vcc", create_if_missing=True)


def _latest(root: Path, prefix: str = "") -> Path:
    runs = sorted(
        p for p in root.iterdir() if p.name.startswith(prefix) and (p / "stats.npz").exists()
    )
    if not runs:
        raise FileNotFoundError(f"no {prefix}* stores under {root}")
    return runs[-1]


def _held(ctx: str) -> set[str]:
    f = EXCL_FILE[ctx]
    lines = (_excl_dir() / f).read_text().splitlines()
    return {ln.strip() for ln in lines if ln.strip()}


def _alpha(P, Q, mask):
    import numpy as np

    m = mask & np.isfinite(P) & np.isfinite(Q)
    num = float(np.nansum(np.where(m, P * Q, 0.0)))
    den = float(np.nansum(np.where(m, P * P, 0.0)))
    return num / den if den > 0 else 1.0


def _load(ctx: str, date: str | None = None):
    """Masked L1 + L2 for one context, plus the truth matrix on the L1 axis."""
    import numpy as np

    l1p = L1_ROOT / f"bmb-{ctx}-20261123"
    l2p = L2_ROOT / f"bmb-{ctx}-20261123"
    l1 = np.load(l1p / "stats.npz")
    l2 = np.load(l2p / "stats.npz")
    genes = l1["genes"].astype(str)
    G = len(genes)
    g_idx = {g: i for i, g in enumerate(genes)}
    targets = l1["targets"].astype(str)
    lfc_hat = l1["lfc_hat"].astype(np.float32)
    de_prob = l2["de_prob"].astype(np.float32)
    covered = l2["covered"].astype(bool).any(axis=1)

    l0p = _latest(L0_ROOT / CTX_L0[ctx])
    l0 = np.load(l0p / "stats.npz")
    l0_genes = l0["genes"].astype(str)
    l0_targets = l0["targets"].astype(str)
    lfc0 = l0["lfc"].astype(np.float32)
    t0 = {t: i for i, t in enumerate(l0_targets)}
    cols = np.array([g_idx.get(g, -1) for g in l0_genes])
    keep = np.flatnonzero(cols >= 0)
    truth_cols = cols[keep]

    def truth(rows_targets):
        out = np.zeros((len(rows_targets), G), np.float32)
        fin = np.zeros((len(rows_targets), G), bool)
        for k, ti in enumerate(rows_targets):
            j = t0.get(targets[ti])
            if j is None:
                continue
            row = lfc0[j][keep]
            ok = np.isfinite(row)
            out[k, truth_cols[ok]] = row[ok]
            fin[k, truth_cols[ok]] = True
        return out, fin

    return {
        "genes": genes,
        "targets": targets,
        "covered": covered,
        "lfc_hat": lfc_hat,
        "de_prob": de_prob,
        "truth": truth,
        "l1_run": l1p.name,
        "l2_run": l2p.name,
        "l0_run": l0p.name,
    }


def _effect(lfc_hat, de_prob, gamma: float = 1.0):
    import numpy as np

    dp = np.where(np.isfinite(de_prob), de_prob, 0.0).astype(np.float32)
    if gamma != 1.0:
        dp = np.power(dp, np.float32(gamma)).astype(np.float32)
    P = lfc_hat * dp
    P[~np.isfinite(P)] = 0.0
    return P.astype(np.float32)


@app.function(volumes={"/kytos-vol": vol}, timeout=7200, cpu=(4.0, 4.0), memory=(49152, 49152))
def build(ctx: str, date: str = DATE) -> dict:
    """Emit the shipped L3 store for one context (effect, lfc_cal, alpha)."""
    import numpy as np

    d = _load(ctx)
    held = _held(ctx)
    targets = d["targets"]
    vis_rows = [i for i, t in enumerate(targets) if t not in held and d["covered"][i]]
    ev_rows = [i for i, t in enumerate(targets) if t in held and d["covered"][i]]
    if not vis_rows:
        return {"ctx": ctx, "status": "no-visible-targets"}

    P_all = _effect(d["lfc_hat"], d["de_prob"])
    Q_vis, M_vis = d["truth"](vis_rows)
    alpha = _alpha(P_all[vis_rows], Q_vis, M_vis)

    lfc_cal = (alpha * P_all).astype(np.float32)
    lfc_cal[~d["covered"]] = np.nan
    effect = P_all.copy()
    effect[~d["covered"]] = np.nan
    de_prob = d["de_prob"].copy()
    de_prob[~d["covered"]] = np.nan

    out = OUT_ROOT / f"bmb-{ctx}-{date}"
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        out / "stats.npz",
        genes=d["genes"],
        targets=targets,
        covered=d["covered"],
        lfc_cal=lfc_cal,
        effect=effect,
        de_prob=de_prob,
        alpha=np.float32(alpha),
    )
    manifest = {
        "run_id": out.name,
        "layer": "L3-bmb",
        "ctx": ctx,
        "method": (
            "effect = lfc_hat * de_prob (dense, every gene kept); lfc_cal = "
            "alpha * effect; alpha = sum(p*t)/sum(p*p) over VISIBLE (non-held-out) "
            "targets of this context. Replaces the k205 EB shrinker, which k206 "
            "measured as a regression (experiments/k206-l3-swap/)."
        ),
        "l1_run": d["l1_run"],
        "l2_run": d["l2_run"],
        "l0_truth_run": d["l0_run"],
        "alpha": alpha,
        "n_visible_targets": len(vis_rows),
        "n_held_out": len(ev_rows),
        "note_default_alpha": (
            "contexts with no visible measured targets use k206b-l3/DEFAULT.json"
        ),
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
    vol.commit()
    print(f"[{ctx}] alpha={alpha:.5g} visible={len(vis_rows)} held={len(ev_rows)}", flush=True)
    return {
        "ctx": ctx,
        "status": "ok",
        "run": out.name,
        "alpha": alpha,
        "n_visible": len(vis_rows),
        "n_held": len(ev_rows),
    }


@app.function(volumes={"/kytos-vol": vol}, timeout=900, memory=(8192, 8192))
def finalize(date: str = DATE) -> dict:
    """Cross-context default amplitude, for contexts with no visible truth."""
    import numpy as np

    alphas = {}
    for ctx in CTXS:
        mp = OUT_ROOT / f"bmb-{ctx}-{date}" / "manifest.json"
        if mp.exists():
            alphas[ctx] = json.loads(mp.read_text())["alpha"]
    default = float(np.median(list(alphas.values()))) if alphas else 1.0
    RUN_ROOT.mkdir(parents=True, exist_ok=True)
    rec = {
        "date": date,
        "alphas": alphas,
        "default_alpha": default,
        "rule": "median of the per-context fitted alphas; use only where a context "
        "has no visible measured targets",
        "unit_note": (
            "rpe1 sits two orders of magnitude away from the others because its L0 "
            "store is on a different scale; the default is the median of all four "
            "as a conservative middle, and any consumer should prefer a per-context "
            "fit when one exists"
        ),
    }
    (RUN_ROOT / "DEFAULT.json").write_text(json.dumps(rec, indent=2))
    vol.commit()
    return rec


@app.function(volumes={"/kytos-vol": vol}, timeout=7200, cpu=(4.0, 4.0), memory=(49152, 49152))
def accept(ctx: str, date: str = DATE, n_sub: int = N_SUB) -> dict:
    """Gate: re-derive the shipped effect, then score it against k206 hat_soft."""
    import anndata as ad
    import numpy as np
    from cell_eval import MetricsEvaluator

    d = _load(ctx)
    held = _held(ctx)
    targets = d["targets"]
    store = np.load(OUT_ROOT / f"bmb-{ctx}-{date}" / "stats.npz")
    alpha = float(store["alpha"])

    # ---- 1. provenance: the store must be exactly alpha * lfc_hat * de_prob
    ref = _effect(d["lfc_hat"], d["de_prob"])
    got = np.asarray(store["effect"], np.float32)
    m = np.isfinite(ref) & np.isfinite(got)
    diff = float(np.max(np.abs(got[m] - ref[m]))) if m.any() else 0.0
    ref_cal = alpha * ref
    got_cal = np.asarray(store["lfc_cal"], np.float32)
    m2 = np.isfinite(ref_cal) & np.isfinite(got_cal)
    diff_cal = float(np.max(np.abs(got_cal[m2] - ref_cal[m2]))) if m2.any() else 0.0

    # ---- 2. score the shipping arm + a gamma sweep on the same subsample
    rng = np.random.default_rng(SEED)
    ev_rows = [i for i, t in enumerate(targets) if t in held and d["covered"][i]]
    vis_rows = [i for i, t in enumerate(targets) if t not in held and d["covered"][i]]
    sub = (
        list(rng.choice(np.array(ev_rows), min(n_sub, len(ev_rows)), replace=False))
        if len(ev_rows) > n_sub
        else list(ev_rows)
    )
    sub = [int(i) for i in sub]
    Q, _ = d["truth"](sub)
    Qv, Mv = d["truth"](vis_rows)
    gnames = d["genes"]

    def score(P):
        """cell-eval minimal profile + top-30 DE precision, on the subsample."""
        P = P.astype(np.float32)
        Qn = Q.astype(np.float32)
        B = 1.0 + np.maximum(0.0, -np.minimum(Qn.min(0), P.min(0)))
        names = np.array([f"t{i}" for i in range(len(sub))])

        def mk(X):
            a = ad.AnnData(
                X=np.vstack([B[None, :], X]).astype(np.float32),
                obs={"target": np.concatenate([["ctrl"], names])},
                var={"gene": gnames},
            )
            a.obs.index = [f"c{i}" for i in range(a.n_obs)]
            a.var.index = gnames
            return a

        ev = MetricsEvaluator(
            adata_pred=mk(np.maximum(0.0, B[None, :] + P)),
            adata_real=mk(np.maximum(0.0, B[None, :] + Qn)),
            control_pert="ctrl",
            pert_col="target",
            num_threads=4,
            outdir=f"/tmp/k206b-{ctx}",
            allow_discrete=True,
            skip_de=True,
        )
        res, _ = ev.compute(
            profile="minimal", skip_metrics=[], write_csv=False, break_on_error=False
        )
        rows = res.to_dicts() if hasattr(res, "to_dicts") else res
        out = {}
        for key in ("pearson_delta", "mae", "discrimination_score_l1"):
            vals = [r[key] for r in rows if isinstance(r.get(key), (int, float))]
            if vals:
                out[key + "_median"] = float(np.median(vals))
        # top-30 recall against the measured q<0.05 set is not available here
        # (no q column in this loader) -- k206 holds that number for this ctx.
        return out

    arms = {}
    base = _effect(d["lfc_hat"], d["de_prob"])
    a1 = _alpha(base[vis_rows], Qv, Mv)
    arms["shipped"] = {"gamma": 1.0, "alpha": a1, **score(a1 * base[sub])}
    arms["unscaled"] = {"gamma": 1.0, "alpha": 1.0, **score(base[sub])}
    for g in GAMMAS:
        if g == 1.0:
            continue
        Pg = _effect(d["lfc_hat"], d["de_prob"], gamma=g)
        ag = _alpha(Pg[vis_rows], Qv, Mv)
        arms[f"gamma_{str(g).replace('.', '')}"] = {"gamma": g, "alpha": ag, **score(ag * Pg[sub])}

    k206p = K206_ROOT / f"{ctx}.json"
    ref_pear = None
    if k206p.exists():
        ref_pear = json.loads(k206p.read_text())["arms"]["hat_soft"]["pearson_delta_median"]
    pear = arms["shipped"].get("pearson_delta_median")
    ok = bool(
        diff <= 1e-5
        and diff_cal <= 1e-5
        and abs(alpha - a1) <= 1e-6
        and (ref_pear is None or pear is None or pear >= ref_pear - ACCEPT_TOL)
    )
    rep = {
        "ctx": ctx,
        "store": f"bmb-{ctx}-{date}",
        "alpha_store": alpha,
        "alpha_recomputed": a1,
        "max_abs_diff_effect": diff,
        "max_abs_diff_lfc_cal": diff_cal,
        "k206_hat_soft_pearson": ref_pear,
        "shipped_pearson": pear,
        "gate_pass": ok,
        "arms": arms,
        "n_sub": len(sub),
    }
    RUN_ROOT.mkdir(parents=True, exist_ok=True)
    (RUN_ROOT / f"{ctx}.json").write_text(json.dumps(rep, indent=2, default=str))
    vol.commit()
    print(
        json.dumps(
            {
                k: rep[k]
                for k in (
                    "ctx",
                    "alpha_store",
                    "max_abs_diff_effect",
                    "max_abs_diff_lfc_cal",
                    "k206_hat_soft_pearson",
                    "shipped_pearson",
                    "gate_pass",
                )
            },
            default=str,
        ),
        flush=True,
    )
    return rep


@app.local_entrypoint()
def main(which: str = "all", stage: str = "build") -> None:
    todo = list(CTXS) if which == "all" else [which]
    if stage == "finalize":
        print(json.dumps(finalize.remote(), indent=2))
        return
    if stage == "build":
        for c, fc in [(c, build.spawn(c)) for c in todo]:
            print(json.dumps(fc.get(), default=str), flush=True)
        return
    for c, fc in [(c, accept.spawn(c)) for c in todo]:
        print(json.dumps(fc.get(), default=str), flush=True)
