"""BMB bundle evidence builder — slice masked-L1 + L2 rows into per-ctx npz.

The shipped knockdown-context effect is ``alpha_ctx * lfc_hat * de_prob``
(k206b): the ``de_prob`` exponent is fixed at 1 and ``alpha_ctx`` is a scalar
amplitude fitted on visible, non-held-out targets. k206
(experiments/k206-l3-swap/RESULTS.md) measured the older EB ``lfc_cal`` slice
as worse than the raw consensus, and the weighted consensus as better than
either.

For each BMB context, pulls the masked L1 store (bmb-<ctx>-<date>) and the
masked L2 store, extracts the held-out targets' lfc_cal/de_prob rows (plus
lfc_hat fallback), and writes final_model/evidence/<ctx>.npz consumed by
predict.py. Self-score: the unmasked L0 store's measured lfc for the same
targets is also emitted as evidence/<ctx>.truth.npz for local dev eval —
it's stripped before packaging the real bundle.

Run:
  modal run tools/bmb/build_evidence.py --date 20261124
"""

from __future__ import annotations

import json
from pathlib import Path

import modal

APP_NAME = "kytos-bmb-evidence"
L1_ROOT = Path("/kytos-vol/k204-meta")
L2_ROOT = Path("/kytos-vol/k205-deset")
L0_ROOT = Path("/kytos-vol/k201-evidence")
OUT_ROOT = Path("/kytos-vol/bmb-bundle/evidence")
EXCL = Path(__file__).resolve().parent.parent.parent / "data" / "exclusions" / "bmb"

CTX_L0 = {  # context -> L0 store dir holding measured deltas for held-out targets
    "k562": "k562",
    "rpe1": "replogle22rpe1-raw",
    "jurkat": "nadig24-jurkat",
    "hepg2": "nadig24-hepg2",
    "h1": "h1",
}
EXCL_FILE = {
    "k562": "state_test_k562.txt",
    "rpe1": "state_test_rpe1.txt",
    "jurkat": "state_test_jurkat.txt",
    "hepg2": "state_test_hepg2.txt",
    "h1": "vcc2025_validation.txt",
}

image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install("numpy==2.2.6")
    .add_local_dir(str(EXCL), "/root/excl")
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


