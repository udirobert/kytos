"""BMB bundle evidence builder — slice masked-L1 + L2 rows into per-ctx npz.

TODO(k206b): the shipped effect must become ``lfc_hat * de_prob`` with a
per-context alpha. k206 (experiments/k206-l3-swap/RESULTS.md) measured the
current L2 ``lfc_cal`` slice as 0.040-0.051 median Pearson *worse* than the
raw consensus, and the weighted consensus as 0.022-0.063 better than either.

For each BMB context, pulls the masked L1 store (bmb-<ctx>-<date>) and the
masked L2 store, extracts the held-out targets' lfc_cal/de_prob rows (plus
lfc_hat fallback), and writes final_model/evidence/<ctx>.npz consumed by
predict.py. Self-score: the unmasked L0 store's measured lfc for the same
targets is also emitted as evidence/<ctx>.truth.npz for local dev eval —
it's stripped before packaging the real bundle.

Run:
  modal run tools/bmb/build_evidence.py --date 20261123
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

        lfc_cal = lfc_hat[sel].copy()
        de_prob = np.where(np.isfinite(z_hat[sel]), np.abs(z_hat[sel]), np.nan)
        # per-ctx masked L2 (bmb-<ctx>-<date>) wins; l2_run fallback for a
        # shared store
        l2_path = L2_ROOT / f"bmb-{ctx}-{date}"
        if not (l2_path / "stats.npz").exists() and l2_run:
            l2_path = L2_ROOT / l2_run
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

        OUT_ROOT.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            OUT_ROOT / f"{ctx}.npz",
            genes=genes,
            targets=kept_targets,
            lfc_cal=lfc_cal.astype(np.float32),
            de_prob=de_prob.astype(np.float32),
        )

        # truth slice + inline dev score (predicted vs measured delta).
        # Units differ across stores (norm-mean-diff vs log1p-*) — Pearson
        # and top-k DE-rank overlap are still honest dev signals, though
        # NOT the cell-eval vcc_score.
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
        cors, ov50 = [], []
        for k, ti in enumerate(sel_true):
            pred, tru = lfc_cal[k], lfc_true[ti]
            m = np.isfinite(pred) & np.isfinite(tru)
            if m.sum() > 10 and pred[m].std() > 0 and tru[m].std() > 0:
                cors.append(float(np.corrcoef(pred[m], tru[m])[0, 1]))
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
            "l2": l2_run or "lfc_hat+z_hat fallback",
            "truth_rows": int(len(sel_true)),
            "dev_pearson_median": float(np.median(cors)) if cors else None,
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
