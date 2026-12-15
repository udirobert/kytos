"""Modal job: visible-target scoring harness for the BMB bundle.

Estimates the perturbation_suite metrics on LEGAL data only: a self-seeded
set of ~150 "dev-visible" targets per context — targets that are NOT in the
context's exclusion file and have same-context coverage in an L0 store, so
their measured deltas are bona fide training data. Predictions come from a
dev-masked L1 build (bmbdev-<ctx>-*) that drops those picks' same-context
rows alongside the real held-outs, so each pick is scored in the same regime
as a real held-out.

Metrics (delta-space proxies for the cell-eval DES/PDS/MAE headline):
  pearson   — per-target corr(pred_delta, measured_delta)
  des@50    — |top-50 predicted |delta| ∩ true |z|>=1.96| / 50 (precision)
  pds       — percentile rank of the right target's measured delta when all
              dev targets' deltas are ranked by L1 distance to the prediction
  mae       — mean |pred - measured| over truth-covered genes

Truth = fixed-effect inverse-variance pool of each pick's lfc (and mean z)
across the ctx-matching L0 stores that cover it.

Arms scored: `lfc_hat` (raw consensus) and `delta`
(`alpha_ctx * lfc_hat * de_prob`, the shipped k206b effect with exponent fixed
at 1) — de_prob comes from the masked L2 store; k562 caveat:
dev picks' L2 labels were not dropped, a small optimistic bias on the
delta arm for that ctx only.

Flow:
  modal run tools/modal_bmb_visible_eval.py -- --pick          # step 1
  modal run -d tools/modal_k204_meta.py --bmbdev all --date 20261124  # step 2
  modal run tools/modal_bmb_visible_eval.py -- --score 20261124       # step 3
"""

from __future__ import annotations

import json
from pathlib import Path

import modal

image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install("numpy==2.2.6", "pandas==2.2.3", "scipy==1.15.3")
    .add_local_dir(
        str(Path(__file__).resolve().parent.parent / "data" / "exclusions" / "bmb"),
        "/root/excl",
    )
)

app = modal.App("kytos-bmb-visible-eval", image=image)
vol = modal.Volume.from_name("kytos-vcc", create_if_missing=True)

EVIDENCE_ROOT = Path("/kytos-vol/k201-evidence")
L1_ROOT = Path("/kytos-vol/k204-meta")
L2_ROOT = Path("/kytos-vol/k205-deset")
EV = Path("/kytos-vol/bmb-bundle/evidence")
OUT = Path("/kytos-vol/bmb-visible-eval")

CTXS = ["k562", "rpe1", "jurkat", "hepg2", "h1"]
CTX_EXCL = {
    "k562": "state_test_k562.txt",
    "rpe1": "state_test_rpe1.txt",
    "jurkat": "state_test_jurkat.txt",
    "hepg2": "state_test_hepg2.txt",
    "h1": "vcc2025_validation.txt",
}
N_PICK = 150
SEED = 42
MIN_Z_FRAC = 0.3  # pick requires a measured z on >=30% of genes in >=1 store


_EXCLUDE_ASSAY_TOKENS = {"oe", "crispa", "crispra", "activation", "overexpression"}


def _ctx_stores(ctx: str) -> list[dict]:
    """Ctx-matching KD stores — same assay filter meta() applies (activation
    arms are excluded from the knockdown consensus, so their measured deltas
    are not the right truth for it either)."""
    import re

    out = []
    for ds_dir in sorted(EVIDENCE_ROOT.iterdir()):
        if not ds_dir.is_dir():
            continue
        for run_dir in sorted(ds_dir.iterdir()):
            man_p = run_dir / "manifest.json"
            if not man_p.exists() or not (run_dir / "stats.npz").exists():
                continue
            man = json.loads(man_p.read_text())
            assay = str(man.get("assay", "")).lower()
            toks = set(re.split(r"[-_ ]+", assay))
            if toks & _EXCLUDE_ASSAY_TOKENS or "overexpress" in assay or "activation" in assay:
                continue
            if ctx in str(man.get("context", "")).lower():
                man["_dataset"] = ds_dir.name
                out.append({"dir": run_dir, "manifest": man})
    return out


def _excl(ctx: str) -> set:
    p = Path("/root/excl") / CTX_EXCL[ctx]
    return {ln.strip() for ln in p.read_text().splitlines() if ln.strip()}


