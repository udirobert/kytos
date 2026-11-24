"""k206 — L3 interface swap: dense delta -> (lfc_cal, de_prob) (design §7).

Engine-v2 §7 changes what the generator consumes: a *calibrated effect* per
gene instead of a dense delta, with non-DE genes zeroed cleanly ("the
implicit-DE-knob failure mode the post-mortem names"). This module measures
whether that swap helps, on held-out targets where measured ground truth
exists, using cell-eval 0.8.2's own metric implementations.

Two evidence sources are scored side by side, both masked so no same-context
evidence reaches the held-out genes:

    cal : L2 `lfc_cal`   (k205-deset/bmb-<ctx>-<date>)  -- EB-shrunk
    hat : L1 `lfc_hat`   (k204-meta/bmb-<ctx>-<date>)   -- unshrunk

`de_prob` comes from L2 for every arm. Arms, per source:

    {src}         dense effect vector (reference)
    {src}_a       dense, amplitude alpha fit on VISIBLE (non-held-out) targets
    {src}_soft    effect * de_prob (continuous gate)
    {src}_soft_a  same, alpha fit
    {src}_top30   keep top-30 by |effect|*de_prob (DE-set interface, K=30)
    {src}_gate64  hard gate at de_prob >= 0.64

`alpha` = per-context scalar sum(p*t)/sum(p*p) over VISIBLE targets only, so
every arm is scored at its best honest amplitude and `mae` stops being
dominated by the store-unit mismatch. pearson/overlap are scale-invariant.

Metrics per arm:
  - cell-eval 0.8.2 (minimal profile, skip_de) on a 300-target held-out
    subsample: pearson_delta, mae, mse, discrimination_score_l1
  - numpy on the FULL held-out set: masked pearson, overlap with the measured
    DE set (q<0.05) for K=30 and K=50 — precision and recall — plus overlap
    with truth's own top-50 by |lfc|, median nonzero count
  - `de_prob_auroc_heldout`: does the L2 probability head transfer to a
    context it never saw? (numpy, full held-out set)
  - one `cal_full` cell-eval arm on the full held-out set as a drift check
    against the 2026-11-23 dev table

Run:
    modal run tools/modal_k206_l3_swap.py --stage audit
    modal run tools/modal_k206_l3_swap.py --stage regime
    modal run tools/modal_k206_l3_swap.py --which k562
    modal run tools/modal_k206_l3_swap.py --which all
"""

from __future__ import annotations

import json
from pathlib import Path

import modal

APP_NAME = "kytos-k206-l3-swap"
L1_ROOT = Path("/kytos-vol/k204-meta")
L2_ROOT = Path("/kytos-vol/k205-deset")
L0_ROOT = Path("/kytos-vol/k201-evidence")
OUT_ROOT = Path("/kytos-vol/k206-l3")
DATE = "20261123"
EXCL_LOCAL = Path(__file__).resolve().parent.parent / "data" / "exclusions" / "bmb"
EXCL_REMOTE = Path("/root/excl")


def _excl_dir() -> Path:
    """Mounted at /root/excl in the container; local repo path otherwise."""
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

SOURCES = ("cal", "hat")
KINDS = ("dense", "dense_a", "soft", "soft_a", "top30", "gate64")
N_SUB = 300
SEED = 0
BAND_LO, BAND_HI = 22, 44
Q_DE = 0.05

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


def _held(ctx: str) -> list[str]:
    f = EXCL_FILE[ctx]
    return [ln.strip() for ln in (_excl_dir() / f).read_text().splitlines() if ln.strip()]


def _alpha(P, Q, mask):
    import numpy as np

    m = mask & np.isfinite(P) & np.isfinite(Q)
    num = float(np.nansum(np.where(m, P * Q, 0.0)))
    den = float(np.nansum(np.where(m, P * P, 0.0)))
    return num / den if den > 0 else 1.0