@app.function(volumes={"/kytos-vol": vol}, timeout=7200, memory=(32768, 32768))
def build(date: str, l2_run: str = "", norman_run: str = "combo-20261123") -> dict:
    import numpy as np

    report = {}
    for ctx, l0_dir in CTX_L0.items():
        print(f"[{ctx}] loading stores...", flush=True)
        held = [
            ln.strip()
            for ln in (Path("/root/excl") / EXCL_FILE[ctx]).read_text().splitlines()
            if ln.strip()
        ]
        l1_path = _latest(L1_ROOT, f"bmb-{ctx}-")
        l1 = np.load(l1_path / "stats.npz")
        genes = l1["genes"].astype(str)
        t_l1 = {t: i for i, t in enumerate(l1["targets"].astype(str))}
        lfc_hat = l1["lfc_hat"]
        z_hat = l1["z_hat"]

        rows, have_l1 = [], 0
        for t in held:
            if t in t_l1:
                rows.append((t, t_l1[t]))
                have_l1 += 1
        if not rows:
            report[ctx] = {"error": "no held-out targets in L1", "held": len(held)}
            continue
        sel = np.array([j for _, j in rows])
        kept_targets = np.array([t for t, _ in rows])

        lfc_hat_sel = lfc_hat[sel].astype(np.float32)
        lfc_cal = lfc_hat_sel.copy()
        de_prob = np.where(np.isfinite(z_hat[sel]), np.abs(z_hat[sel]), np.nan)
        # per-ctx masked L2 (bmb-<ctx>-<date>) wins; l2_run fallback for a
        # shared store. L2 supplies de_prob + lfc_cal (comparison column —
        # k206 measured raw lfc_cal worse than the lfc_hat*de_prob blend).
        l2_path = L2_ROOT / f"bmb-{ctx}-{date}"
        if not (l2_path / "stats.npz").exists() and l2_run:
            l2_path = L2_ROOT / l2_run
        l2_used = "lfc_hat+z_hat fallback"
        store_alpha = None
        if (l2_path / "stats.npz").exists():
            l2 = np.load(l2_path / "stats.npz")
            t_l2 = {t: i for i, t in enumerate(l2["targets"].astype(str))}
            # decompress once — NpzFile.__getitem__ re-inflates per access
            lfc2, dep2 = l2["lfc_cal"], l2["de_prob"]
            for k, t in enumerate(kept_targets):
                j = t_l2.get(t)
                if j is not None:
                    lfc_cal[k] = lfc2[j]
                    de_prob[k] = dep2[j]
            del lfc2, dep2
            l2_used = l2_path.name
            # a k206b store already carries the amplitude its builder fitted
            # on VISIBLE targets; prefer it over any fit done here
            if "alpha" in l2.files:
                store_alpha = float(l2["alpha"])

        # truth slice — measured deltas from the same-context L0 store
        # (dev-only, stripped before packaging)
        l0 = np.load(_latest(L0_ROOT / l0_dir) / "stats.npz")
        t_l0 = {t: i for i, t in enumerate(l0["targets"].astype(str))}
        sel_true = [i for i, t in enumerate(kept_targets) if t in t_l0]
        if sel_true:
            true_rows = np.array([t_l0[kept_targets[i]] for i in sel_true])
            lfc_true = l0["lfc"][true_rows].astype(np.float32)
            np.savez_compressed(
                OUT_ROOT / f"{ctx}.truth.npz",
                genes=l0["genes"].astype(str),
                targets=kept_targets[sel_true],
                lfc_true=lfc_true,
            )

        # shipped effect is alpha * lfc_hat * de_prob**1 (k206b). The alpha
        # comes from the store when available (fitted on that context's VISIBLE
        # targets, so it never sees a scored target) and defaults to 1.0 where
        # no such store amplitude exists. The exponent grid below is a dev
        # diagnostic only: it uses this ctx's held-out truth and is never shipped.
        def _med_r(mat: np.ndarray) -> float:
            cs = []
            for k, ti in enumerate(sel_true):
                p, tru = mat[k], lfc_true[ti]
                m = np.isfinite(p) & np.isfinite(tru)
                if m.sum() > 10 and p[m].std() > 0 and tru[m].std() > 0:
                    cs.append(float(np.corrcoef(p[m], tru[m])[0, 1]))
            return float(np.median(cs)) if cs else float("nan")

        grid_exponent, best_r, dp_clip = 1.0, -np.inf, np.clip(de_prob, 0.0, 1.0)
        dp_f = np.where(np.isfinite(dp_clip), dp_clip, 0.0).astype(np.float32)
        if sel_true:
            for a in (0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0):
                r = _med_r(lfc_hat_sel * dp_f**a)
                if r > best_r:
                    best_r, grid_exponent = r, a
        if store_alpha is not None:
            alpha = store_alpha
            alpha_source = "store (visible-target fit, k206b)"
        else:
            # No visible-target amplitude exists for this context. Do not ship
            # the contaminated held-out grid exponent; amplitude 1.0 keeps the
            # k206b interface honest, and the grid remains a diagnostic below.
            alpha = 1.0
            alpha_source = "default amplitude 1.0 (no visible-target store fit)"
        # alpha is always a scalar amplitude; the de_prob exponent is fixed at 1.
        delta = (alpha * lfc_hat_sel * dp_f).astype(np.float32)

        np.savez_compressed(
            OUT_ROOT / f"{ctx}.npz",
            genes=genes,
            targets=kept_targets,
            lfc_hat=lfc_hat_sel.astype(np.float32),
            lfc_cal=lfc_cal.astype(np.float32),
            de_prob=de_prob.astype(np.float32),
            delta=delta.astype(np.float32),
            alpha=np.float32(alpha),
            alpha_semantics="scalar_amplitude",
            de_prob_exponent=np.float32(1.0),
        )

        cors_hat, cors_cal, cors_blend, ov50 = [], [], [], []
        for k, ti in enumerate(sel_true):
            for arr, out in ((lfc_hat_sel, cors_hat), (lfc_cal, cors_cal), (delta, cors_blend)):
                pred, tru = arr[k], lfc_true[ti]
                m = np.isfinite(pred) & np.isfinite(tru)
                if m.sum() > 10 and pred[m].std() > 0 and tru[m].std() > 0:
                    out.append(float(np.corrcoef(pred[m], tru[m])[0, 1]))
            pred, tru = delta[k], lfc_true[ti]
            pm = np.isfinite(pred) & np.isfinite(de_prob[k])
            w = np.where(pm, np.abs(pred) * de_prob[k], -np.inf)
            tp50 = set(genes[np.argsort(-w)[:50]][np.isfinite(w[np.argsort(-w)[:50]])])
            tm = np.isfinite(tru)
            tt50 = set(genes[np.argsort(-np.where(tm, np.abs(tru), -np.inf))[:50]])
            if tp50 and tt50:
                ov50.append(len(tp50 & tt50) / 50.0)
        report[ctx] = {
            "held": len(held),
            "in_l1": int(have_l1),
            "l1_run": l1_path.name,
            "l2": l2_used,
            "alpha": float(alpha),
            "alpha_semantics": "scalar_amplitude",
            "de_prob_exponent": 1.0,
            "alpha_source": alpha_source,
            "dev_de_prob_exponent_grid_best": float(grid_exponent),
            "dev_de_prob_exponent_grid_best_r": float(best_r) if np.isfinite(best_r) else None,
            "truth_rows": int(len(sel_true)),
            "dev_pearson_median": float(np.median(cors_blend)) if cors_blend else None,
            "dev_pearson_hat": float(np.median(cors_hat)) if cors_hat else None,
            "dev_pearson_cal": float(np.median(cors_cal)) if cors_cal else None,
            "dev_de_top50_overlap": float(np.mean(ov50)) if ov50 else None,
        }
        print(json.dumps({ctx: report[ctx]}), flush=True)
    # ---- norman19_combo: singles + combos axis, plus per-partner
    # interaction-residual means (predict.py _norman_delta consumes).
    print("[norman] loading store...", flush=True)
    nrm = Path("/kytos-vol/bmb-norman") / norman_run
    npz = np.load(nrm / "stats.npz")
    genes = npz["genes"].astype(str)
    targets = npz["targets"].astype(str)
    lfc = npz["lfc"]
    t_idx = {t: i for i, t in enumerate(targets)}
    res_a, res_b = {}, {}
    for t in targets:
        p = _combo_parts(t)
        if p and p[0] in t_idx and p[1] in t_idx:
            r = lfc[t_idx[t]] - lfc[t_idx[p[0]]] - lfc[t_idx[p[1]]]
            res_a.setdefault(p[0], []).append(r)
            res_b.setdefault(p[1], []).append(r)
    int_res = {}
    for d in (res_a, res_b):
        for k, v in d.items():
            int_res[k] = np.nanmean(np.stack(v), axis=0).astype(np.float32)
    np.savez_compressed(
        OUT_ROOT / "norman.npz",
        genes=genes,
        targets=targets,
        lfc_cal=lfc.astype(np.float32),
        de_prob=np.where(
            np.isfinite(npz["z"].astype(np.float32)), np.abs(npz["z"].astype(np.float32)), np.nan
        ),
        int_res_genes=np.array(sorted(int_res), dtype=str),
        int_res=np.stack([int_res[g] for g in sorted(int_res)]).astype(np.float32),
    )
    report["norman"] = {"targets": len(targets), "store": norman_run}
    vol.commit()
    return report


def _combo_parts(lab):
    for sep in ("_", "+"):
        if sep in lab:
            p = [x for x in lab.split(sep) if x]
            if len(p) == 2:
                return p
    return None


@app.local_entrypoint()
def main(date: str = "20261123", l2_run: str = "", norman_run: str = "combo-20261123") -> None:
    fc = build.spawn(date, l2_run, norman_run)
    print(json.dumps(fc.get(), indent=2))