@app.function(volumes={"/kytos-vol": vol}, memory=32768, timeout=1800)
def pick_dev() -> dict:
    import numpy as np

    rng = np.random.default_rng(SEED)
    OUT.mkdir(parents=True, exist_ok=True)
    summary = {}
    for ctx in CTXS:
        stores = _ctx_stores(ctx)
        excl = _excl(ctx)
        pool: dict[str, float] = {}
        for e in stores:
            z = np.load(e["dir"] / "stats.npz")
            tgts = z["targets"].astype(str)
            cov = z["covered"].astype(bool)
            zfrac = np.isfinite(z["z"].astype(np.float32)).mean(axis=1)
            for t, c, f in zip(tgts, cov, zfrac):
                if c and t not in excl and f >= MIN_Z_FRAC:
                    pool[t] = max(pool.get(t, 0.0), float(f))
        picks = sorted(rng.choice(sorted(pool), min(N_PICK, len(pool)), replace=False))
        (OUT / f"devpicks_{ctx}.txt").write_text("\n".join(picks) + "\n")
        summary[ctx] = {
            "pool": len(pool),
            "picked": len(picks),
            "stores": [e["manifest"]["_dataset"] for e in stores],
        }
        print(
            f"[{ctx}] pool={len(pool)} picked={len(picks)} "
            f"stores={[e['manifest']['_dataset'] for e in stores]}"
        )
    vol.commit()
    (OUT / "devpicks_manifest.json").write_text(json.dumps(summary, indent=1))
    vol.commit()
    return summary