@app.function(volumes={"/kytos-vol": vol}, timeout=1800, memory=(16384, 16384))
def audit(ctx: str, date: str = DATE) -> dict:
    """Cheap provenance check: what the L2 / L1 evidence actually carries."""
    import numpy as np

    l2p = L2_ROOT / f"bmb-{ctx}-{date}"
    l1p = L1_ROOT / f"bmb-{ctx}-{date}"
    l2 = np.load(l2p / "stats.npz")
    l1 = np.load(l1p / "stats.npz")
    de_prob = l2["de_prob"]
    fin = np.isfinite(de_prob)
    held = _held(ctx)
    t_l2 = {t: i for i, t in enumerate(l2["targets"].astype(str))}
    held_rows = [t_l2[t] for t in held if t in t_l2]
    return {
        "ctx": ctx,
        "l2_run": l2p.name,
        "l1_run": l1p.name,
        "same_gene_axis": bool(np.array_equal(l1["genes"], l2["genes"])),
        "same_target_axis": bool(np.array_equal(l1["targets"], l2["targets"])),
        "n_genes": int(l2["genes"].shape[0]),
        "n_targets": int(l2["targets"].shape[0]),
        "held_out": len(held),
        "held_in_l2": len(held_rows),
        "de_prob_min": float(np.nanmin(de_prob)) if fin.any() else None,
        "de_prob_max": float(np.nanmax(de_prob)) if fin.any() else None,
        "de_prob_p50": float(np.nanmedian(de_prob)) if fin.any() else None,
        "de_prob_is_probability": bool(fin.any() and np.nanmax(de_prob) <= 1.0001),
        "held_de_prob_p50": (float(np.nanmedian(de_prob[held_rows])) if held_rows else None),
        "held_count_at_064_median": (
            float(np.median((de_prob[held_rows] >= 0.64).sum(axis=1))) if held_rows else None
        ),
        "lfc_cal_abs_median": float(np.nanmedian(np.abs(l2["lfc_cal"]))),
        "lfc_hat_abs_median": float(np.nanmedian(np.abs(l1["lfc_hat"]))),
    }


@app.function(volumes={"/kytos-vol": vol}, timeout=1800, memory=(16384, 16384))
def regime(ctx: str) -> dict:
    """Measured DE regime of the truth store: what the count target should be.

    Quantiles of the q<0.05 gene count per held-out target, so DE-count
    calibration has a per-context reference instead of the global 22--44
    wrap-up figure.
    """
    import numpy as np

    l0p = _latest(L0_ROOT / CTX_L0[ctx])
    l0 = np.load(l0p / "stats.npz")
    l0_targets = l0["targets"].astype(str)
    t_l0 = {t: i for i, t in enumerate(l0_targets)}
    held = [t for t in _held(ctx) if t in t_l0]
    rows = np.array([t_l0[t] for t in held])
    q = l0["q"] if "q" in l0.files else None
    out = {"ctx": ctx, "store": l0p.name, "n_held": len(rows)}
    if q is None:
        out["error"] = "no q in store"
        return out
    for alpha in (0.01, 0.05, 0.10):
        cnt = np.nansum(q[rows] < alpha, axis=1)
        tag = str(alpha).replace(".", "")
        out[f"de_median_q{tag}"] = float(np.median(cnt))
        out[f"de_q25_q{tag}"] = float(np.percentile(cnt, 25))
        out[f"de_q75_q{tag}"] = float(np.percentile(cnt, 75))
    c05 = np.nansum(q[rows] < Q_DE, axis=1)
    out["de_frac_in_22_44_at_q05"] = float(((c05 >= BAND_LO) & (c05 <= BAND_HI)).mean())
    return out


