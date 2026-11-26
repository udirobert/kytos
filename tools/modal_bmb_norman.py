"""BMB norman19_combo — combo-aware harvest + self-seeded predictor eval.

The k202 harvester drops combinatorial labels ('PPP2R1A_MAT2A') from the
target axis because L1 pools per single gene. BioModelBench's
norman19_combo dataset scores held-out gene *pairs*, so we re-harvest
Norman with combos on the target axis, then eval the standard baselines
on a self-seeded holdout (BMB's real split is operator-seeded; swap it in
when the bundle lands):

  additive:    d_pred(A,B) = d_A + d_B
  +interaction: additive + mean residual of train combos sharing each part
                (Norman et al. "epistasis" flavor), shrunk by ridge.

Run:
  modal run tools/modal_bmb_norman.py            # harvest + eval
  modal run tools/modal_bmb_norman.py --eval-only
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import modal

LOCAL_ROOT = Path(__file__).resolve().parents[1]
REMOTE_ROOT = Path("/root/kytos")
VOLUME_ROOT = Path("/kytos-vol")
OUT_ROOT = VOLUME_ROOT / "bmb-norman"
PANEL_GENES = REMOTE_ROOT / "data/vcc2026/gene_names.csv"
ROW_CHUNK = 20_000
PSEUDO_BATCHES = 8
URL = "https://zenodo.org/records/10044268/files/NormanWeissman2019_filtered.h5ad?download=1"

image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install(
        "numpy==2.2.6",
        "scipy==1.15.3",
        "pandas==2.2.3",
        "h5py==3.13.0",
        "anndata==0.11.4",
        "requests==2.32.4",
    )
    .add_local_file(
        LOCAL_ROOT / "tools/consensus_deltas.py",
        str(REMOTE_ROOT / "tools/consensus_deltas.py"),
        copy=True,
    )
    .add_local_file(
        LOCAL_ROOT / "tools/evidence_l0.py",
        str(REMOTE_ROOT / "tools/evidence_l0.py"),
        copy=True,
    )
    .add_local_file(
        LOCAL_ROOT / "data/raw/vcc2026/gene_names.csv",
        str(PANEL_GENES),
        copy=True,
    )
)

app = modal.App("kytos-bmb-norman", image=image)
volume = modal.Volume.from_name("kytos-vcc", create_if_missing=True)


def _split_label(lab: str) -> tuple[str, ...] | None:
    for sep in ("_", "+"):
        if sep in lab:
            parts = tuple(p for p in lab.split(sep) if p)
            if len(parts) == 2:
                return parts
    return None


@app.function(
    cpu=(4.0, 4.0),
    memory=(32768, 32768),
    timeout=14400,
    volumes={"/kytos-vol": volume},
    ephemeral_disk=524288,
    retries=modal.Retries(max_retries=2, backoff_coefficient=1.0),
)
def harvest(run_id: str = "combo-20261123") -> dict:
    import time

    import anndata as ad
    import numpy as np
    import pandas as pd
    import requests
    from scipy import sparse

    sys.path.insert(0, str(REMOTE_ROOT / "tools"))
    import consensus_deltas as cd
    import evidence_l0 as l0

    out = OUT_ROOT / run_id
    if (out / "stats.npz").exists():
        return {"status": "exists", "out": str(out)}

    local = Path("/tmp/norman.h5ad")
    if not local.exists():
        with requests.get(URL, stream=True, timeout=1800) as r:
            r.raise_for_status()
            with local.open("wb") as fh:
                for chunk in r.iter_content(1 << 22):
                    fh.write(chunk)

    panel_genes = pd.read_csv(PANEL_GENES).iloc[:, 0].astype(str).tolist()
    panel_set = set(panel_genes)
    n_genes = len(panel_genes)

    adata = ad.read_h5ad(local, backed="r")
    try:
        obs = adata.obs
        src_genes, gene_axis = l0.pick_gene_axis(adata)
        is_ctrl = obs["perturbation"].astype(str).str.lower().eq("control").to_numpy()
        lab_col = "target" if "target" in obs.columns else "perturbation"
        labels = obs[lab_col].astype(str).to_numpy()
        all_labels = set(labels[~is_ctrl])
        singles = {t for t in all_labels if t in panel_set}
        combos = {
            t
            for t in all_labels - singles
            if (p := _split_label(t)) is not None and all(x in panel_set for x in p)
        }
        targets = sorted(singles | combos)
        t_pos = {t: i for i, t in enumerate(targets)}
        n_targets = len(targets)
        print(
            f"norman-combo: {len(singles)} singles + {len(combos)} combos "
            f"({len(all_labels) - n_targets} dropped labels)",
            flush=True,
        )

        positions, missing = cd.map_gene_axis(list(src_genes), panel_genes)
        keep_mask = positions >= 0
        pos_keep = positions[keep_mask]
        n_src = len(src_genes)
        S_sel = sparse.csr_matrix(
            (np.ones(len(pos_keep)), (pos_keep, np.flatnonzero(keep_mask))),
            shape=(n_src, n_genes),
        )
        k_kept = int(keep_mask.sum())

        bucket = np.full(len(labels), -1, dtype=np.int64)
        bucket[is_ctrl] = n_targets
        lab_pos = np.array([t_pos.get(x, -1) for x in labels], dtype=np.int64)
        bucket[~is_ctrl & (lab_pos >= 0)] = lab_pos[~is_ctrl & (lab_pos >= 0)]

        batch_col, batches = l0.pick_batch_column(obs, forced=None)
        if batch_col is None:
            names = adata.obs_names.astype(str).to_numpy()
            batches = (pd.util.hash_array(names) % PSEUDO_BATCHES).astype(np.int64)
            batch_col = f"pseudobatch{PSEUDO_BATCHES}-barcode-hash"
        n_batches = int(batches.max()) + 1

        sums = np.zeros((n_targets + 1, n_batches, k_kept))
        cnts = np.zeros((n_targets + 1, n_batches), dtype=np.int64)
        flat = sums.reshape((n_targets + 1) * n_batches, k_kept)
        X = adata.X
        n_obs = adata.n_obs
        t0 = time.time()
        for r0 in range(0, n_obs, ROW_CHUNK):
            r1 = min(r0 + ROW_CHUNK, n_obs)
            b_c = bucket[r0:r1]
            g_c = batches[r0:r1]
            keep_c = b_c >= 0
            if not keep_c.any():
                continue
            xb = X[r0:r1]
            xp = (
                (xb @ S_sel).toarray()[:, keep_mask]
                if sparse.issparse(xb)
                else np.asarray(xb)[:, pos_keep]
            )
            xp = np.log1p(np.clip(np.asarray(xp), 0, None))
            np.add.at(flat, b_c[keep_c] * n_batches + g_c[keep_c], xp[keep_c])
            np.add.at(cnts, (b_c[keep_c], g_c[keep_c]), 1)
        print(f"accumulated {n_obs} cells in {time.time() - t0:.0f}s", flush=True)
    finally:
        adata.file.close()

    mean_full, se, p, z, n_full, covered = l0.group_delta_welch(
        sums, cnts, sums[n_targets], cnts[n_targets], n_targets, n_genes, keep_mask
    )
    lfc = mean_full
    kd_eff = l0.kd_eff_from_self(targets, panel_genes, lfc)
    manifest = {
        "dataset_id": "norman19-combo",
        "run_id": run_id,
        "lfc_kind": "log1p-sc",
        "se_kind": f"welch-per-{batch_col}",
        "estimation": (
            "per-(target,sample) group-mean deltas vs same-sample controls; one-sample Welch t"
        ),
        "sample_unit": batch_col,
        "n_batches": int(n_batches),
        "assay": "sc-oe",
        "context": "k562",
        "pert_col": lab_col,
        "control_col": "perturbation",
        "control_label": "control",
        "gene_axis": gene_axis,
        "unmapped_panel_genes": len(missing),
        "dataset_url": URL,
        "access": "open",
        "citation": "Norman et al. 2019 (scPerturb harmonized)",
        "license": "public (zenodo scPerturb)",
        "note": (
            "combo-aware target axis for BioModelBench norman19_combo: "
            f"{len(singles)} singles + {len(combos)} 'A_B' pair labels; "
            "OE assay — never pool into KD consensus; consumed by the "
            "norman19_combo predictor only"
        ),
        "created": l0.utc_now(),
    }
    res = l0.emit_store(out, panel_genes, targets, covered, lfc, se, p, z, n_full, kd_eff, manifest)
    volume.commit()
    return res


@app.function(volumes={"/kytos-vol": volume}, timeout=1800)
def seeded_eval(run_id: str = "combo-20261123", holdout_frac: float = 0.25, seed: int = 7) -> dict:
    """Self-seeded split: hold out a fraction of combos, score additive
    and additive+interaction predictors vs measured deltas."""
    import numpy as np

    npz = np.load(OUT_ROOT / run_id / "stats.npz")
    targets = npz["targets"].astype(str)
    lfc = npz["lfc"]
    covered = npz["covered"].astype(bool)

    t_idx = {t: i for i, t in enumerate(targets)}
    combos = [t for t in targets if _split_label(t) and covered[t_idx[t]].any()]
    rng = np.random.default_rng(seed)
    perm = rng.permutation(len(combos))
    n_hold = max(1, int(len(combos) * holdout_frac))
    held = {combos[i] for i in perm[:n_hold]}
    train = [c for c in combos if c not in held]

    # measured combo deltas restricted to finite genes
    def row(t):
        return lfc[t_idx[t]]

    # interaction residuals from train: R(A,B) = d_AB - d_A - d_B,
    # predicted per combo as the mean residual over train combos sharing
    # each partner, shrunk toward 0.
    res_a: dict[str, list] = {}
    res_b: dict[str, list] = {}
    for c in train:
        a, b = _split_label(c)
        if a in t_idx and b in t_idx:
            r = row(c) - row(a) - row(b)
            res_a.setdefault(a, []).append(r)
            res_b.setdefault(b, []).append(r)

    def predict(c, use_int):
        a, b = _split_label(c)
        if a not in t_idx or b not in t_idx:
            return None
        pred = np.nan_to_num(row(a)) + np.nan_to_num(row(b))
        if use_int:
            rs = [np.nanmean(x, axis=0) for x in (res_a.get(a), res_b.get(b)) if x]
            if rs:
                pred = pred + 0.5 * np.nan_to_num(np.mean(rs, axis=0))
        return pred

    def corr_rows(pred, true):
        m = np.isfinite(pred) & np.isfinite(true)
        if m.sum() < 10 or pred[m].std() == 0 or true[m].std() == 0:
            return np.nan
        return float(np.corrcoef(pred[m], true[m])[0, 1])

    out = {"n_combos": len(combos), "held_out": len(held), "seed": seed}
    for name, use_int in [("additive", False), ("add+interaction", True)]:
        cors, maes = [], []
        for c in held:
            pred = predict(c, use_int)
            if pred is None:
                continue
            true = row(c)
            cors.append(corr_rows(pred, true))
            m = np.isfinite(pred) & np.isfinite(true)
            maes.append(float(np.abs(pred[m] - true[m]).mean()) if m.any() else np.nan)
        out[name] = {
            "pearson_median": float(np.nanmedian(cors)),
            "pearson_mean": float(np.nanmean(cors)),
            "mae_mean": float(np.nanmean(maes)),
            "n_scored": int(np.isfinite(cors).sum()),
        }
    print(json.dumps(out, indent=2))
    return out


@app.function(
    cpu=(4.0, 4.0),
    memory=(16384, 16384),
    timeout=3600,
    volumes={"/kytos-vol": volume},
)
def lpo_eval(
    run_id: str = "combo-20261123",
    holdout_frac: float = 0.25,
    n_seeds: int = 5,
    seed0: int = 7,
) -> dict:
    """k208 — leave-partner-out eval: no training combo shares a partner with
    any test combo, so the interaction term has no residual evidence to read.

    Three predictions per test combo:
      additive        d_A + d_B (split-independent)
      interaction_lpo residuals from the partner-disjoint training set
      interaction_leaky residuals from all non-test combos (the k-claim)
    """
    import numpy as np

    npz = np.load(OUT_ROOT / run_id / "stats.npz")
    targets = npz["targets"].astype(str)
    lfc = npz["lfc"]
    covered = npz["covered"].astype(bool)
    t_idx = {t: i for i, t in enumerate(targets)}

    def parts(lab):
        return _split_label(lab)

    # every combo must have both partners measured as singles, else `additive`
    # is undefined and the comparison is not about the split
    combos = [
        t
        for t in targets
        if parts(t) and covered[t_idx[t]].any() and all(x in t_idx for x in parts(t))
    ]

    def row(t):
        return np.nan_to_num(lfc[t_idx[t]])

    def build_res(train):
        res_a, res_b = {}, {}
        for c in train:
            a, b = parts(c)
            r = row(c) - row(a) - row(b)
            res_a.setdefault(a, []).append(r)
            res_b.setdefault(b, []).append(r)
        return res_a, res_b

    def predict(c, res=None):
        a, b = parts(c)
        pred = row(a) + row(b)
        if res is not None:
            rs = [np.nanmean(x, axis=0) for x in (res[0].get(a), res[1].get(b)) if x]
            if rs:
                pred = pred + 0.5 * np.mean(rs, axis=0)
        return pred

    def corr(pred, true):
        m = np.isfinite(pred) & np.isfinite(true)
        if m.sum() < 10 or pred[m].std() == 0 or true[m].std() == 0:
            return np.nan
        return float(np.corrcoef(pred[m], true[m])[0, 1])

    per_seed = []
    for s in range(n_seeds):
        rng = np.random.default_rng(seed0 + s)
        order = [combos[i] for i in rng.permutation(len(combos))]
        n_test = max(1, int(len(combos) * holdout_frac))
        test, reserved = [], set()
        for c in order:
            if len(test) >= n_test:
                break
            test.append(c)
            reserved.update(parts(c))
        test_set = set(test)
        train_lpo = [c for c in combos if c not in test_set and not set(parts(c)) & reserved]
        train_leaky = [c for c in combos if c not in test_set]

        res_lpo = build_res(train_lpo)
        res_leaky = build_res(train_leaky)

        # null arms: is an r of ~0.94 actually discriminative, or is every
        # prediction dominated by the response that all perturbations share?
        if train_leaky:
            mean_train = np.mean([row(x) for x in train_leaky], axis=0)
        else:
            mean_train = np.zeros(lfc.shape[1])
        single_genes = [g for g in t_idx if not parts(g)]

        add, lpo, leaky, nullmean, nullshuf, onlya, maxdiff = [], [], [], [], [], [], 0.0
        for c in test:
            true = row(c)
            a, b = parts(c)
            p_add = predict(c, None)
            p_lpo = predict(c, res_lpo)
            p_leak = predict(c, res_leaky)
            maxdiff = max(maxdiff, float(np.max(np.abs(p_lpo - p_add))))
            add.append(corr(p_add, true))
            lpo.append(corr(p_lpo, true))
            leaky.append(corr(p_leak, true))
            nullmean.append(corr(mean_train, true))
            # a random partner instead of the real second gene
            other = single_genes[int(rng.integers(len(single_genes)))]
            nullshuf.append(corr(row(a) + row(other), true))
            onlya.append(corr(row(a), true))

        # P1's control: the same number under a plain random holdout, where
        # partners recur in training
        rt_order = [combos[i] for i in rng.permutation(len(combos))]
        rand_test = rt_order[: len(test)]
        rand_add = [corr(predict(c, None), row(c)) for c in rand_test]

        per_seed.append(
            {
                "seed": seed0 + s,
                "n_combos": len(combos),
                "n_test": len(test),
                "additive_random_holdout_median": float(np.nanmedian(rand_add)),
                "n_train_lpo": len(train_lpo),
                "n_train_leaky": len(train_leaky),
                "train_retained_frac": round(len(train_lpo) / max(1, len(train_leaky)), 4),
                "n_reserved_genes": len(reserved),
                "additive_median": float(np.nanmedian(add)),
                "interaction_lpo_median": float(np.nanmedian(lpo)),
                "interaction_leaky_median": float(np.nanmedian(leaky)),
                "leaky_gain_over_additive": float(np.nanmedian(leaky) - np.nanmedian(add)),
                "mean_delta_null_median": float(np.nanmedian(nullmean)),
                "shuffled_partner_null_median": float(np.nanmedian(nullshuf)),
                "single_partner_only_median": float(np.nanmedian(onlya)),
                "max_abs_pred_diff_lpo_vs_additive": maxdiff,
                "n_scored": int(np.isfinite(add).sum()),
            }
        )

    def agg(key):
        v = [x[key] for x in per_seed if np.isfinite(x[key])]
        return {"median": float(np.median(v)), "min": float(np.min(v)), "max": float(np.max(v))}

    out = {
        "status": "ok",
        "run_id": run_id,
        "holdout_frac": holdout_frac,
        "design": "leave-partner-out: test combos' partners excluded from all training combos",
        "per_seed": per_seed,
        "additive": agg("additive_median"),
        "interaction_lpo": agg("interaction_lpo_median"),
        "interaction_leaky": agg("interaction_leaky_median"),
        "leaky_gain_over_additive": agg("leaky_gain_over_additive"),
        "additive_random_holdout": agg("additive_random_holdout_median"),
        "mean_delta_null": agg("mean_delta_null_median"),
        "shuffled_partner_null": agg("shuffled_partner_null_median"),
        "single_partner_only": agg("single_partner_only_median"),
        "max_abs_pred_diff_lpo_vs_additive": max(
            x["max_abs_pred_diff_lpo_vs_additive"] for x in per_seed
        ),
        "train_retained_frac": agg("train_retained_frac"),
    }
    path = OUT_ROOT / run_id / "lpo_eval.json"
    path.write_text(json.dumps(out, indent=2, default=str))
    volume.commit()
    print(json.dumps({k: v for k, v in out.items() if k != "per_seed"}, indent=2, default=str))
    return out


@app.local_entrypoint()
def main(run_id: str = "combo-20261123", eval_only: bool = False, stage: str = "all") -> None:
    if stage == "lpo":
        print(json.dumps(lpo_eval.remote(run_id), indent=2, default=str))
        return
    if not eval_only:
        print(json.dumps(harvest.remote(run_id), indent=2))
    print(json.dumps(seeded_eval.remote(run_id), indent=2))