@app.function(volumes={"/kytos-vol": vol}, memory=32768, timeout=3600)
def score_dev(ctx: str, l1_run: str) -> dict:
    import numpy as np

    picks = [
        ln.strip() for ln in (OUT / f"devpicks_{ctx}.txt").read_text().splitlines() if ln.strip()
    ]

    # ---- truth: FE-IV pool of ctx-matching L0 lfc + mean z ----
    l1 = np.load(L1_ROOT / l1_run / "stats.npz")
    genes = l1["genes"].astype(str)
    G = len(genes)
    wl = np.zeros((len(picks), G), dtype=np.float64)
    wsum = np.zeros((len(picks), G), dtype=np.float64)
    zsum = np.zeros((len(picks), G), dtype=np.float64)
    zcnt = np.zeros((len(picks), G), dtype=np.float64)
    pset = {t: i for i, t in enumerate(picks)}
    n_tstores = np.zeros(len(picks), dtype=np.int16)
    kind_of = {}
    for e in _ctx_stores(ctx):
        kind = str(e["manifest"].get("lfc_kind", ""))
        if kind.startswith("norm-mean-diff"):
            continue  # bulk units must not mix into the sc-lfc truth vector
        z = np.load(e["dir"] / "stats.npz")
        tgts = z["targets"].astype(str)
        cov = z["covered"].astype(bool)
        lfc = z["lfc"].astype(np.float64)  # materialized once per store
        se = np.nan_to_num(z["se"].astype(np.float64), nan=np.inf)
        zz = z["z"].astype(np.float64)
        for i, t in enumerate(tgts):
            pi = pset.get(t)
            if pi is None or not cov[i]:
                continue
            kind_of.setdefault(pi, set()).add(kind)
            w = np.where(np.isfinite(lfc[i]) & (se[i] > 0), 1.0 / np.maximum(se[i], 1e-3) ** 2, 0.0)
            wl[pi] += w * np.nan_to_num(lfc[i])
            wsum[pi] += w
            fin = np.isfinite(zz[i])
            zsum[pi] += np.where(fin, zz[i], 0.0)
            zcnt[pi] += fin
            n_tstores[pi] += 1
    tlfc = np.where(wsum > 0, wl / np.maximum(wsum, 1e-12), np.nan)
    tz = np.where(zcnt > 0, zsum / np.maximum(zcnt, 1), np.nan)
    okp = np.array(
        [(n_tstores[i] > 0) and (pi in kind_of) for i, pi in enumerate(range(len(picks)))]
    )
    picks_kept = [p for p, ok in zip(picks, okp) if ok]
    tlfc = tlfc[okp]
    tz = tz[okp]
    print(f"[{ctx}] {len(picks_kept)}/{len(picks)} picks have truth")

    # ---- predictions from the dev-masked L1 ----
    tidx = {str(t): i for i, t in enumerate(l1["targets"])}
    lfc_all = l1["lfc_hat"]  # hoist: npz access re-decompresses per row
    plfc = np.full((len(picks_kept), G), np.nan, dtype=np.float64)
    for i, t in enumerate(picks_kept):
        if t in tidx:
            plfc[i] = np.nan_to_num(lfc_all[tidx[t]])

    de = None
    l2p = L2_ROOT / f"bmb-{ctx}-20261123" / "stats.npz"
    if l2p.exists():
        l2 = np.load(l2p)
        if "de_prob" in l2.files:
            l2idx = {str(t): i for i, t in enumerate(l2["targets"])}
            dep_all = l2["de_prob"]  # hoist: npz access re-decompresses per row
            de = np.zeros((len(picks_kept), G), dtype=np.float64)
            nloaded = 0
            for i, t in enumerate(picks_kept):
                if t in l2idx:
                    de[i] = np.nan_to_num(dep_all[l2idx[t]])
                    nloaded += 1
            if nloaded == 0:
                de = None
        alpha = float(np.load(EV / f"{ctx}.npz")["alpha"]) if (EV / f"{ctx}.npz").exists() else 1.0
        print(f"[{ctx}] l2 de_prob loaded, alpha={alpha:.3f}")
    else:
        alpha = 1.0

    arms = {"lfc_hat": plfc}
    if de is not None:
        # k206b: alpha is a scalar amplitude, not a de_prob exponent.
        arms["delta"] = alpha * plfc * np.clip(de, 0, 1)

    # ---- metrics ----
    covered = np.isfinite(tlfc)
    res = {"ctx": ctx, "n_picks": len(picks_kept), "arms": {}}
    T = np.nan_to_num(tlfc)  # (n, G) measured deltas
    sig = np.abs(np.nan_to_num(tz)) >= 1.96  # true DE calls
    for name, P in arms.items():
        pear, des50, mae = [], [], []
        for i in range(len(picks_kept)):
            m = covered[i] & np.isfinite(P[i])
            if m.sum() < 100:
                continue
            a = P[i][m] - P[i][m].mean()
            b = T[i][m] - T[i][m].mean()
            d = np.sqrt((a * a).sum() * (b * b).sum())
            if d > 0:
                pear.append(float((a * b).sum() / d))
            top = np.argsort(-np.abs(P[i]))[:50]
            des50.append(float(sig[i][top].sum()) / 50.0)
            mae.append(float(np.abs(P[i][m] - T[i][m]).mean()))
        effect_norm = np.sqrt((T**2).sum(axis=1))
        # PDS: rank true target by L1 distance over the dev cohort
        pds = []
        for i in range(len(picks_kept)):
            m = covered[i]
            dists = np.abs(T[:, m] - P[i][m]).sum(axis=1)
            order = np.argsort(dists)
            rank = int((order == i).argmax())
            pds.append(1.0 - rank / max(len(picks_kept) - 1, 1))
        res["arms"][name] = {
            "pearson_med": float(np.median(pear)) if pear else None,
            "des50_mean": float(np.mean(des50)) if des50 else None,
            "pds_mean": float(np.mean(pds)) if pds else None,
            "mae_med": float(np.median(mae)) if mae else None,
        }
        # strong-effect half stratification (BMB held-outs are curated
        # strong targets; random visible picks are mostly weak/null).
        # pear rows parallel to picks order only if none skipped — recompute
        # per-target for correct alignment:
        recs = []
        nsig = (sig).sum(axis=1)  # truth significant-gene count per pick
        pnorm = np.sqrt((P**2).sum(axis=1))
        for i in range(len(picks_kept)):
            m = covered[i] & np.isfinite(P[i])
            if m.sum() < 100:
                continue
            a = P[i][m] - P[i][m].mean()
            b = T[i][m] - T[i][m].mean()
            d = np.sqrt((a * a).sum() * (b * b).sum())
            if d > 0:
                recs.append((float((a * b).sum() / d), float(effect_norm[i])))
                res.setdefault("per_target", {}).setdefault(name, []).append(
                    {
                        "target": picks_kept[i],
                        "pearson": float((a * b).sum() / d),
                        "truth_nsig": int(nsig[i]),
                        "pred_norm": float(pnorm[i]),
                        "truth_norm": float(effect_norm[i]),
                    }
                )
        # z-evidence stratification: pearson over picks with >=20 truly
        # significant genes (real effect, not noise-dominated nulls)
        pt = res.get("per_target", {}).get(name, [])
        if pt:
            zs = [r["pearson"] for r in pt if r["truth_nsig"] >= 20]
            zn = [r["pearson"] for r in pt if r["truth_nsig"] < 20]
            if zs:
                res["arms"][name]["pearson_med_zstrong"] = float(np.median(zs))
                res["arms"][name]["n_zstrong"] = len(zs)
            if zn:
                res["arms"][name]["pearson_med_null"] = float(np.median(zn))
                res["arms"][name]["n_null"] = len(zn)
        if len(recs) >= 20:
            rr = np.array([r[0] for r in recs])
            nn = np.array([r[1] for r in recs])
            strong = nn >= np.median(nn)
            res["arms"][name]["pearson_med_strong_half"] = float(np.median(rr[strong]))
            res["arms"][name]["pearson_med_weak_half"] = float(np.median(rr[~strong]))
        a = res["arms"][name]
        print(
            f"[{ctx}:{name}] pearson={a['pearson_med']} des50={a['des50_mean']} "
            f"pds={a['pds_mean']} mae={a['mae_med']}"
        )
    (OUT / f"results_{ctx}.json").write_text(json.dumps(res, indent=1))
    vol.commit()
    return res


@app.local_entrypoint()
def main(pick: bool = False, score: str = "") -> None:
    if pick:
        print(json.dumps(pick_dev.remote(), indent=2))
        return
    if score:
        calls = [score_dev.spawn(ctx, f"bmbdev-{ctx}-{score}") for ctx in CTXS]
        for fc in calls:
            print(json.dumps(fc.get(), indent=2))