@app.function(volumes={"/kytos-vol": vol}, timeout=7200, cpu=(4.0, 4.0), memory=(49152, 49152))
def arms(ctx: str, date: str = DATE, n_sub: int = N_SUB) -> dict:
    import anndata as ad
    import numpy as np
    from cell_eval import MetricsEvaluator

    rng = np.random.default_rng(SEED)
    held = set(_held(ctx))

    l2 = np.load(L2_ROOT / f"bmb-{ctx}-{date}" / "stats.npz")
    l1 = np.load(L1_ROOT / f"bmb-{ctx}-{date}" / "stats.npz")
    genes = l2["genes"].astype(str)
    G = len(genes)
    g_idx = {g: i for i, g in enumerate(genes)}
    if not np.array_equal(l1["genes"], l2["genes"]):
        raise ValueError("L1/L2 gene axes differ")
    l2_targets = l2["targets"].astype(str)
    t_l2 = {t: i for i, t in enumerate(l2_targets)}
    cov_l2 = l2["covered"].astype(bool).any(axis=1)
    de_prob = l2["de_prob"].astype(np.float32)
    cal = l2["lfc_cal"].astype(np.float32)
    hat = l1["lfc_hat"].astype(np.float32)

    l0p = _latest(L0_ROOT / CTX_L0[ctx])
    l0 = np.load(l0p / "stats.npz")
    l0_genes = l0["genes"].astype(str)
    l0_targets = l0["targets"].astype(str)
    t_l0 = {t: i for i, t in enumerate(l0_targets)}
    # materialize once: npz[name] re-decompresses the full member per access
    lfc0 = l0["lfc"].astype(np.float32)
    q0 = l0["q"].astype(np.float32) if "q" in l0.files else None
    cov_l0 = l0["covered"].astype(bool) if "covered" in l0.files else np.ones(len(l0_targets), bool)

    cols = np.array([g_idx.get(g, -1) for g in l0_genes])
    keep = np.flatnonzero(cols >= 0)
    truth_cols = cols[keep]

    def truth(targets):
        """Zero-filled truth + finite mask + measured DE mask, on the union axis."""
        n = len(targets)
        out = np.zeros((n, G), np.float32)
        fin = np.zeros((n, G), bool)
        de = np.zeros((n, G), bool)
        for k, t in enumerate(targets):
            j = t_l0.get(t)
            if j is None:
                continue
            row = lfc0[j][keep]
            ok = np.isfinite(row)
            out[k, truth_cols[ok]] = row[ok]
            fin[k, truth_cols[ok]] = True
            if q0 is not None:
                qr = q0[j][keep]
                sig = ok & np.isfinite(qr) & (qr < Q_DE)
                de[k, truth_cols[sig]] = True
        return out, fin, de

    shared = [t for t in l2_targets if cov_l2[t_l2[t]] and t in t_l0 and cov_l0[t_l0[t]]]
    ev_all = [t for t in shared if t in held]
    vis_all = [t for t in shared if t not in held]
    if not ev_all:
        return {"ctx": ctx, "status": "no-held-out-truth"}
    print(f"[{ctx}] visible {len(vis_all)} eval {len(ev_all)}", flush=True)

    Q_vis, M_vis, _ = truth(vis_all)
    Q_all, M_all, D_all = truth(ev_all)
    ev_rows_all = np.array([t_l2[t] for t in ev_all])
    ev_sub = (
        list(rng.choice(np.array(ev_all), min(n_sub, len(ev_all)), replace=False))
        if len(ev_all) > n_sub
        else list(ev_all)
    )
    pos = {t: i for i, t in enumerate(ev_all)}
    sub_idx = np.array([pos[t] for t in ev_sub])
    Q_sub, M_sub, D_sub = Q_all[sub_idx], M_all[sub_idx], D_all[sub_idx]

    def build(src, kind, rows, Q, M):
        P = (cal if src == "cal" else hat)[rows].copy()
        P[~np.isfinite(P)] = 0.0
        dp = de_prob[rows]
        dp_f = np.where(np.isfinite(dp), dp, 0.0)
        if kind in ("soft", "soft_a"):
            P = P * dp_f
        elif kind == "gate64":
            P = P * (dp_f >= 0.64).astype(np.float32)
        elif kind == "top30":
            order = np.argsort(-(np.abs(P) * dp_f), axis=1)
            m = np.zeros(P.shape, bool)
            np.put_along_axis(m, order[:, :30], True, axis=1)
            P = np.where(m, P, 0.0).astype(np.float32)
        a = _alpha(P, Q, M) if kind.endswith("_a") else 1.0
        return (a * P).astype(np.float32), a

    def de_metrics(P, D, K):
        """Precision/recall of the predicted top-K against the measured DE set."""
        prec, rec = [], []
        for i in range(P.shape[0]):
            n_de = int(D[i].sum())
            if n_de == 0:
                continue
            pi = np.where(D[i], P[i], P[i])  # P is already zero-filled
            top = np.argpartition(-np.abs(pi), K)[:K]
            hit = int(D[i][top].sum())
            prec.append(hit / K)
            rec.append(hit / min(n_de, K))
        return (
            (float(np.mean(prec)) if prec else None),
            (float(np.mean(rec)) if rec else None),
            len(prec),
        )

    def de_prob_auroc(P, D, M):
        """Rank-based AUROC of de_prob against the measured DE calls."""
        pos = P[D & M]
        neg = P[M & ~D]
        if pos.size == 0 or neg.size == 0:
            return None
        allv = np.concatenate([pos, neg])
        order = np.argsort(allv)
        ranks = np.empty(allv.size, np.float64)
        ranks[order] = np.arange(1, allv.size + 1)
        r_pos = ranks[: pos.size].sum()
        return float((r_pos - pos.size * (pos.size + 1) / 2.0) / (pos.size * neg.size))

    def numpy_metrics(P, Q, M, D):
        cors = []
        for i in range(P.shape[0]):
            mm = M[i]
            if mm.sum() > 10 and P[i][mm].std() > 0 and Q[i][mm].std() > 0:
                cors.append(float(np.corrcoef(P[i][mm], Q[i][mm])[0, 1]))
        ov = []
        for i in range(P.shape[0]):
            mm = M[i]
            if mm.sum() <= 50:
                continue
            pi = np.where(mm, P[i], -np.inf)
            qi = np.where(mm, np.abs(Q[i]), -np.inf)
            ov.append(
                len(set(np.argpartition(-pi, 50)[:50]) & set(np.argpartition(-qi, 50)[:50])) / 50
            )
        p30, r30, n30 = de_metrics(P, D, 30)
        p50, r50, _ = de_metrics(P, D, 50)
        nz = np.count_nonzero(P, axis=1)
        return {
            "np_pearson_masked_median": float(np.median(cors)) if cors else None,
            "de_overlap50_by_abs_lfc": float(np.mean(ov)) if ov else None,
            "de_precision30": p30,
            "de_recall30": r30,
            "de_precision50": p50,
            "de_recall50": r50,
            "de_targets_scored": n30,
            "n_nonzero_median": float(np.median(nz)),
            "n_nonzero_frac_in_band": float(((nz >= BAND_LO) & (nz <= BAND_HI)).mean()),
        }

    def celleval(P, Q):
        B = 1.0 + np.maximum(0.0, -np.minimum(Q.min(0), P.min(0)))
        Xr = np.maximum(0.0, B[None, :] + Q).astype(np.float32)
        Xp = np.maximum(0.0, B[None, :] + P).astype(np.float32)
        ctrl = B[None, :].astype(np.float32)
        names = np.array([f"t{i}" for i in range(P.shape[0])])

        def mk(X):
            a = ad.AnnData(
                X=np.vstack([ctrl, X]).astype(np.float32),
                obs={"target": np.concatenate([["ctrl"], names])},
                var={"gene": genes},
            )
            a.obs.index = [f"c{i}" for i in range(a.n_obs)]
            a.var.index = genes
            return a

        ev = MetricsEvaluator(
            adata_pred=mk(Xp),
            adata_real=mk(Xr),
            control_pert="ctrl",
            pert_col="target",
            num_threads=4,
            outdir=f"/tmp/ce-{ctx}-{P.shape[0]}",
            allow_discrete=True,
            skip_de=True,
        )
        res, _ = ev.compute(
            profile="minimal", skip_metrics=[], write_csv=False, break_on_error=False
        )
        rows = res.to_dicts() if hasattr(res, "to_dicts") else res
        out = {}
        for key in ("pearson_delta", "mae", "mse", "discrimination_score_l1"):
            vals = [r[key] for r in rows if isinstance(r.get(key), (int, float))]
            if vals:
                out[key + "_median"] = float(np.median(vals))
        return out

    report = {
        "ctx": ctx,
        "l2_run": f"bmb-{ctx}-{date}",
        "l1_run": f"bmb-{ctx}-{date}",
        "l0_run": l0p.name,
        "n_visible": len(vis_all),
        "n_eval": len(ev_all),
        "n_eval_sub": len(ev_sub),
        "de_prob_auroc_heldout": de_prob_auroc(de_prob[ev_rows_all], D_all, M_all),
        "measured_de_count_median": float(np.median(D_all.sum(axis=1))),
        "arms": {},
    }

    for src in SOURCES:
        for kind in KINDS:
            name = f"{src}_{kind}" if kind != "dense" else src
            P_sub, a = build(src, kind, np.array([t_l2[t] for t in ev_sub]), Q_sub, M_sub)
            rec = {"source": src, "kind": kind, "alpha_sub": a}
            rec.update(numpy_metrics(P_sub, Q_sub, M_sub, D_sub))
            rec.update(celleval(P_sub, Q_sub))
            # full-set numpy pass
            P_all, af = build(src, kind, ev_rows_all, Q_all, M_all)
            nm = numpy_metrics(P_all, Q_all, M_all, D_all)
            rec["full_alpha"] = af
            rec["full_np_pearson_masked_median"] = nm["np_pearson_masked_median"]
            rec["full_de_overlap50_by_abs_lfc"] = nm["de_overlap50_by_abs_lfc"]
            rec["full_de_precision30"] = nm["de_precision30"]
            rec["full_de_recall30"] = nm["de_recall30"]
            rec["full_de_precision50"] = nm["de_precision50"]
            rec["full_de_recall50"] = nm["de_recall50"]
            rec["full_n_nonzero_median"] = nm["n_nonzero_median"]
            if src == "cal" and kind == "dense":
                rec["cal_full_cell_eval"] = celleval(P_all, Q_all)
            report["arms"][name] = rec
            print(f"[{ctx}] {name}: {json.dumps(rec)}", flush=True)

    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    (OUT_ROOT / f"{ctx}.json").write_text(json.dumps(report, indent=2, default=str))
    vol.commit()
    return report


@app.local_entrypoint()
def main(which: str = "all", stage: str = "arms") -> None:
    todo = list(CTXS) if which == "all" else [which]
    if stage == "audit":
        for c, fc in [(c, audit.spawn(c)) for c in todo]:
            print(json.dumps({"ctx": c, "audit": fc.get()}, indent=2, default=str))
        return
    if stage == "regime":
        for c, fc in [(c, regime.spawn(c)) for c in todo]:
            print(json.dumps({"ctx": c, "regime": fc.get()}, indent=2, default=str))
        return
    calls = [(c, arms.spawn(c)) for c in todo]
    for c, fc in calls:
        r = fc.get()
        print(json.dumps({"ctx": c, "selfcheck": r.get("status", "ok")}, default=str))
