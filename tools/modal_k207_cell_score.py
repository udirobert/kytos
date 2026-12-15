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
    modal run tools/modal_k207_cell_score.py --stage prep --sample random
    modal run tools/modal_k207_cell_score.py --stage sweep --n-targets 150
    modal run tools/modal_k207_cell_score.py --stage prep --context rpe1
    modal run tools/modal_k207_cell_score.py --stage sweep --context rpe1 \
        --grid 25,50,100,200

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
import re
from pathlib import Path

import modal

APP_NAME = "kytos-k207-cell-score"
# P1 matrix donors: the four panel-side contexts plus two unrelated lines that act
# as negative controls (a donor that also transfers would say transfer is generic).
DONORS = ["k562", "rpe1", "jurkat", "hepg2", "hek293t", "hct116"]
OUT_ROOT = Path("/kytos-vol/k207-cell-score")
L1_ROOT = Path("/kytos-vol/k204-meta")
L2_ROOT = Path("/kytos-vol/k205-deset")
STORE_DATE = "20261124"
SOURCES = {
    # essential-screen raw single cell (~2 GB): 2,393 targets, the cheap path
    "essential": "https://zenodo.org/records/10044268/files/"
    "ReplogleWeissman2022_K562_essential.h5ad?download=1",
    # GWPS raw single cell: every target, but 65.8 GB — download once, subset,
    # then delete the raw copy
    "gwps": "https://ndownloader.figshare.com/files/35775507",
}
ZENODO = SOURCES["essential"].rsplit("files/", 1)[0] + "files/"
# per-context wiring: the L1 consensus store, the shipped L2 store, the STATE
# held-out list and the raw single-cell source. `alpha` is the k206b store
# constant — a *delta-space* fit, which k207b showed is ~2 orders too small in
# the count domain, so the sweeps not alpha set the operating amplitude.
CTX: dict[str, dict] = {
    "k562": {
        "l1": L1_ROOT / "bmb-k562-20261123",
        "l2": L2_ROOT / f"bmb-k562-{STORE_DATE}",
        "excl": "state_test_k562.txt",
        "url": SOURCES["essential"],
        "alpha": 0.04144575074315071,
    },
    "rpe1": {
        "l1": L1_ROOT / "bmb-rpe1-20261123",
        "l2": L2_ROOT / f"bmb-rpe1-{STORE_DATE}",
        "excl": "state_test_rpe1.txt",
        "url": ZENODO + "ReplogleWeissman2022_rpe1.h5ad?download=1",
        "alpha": 1.7452,
    },
    # jurkat/hepg2 come from the perturbation-labelled single-cell refs already
    # on the volume (X-Atlas style schema: gene_name + is_control). Their
    # count-domain amplitude is NOT known -- alpha here is the delta-space store
    # constant and must be swept (k207b/k207e showed alpha does not give it).
    "jurkat": {
        "l1": L1_ROOT / "bmb-jurkat-20261123",
        "l2": L2_ROOT / f"bmb-jurkat-{STORE_DATE}",
        "excl": "state_test_jurkat.txt",
        "raw_path": "/kytos-vol/refs/jurkat.h5ad",
        "pert_col": "gene_name",
        "control_col": "is_control",
        "alpha": 0.020529,
    },
    "hepg2": {
        "l1": L1_ROOT / "bmb-hepg2-20261123",
        "l2": L2_ROOT / f"bmb-hepg2-{STORE_DATE}",
        "excl": "state_test_hepg2.txt",
        "raw_path": "/kytos-vol/refs/hepg2.h5ad",
        "pert_col": "gene_name",
        "control_col": "is_control",
        "alpha": 0.023965,
    },
}
EXCL_LOCAL = Path(__file__).resolve().parent.parent / "data" / "exclusions" / "bmb"
EXCL_REMOTE = Path("/root/excl")
REPO = Path(__file__).resolve().parent.parent

N_TARGETS = 40
N_CELLS_PRED = 400
N_CONTROL = 500
N_CELLS_REAL_CAP = 400
SEED = 0
# k207c: the amplitude band the sweep identified, plus the dense reference.
# The scalar multiplies store units, which are NOT on a shared scale across
# contexts (delta-space alpha spans 0.041 -> 1.75), so a context that needs a
# different band must pass --grid rather than inherit this one.
GRID_FOCUS = [1.0, 2.0, 4.0, 8.0]
# k211: the amplitude is fixed at the calibrated point per context and only the
# two DE-side knobs move -- evidence exponent gamma and mass-preserving top-k.
DE_ARMS = [
    ("base", 1.0, 0),
    ("g2", 2.0, 0),
    ("g3", 3.0, 0),
    ("k500", 1.0, 500),
    ("k200", 1.0, 200),
    ("k50", 1.0, 50),
    ("g3k200", 3.0, 200),
    ("g3k50", 3.0, 50),
]
# k562 (k207b/c) and rpe1 (k207e) and jurkat (k218) are swept; hepg2 is still a
# placeholder. alpha is a delta-space constant and does not give the count
# amplitude, so every context needs its own grid.
DE_AMP = {"k562": 4.0, "rpe1": 1.0, "jurkat": 4.0, "hepg2": 1.0}
# k222 amendment A1 (2026-12-15): matrix cells use the dense schema-v2 operating
# point. This is deliberately separate from DE_AMP, which belongs to the older
# weighted sign/gate experiments and still needs its own fresh refit.
MATRIX_AMP = {"k562": 2.0, "rpe1": 2.0, "jurkat": 2.0, "hepg2": 2.0}
# The filed matrix is a fixed 150-target-per-row instrument. Other stages keep
# the smaller historical default for sweeps, but `matrix` must not silently run
# a 40-target pilot and get reported as the predeclared experiment.
MATRIX_N_TARGETS = 150
# P1 donors come from the L0 evidence layer, not from the pooled L1 stores: the
# four `bmb-<ctx>` stores differ only in a 1-9 target mask over the SAME 25-source
# pool (verified 2026-11-26), so they carry no context identity and cannot be
# used as a transfer matrix's source axis.
EVIDENCE_ROOT = Path("/kytos-vol/k201-evidence")
EXCLUDE_ASSAY_TOKENS = {"bulk", "bulk-rna", "array", "microarray", "l1000"}
EXCLUDE_ASSAY_SUBSTR = ("bulk-crnispri", "mixes-crispri")
# k212: leave the amplitude and the weight alone; only the *set of asserted
# genes* moves, gated on cross-source sign agreement.
# (name, agreement floor, top-k, min significant sources)
SIGN_ARMS = [
    ("base", 0.0, 0, 1),
    ("a75", 0.75, 0, 1),
    ("a90", 0.90, 0, 1),
    ("a90n2", 0.90, 0, 2),
    ("a90k300", 0.90, 300, 1),
    ("a90k150", 0.90, 150, 1),
]
CELL_EVAL2_PIN = "5e64833518a6603a0301cbe28185d49c30f4a986"
PRESET = "vcc2026"
# the preset resolves its control label itself; predictions must carry that exact
# string or validate_pair refuses the pair
CONTROL_LABEL = "non-targeting"
MAX_DOWNLOAD_GB = 80.0  # gwps raw is 65.8 GB; subset then delete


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
    # the effect recipe lives in the library so it can be golden-tested in CI;
    # the runner mounts the same file rather than keeping a second copy
    .add_local_file(str(REPO / "src" / "kytos" / "models" / "effect.py"), "/root/effect.py")
    .add_local_file(
        str(REPO / "src" / "kytos" / "models" / "donor_scaling.py"),
        "/root/donor_scaling.py",
    )
)

app = modal.App(APP_NAME, image=image)
vol = modal.Volume.from_name("kytos-vcc", create_if_missing=True)


@app.function(volumes={"/kytos-vol": vol}, timeout=7200, cpu=(8.0, 8.0), memory=(49152, 49152))
def prep(
    n_targets: int = N_TARGETS,
    n_control: int = N_CONTROL,
    source: str = "essential",
    sample: str = "random",
    context: str = "k562",
) -> dict:
    """Pull the raw single-cell file for `context` and cut it to what scoring needs."""
    import anndata as ad
    import numpy as np
    import pandas as pd
    import urllib.request

    rng = np.random.default_rng(SEED)
    spec = CTX[context]
    if "raw_path" in spec:
        url = spec["raw_path"]
    elif context == "k562":
        url = SOURCES[source]
    elif source != "essential":
        raise ValueError(f"source={source!r} is only wired for k562, not {context}")
    else:
        url = spec["url"]
    out = OUT_ROOT / "data"
    out.mkdir(parents=True, exist_ok=True)
    raw = out / f"{context}_{source}_raw.h5ad"

    if url.startswith("/"):
        # already on the volume: read it in place, never buffer a multi-GB file
        raw = Path(url)
        if not raw.exists():
            return {"status": "abort", "reason": f"volume path missing: {url}"}
        print(f"volume-local raw: {raw}", flush=True)
    elif not raw.exists():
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
    # persist the download before anything can abort — losing it costs an hour
    vol.commit()
    size_gb = raw.stat().st_size / 1e9
    print(f"raw file on volume: {size_gb:.2f} GB", flush=True)
    if size_gb > MAX_DOWNLOAD_GB:
        return {"status": "abort", "reason": "raw file larger than budget", "size_gb": size_gb}

    a = ad.read_h5ad(raw)
    print(f"raw shape {a.shape}", flush=True)
    obs = a.obs
    # find the perturbation column and the control label
    tcol = spec.get("pert_col")
    if tcol is None or tcol not in obs.columns:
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
    ctrl_mask_col = spec.get("control_col")
    if ctrl_mask_col and ctrl_mask_col in obs.columns:
        # X-Atlas style: an explicit boolean beats sniffing label strings
        is_ctrl = obs[ctrl_mask_col].astype(bool).values
        if not is_ctrl.any():
            return {"status": "abort", "reason": "control column has no control cells"}
        ctrl_label = str(pd.Series(labels[is_ctrl]).value_counts().index[0])
        labels = np.where(is_ctrl, ctrl_label, labels)
    else:
        known = {"NTC", "CONTROL", "CTRL", "NT", "NON-TARGETING"}
        ctrl_candidates = [c for c in uniq.index if str(c).upper() in known]
        ctrl_label = ctrl_candidates[0] if ctrl_candidates else str(uniq.index[0])
    print(f"pert col={tcol} control={ctrl_label} n_labels={len(uniq)}", flush=True)

    held = [ln.strip() for ln in (_excl_dir() / spec["excl"]).read_text().splitlines()]
    held_present = [g for g in held if g in uniq.index]
    if sample == "random":
        # a seeded draw, not the alphabet: the head of the list is biased
        # toward early-alphabet (and largely essential) genes
        idx = rng.choice(len(held_present), min(n_targets, len(held_present)), replace=False)
        chosen = sorted(held_present[i] for i in idx)
    else:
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
    # X-Atlas refs index genes by Ensembl ID with the symbol in a var column; the
    # stores are symbol-keyed, so promoting the symbol here (not patching a lookup
    # downstream) is what makes the two axes meet -- a silent zero overlap
    # aborted every target before this was found
    # The refs carry symbols in `gene_name` but index genes by position ("0",
    # "1", ...) or by Ensembl ID, while the stores are symbol-keyed. Promote the
    # symbol when the current index is not symbol-like; an unpatched mismatch is
    # a silent zero gene-axis overlap.
    promoted = False
    current = [str(g) for g in sub.var_names]
    positional = all(re.fullmatch(r"\d+", g) for g in current[:200])
    ensembl = bool(current) and current[0].upper().startswith("ENS")
    n_dup = 0
    if "gene_name" in sub.var.columns and (positional or ensembl):
        names = [str(v) for v in sub.var["gene_name"]]
        n_dup = len(names) - len(set(names))
        # duplicate symbols are resolved the same way the atlas axis resolves them
        # (`TBCE-1` alongside `TBCE`); the suffixed row simply never matches a store
        sub.var_names = ad.utils.make_index_unique(pd.Index(names)).astype(str)
        promoted = True

    ev = out / f"{context}_heldout_cells.h5ad"
    sub.write_h5ad(ev)
    vol.commit()
    rep = {
        "status": "ok",
        "context": context,
        "raw_shape": list(a.shape),
        "subset_shape": list(sub.shape),
        "pert_col": tcol,
        "control_label": ctrl_label,
        "n_control_cells": int((sub.obs["is_control"]).sum()),
        "held_out_in_file": len(held_present),
        "targets_kept": len(chosen),
        "sample": sample,
        "gene_axis_promoted": promoted,
        "gene_name_duplicates": n_dup,
        "n_genes": int(sub.shape[1]),
        "targets": chosen,
        "path": str(ev),
        "raw_gb": round(size_gb, 3),
    }
    (OUT_ROOT / "prep.json").write_text(json.dumps(rep, indent=2))
    print(json.dumps({k: v for k, v in rep.items() if k != "targets"}, indent=2), flush=True)
    return rep


_STORE_CACHE: dict[str, dict] = {}


def _discover_l0() -> list[dict]:
    """Every complete L0 store under EVIDENCE_ROOT, newest run per dataset."""
    import json as _json

    newest: dict[str, dict] = {}
    for ds_dir in sorted(EVIDENCE_ROOT.iterdir()):
        if not ds_dir.is_dir():
            continue
        for run_dir in sorted(ds_dir.iterdir()):
            stats, man_p = run_dir / "stats.npz", run_dir / "manifest.json"
            if not (stats.exists() and man_p.exists()):
                continue
            man = _json.loads(man_p.read_text())
            man["_dataset"] = ds_dir.name
            man["_run"] = run_dir.name
            prev = newest.get(ds_dir.name)
            if prev is None or man["_run"] > prev["manifest"]["_run"]:
                newest[ds_dir.name] = {"dir": run_dir, "manifest": man}
    return list(newest.values())


def _l0_usable(man: dict) -> bool:
    """Drop bulk assays: a bulk log-FC is not the same estimand as sc log1p means."""
    assay = str(man.get("assay", "")).lower()
    toks = set(re.split(r"[-_ ]+", assay))
    if toks & EXCLUDE_ASSAY_TOKENS:
        return False
    return not any(s in assay for s in EXCLUDE_ASSAY_SUBSTR)


def _donor_index() -> dict[str, list[dict]]:
    """context -> usable L0 stores for that context (its own measured deltas)."""
    out: dict[str, list[dict]] = {}
    for e in _discover_l0():
        man = e["manifest"]
        if not _l0_usable(man):
            continue
        ctx = str(man.get("context", "")).lower()
        if not ctx:
            continue
        out.setdefault(ctx, []).append(e)
    return out


DONOR_ROOT = OUT_ROOT / "donors"
# Cached compact donor pools: (ctx) -> {target: vector}. Built once by
# `--stage donor_build`; the L0 npz members are full T x G matrices, so reading
# them per target decompresses ~1.4 GB for a single row (measured: the first
# matrix attempt spent >25 min without finishing an arm).
_DONOR_CACHE: dict[str, dict] = {}


def _donor_pool(donor_ctx: str) -> dict:
    """{target: (genes, pooled_vec)} for one donor context, from the compact store."""
    import numpy as np

    key = donor_ctx.lower()
    hit = _DONOR_CACHE.get(key)
    if hit is not None:
        return hit
    path = DONOR_ROOT / f"{key}.npz"
    if not path.exists():
        _DONOR_CACHE[key] = {}
        return {}
    z = np.load(path)
    targets = z["targets"].astype(str)
    genes = z["genes"].astype(str)
    lfc = np.asarray(z["lfc"], dtype=np.float32)
    out = {t: (genes, np.asarray(lfc[i], dtype=np.float64)) for i, t in enumerate(targets)}
    _DONOR_CACHE[key] = out
    return out


def _donor_effect(target: str, donor_ctx: str):
    import numpy as np

    got = _donor_pool(donor_ctx).get(target)
    if got is None:
        return None
    genes, vec = got
    if vec.size == 0 or not np.isfinite(vec).any():
        return None
    return genes, vec


def _l1_arrays(spec: dict) -> dict:
    """Load one L1 slice once per container.

    `npz[name]` re-decompresses the whole member on every access, so a per-target
    load of `lfc_hat` plus three vote arrays is ~4x the work for identical data.
    `agree` is the cross-source sign agreement max(pos,neg)/n_voting: 1.0 when
    every source votes the same way, ~0.5 when they split.
    """
    import numpy as np

    key = str(spec["l1"])
    hit = _STORE_CACHE.get(key)
    if hit is not None:
        return hit
    z = np.load(spec["l1"] / "stats.npz")
    targets_arr = z["targets"].astype(str)
    lfc = np.asarray(z["lfc_hat"], dtype=np.float32)
    nv = np.asarray(z["n_voting"], dtype=np.float32)
    pos = np.asarray(z["votes_pos"], dtype=np.float32)
    neg = np.asarray(z["votes_neg"], dtype=np.float32)
    # votes_pos/votes_neg count *sources* with a significant z; n_voting sums
    # each source's *sample* count, so dividing by it is a units error (it made
    # agreement read ~0.002 everywhere). Agreement is unanimity among the
    # sources that actually called the gene significant.
    import effect as effect_mod

    agree, n_sig = effect_mod.sign_agreement(pos, neg)
    out = {
        "targets": targets_arr,
        "idx": {t: i for i, t in enumerate(targets_arr)},
        "genes": z["genes"].astype(str),
        "lfc": lfc,
        "agree": agree,
        "n_sig": n_sig,
        "n_voting": nv,
    }
    _STORE_CACHE[key] = out
    return out


def _l1_effect_arrays(spec: dict) -> dict:
    """Only the target axis, gene axis, and raw pooled effect matrix.

    Donor scaling does not need the vote arrays, and those extra full T×G members
    are several GB of avoidable decompression in every matrix container.
    """
    import numpy as np

    key = str(spec["l1"]) + ":effect-only"
    hit = _STORE_CACHE.get(key)
    if hit is not None:
        return hit
    z = np.load(spec["l1"] / "stats.npz")
    out = {
        "targets": z["targets"].astype(str),
        "idx": {t: i for i, t in enumerate(z["targets"].astype(str))},
        "genes": z["genes"].astype(str),
        "lfc": np.asarray(z["lfc_hat"], dtype=np.float32),
    }
    _STORE_CACHE[key] = out
    return out


def _l2_arrays(spec: dict) -> dict:
    import numpy as np

    key = str(spec["l2"])
    hit = _STORE_CACHE.get(key)
    if hit is not None:
        return hit
    z = np.load(spec["l2"] / "stats.npz")
    de_prob = np.asarray(z["de_prob"], dtype=np.float32)
    de_prob = np.where(np.isfinite(de_prob), np.clip(de_prob, 0.0, 1.0), 0.0)
    out = {
        "targets": z["targets"].astype(str),
        "idx": {t: i for i, t in enumerate(z["targets"].astype(str))},
        "genes": z["genes"].astype(str),
        "de_prob": de_prob,
    }
    _STORE_CACHE[key] = out
    return out


def _pooled_lfc_reference(target: str, context: str):
    """Raw pooled L1 effect vector used only as the donor magnitude reference."""
    import numpy as np

    spec = CTX[context]
    l1 = _l1_effect_arrays(spec)
    k = l1["idx"].get(target)
    if k is None:
        return None
    return l1["genes"], np.asarray(l1["lfc"][k], dtype=np.float64)


def _effect(
    target: str,
    amp: float = 1.0,
    weighted: bool = False,
    arm: str = "",
    context: str = "k562",
    gamma: float = 1.0,
    top_k: int = 0,
    agr_min: float = 0.0,
    rank_by_agr: bool = False,
    min_sig: int = 1,
):
    """Per-gene effect for one target on the union axis, at a given amplitude.

    arm="shipped" reproduces the store slice (alpha * lfc_hat * de_prob);
    arm="dense" reproduces the pre-k206 interface (lfc_hat);
    otherwise the effect is amp * lfc_hat [* de_prob**gamma].

    `top_k > 0` keeps only the k best-evidenced genes (by |lfc_hat*de_prob|) and
    rescales them so sum(|effect|) is unchanged: total perturbation magnitude is
    held fixed while the number of genes carrying it falls. This is deliberately
    not the k206 hard-zero interface, which removed the effect entirely.
    """
    import numpy as np

    spec = CTX[context]
    alpha_store = spec["alpha"]  # k206b visible-target fit, delta space
    import effect as effect_mod

    if arm == "null":
        # k213: the operator's floor arm -- predict the control distribution for
        # every target, i.e. no target information at all
        l2 = _l2_arrays(spec)
        return l2["genes"], effect_mod.null_effect(l2["genes"].size)
    if arm == "shipped":
        weighted, amp = True, alpha_store
    elif arm == "dense":
        weighted, amp = False, 1.0

    l1 = _l1_arrays(spec)
    l2 = _l2_arrays(spec)
    genes = l2["genes"]
    k = l1["idx"].get(target)
    if k is None:
        return None
    dp = None
    if weighted:
        j = l2["idx"].get(target)
        if j is None:
            return None
        dp = np.asarray(l2["de_prob"][j], dtype=np.float64)
    eff = effect_mod.build_effect(
        l1["lfc"][k],
        de_prob=dp,
        agree=l1["agree"][k] if weighted else None,
        n_sig=l1["n_sig"][k] if weighted else None,
        amplitude=amp,
        gamma=gamma,
        top_k=top_k if weighted else 0,
        agr_min=agr_min if weighted else 0.0,
        min_sig=min_sig if weighted else 1,
        rank_by_agr=rank_by_agr,
    )
    if eff is None:
        return None
    return genes, eff


@app.function(volumes={"/kytos-vol": vol}, timeout=10800, cpu=(8.0, 8.0), memory=(32768, 32768))
def score(
    n_targets: int = N_TARGETS,
    arm: str = "shipped",
    amp: float = 1.0,
    weighted: bool = False,
    tag: str = "",
    context: str = "k562",
    gamma: float = 1.0,
    top_k: int = 0,
    agr_min: float = 0.0,
    rank_by_agr: bool = False,
    min_sig: int = 1,
    donor: str = "",
) -> dict:
    """Generate predicted cells for the held-out targets and score them.

    `donor` switches the source from the pooled L1 store to one cell line's OWN
    measured deltas (L0 evidence), which is what a transfer matrix needs.
    """
    import subprocess

    import anndata as ad
    import numpy as np

    import dual_moment as dm
    import donor_scaling

    ev = OUT_ROOT / "data" / f"{context}_heldout_cells.h5ad"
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
    scale_reports = []
    scale_failures = []

    def scaling_receipt():
        if not donor:
            return None
        factors = [float(x["factor"]) for x in scale_reports if "factor" in x]
        overlaps = [int(x["n_overlap"]) for x in scale_reports if "n_overlap" in x]
        failure_counts = {}
        for x in scale_failures:
            key = str(x.get("status", "unknown"))
            failure_counts[key] = failure_counts.get(key, 0) + 1
        return {
            "policy": donor_scaling.SCALE_POLICY,
            "reference": "target-context pooled L1 raw lfc_hat",
            "n_scaled": len(scale_reports),
            "n_failed": len(scale_failures),
            "failure_counts": failure_counts,
            "factor_median": None if not factors else float(np.median(factors)),
            "factor_min": None if not factors else float(np.min(factors)),
            "factor_max": None if not factors else float(np.max(factors)),
            "factors": factors,
            "overlap_median": None if not overlaps else int(np.median(overlaps)),
            "overlaps": overlaps,
            "failure_examples": scale_failures[:20],
        }

    for t in targets:
        if arm == "replicate":
            # k214: the measured-replicate ceiling -- split the real cells in two
            # and let one half stand in for the prediction. Same control block on
            # both sides, so this is the best the metric family can score at this
            # cell count, not a model.
            real_all = X[obs["pert"].values == t]
            if real_all.shape[0] < 20:
                continue
            order = rng.permutation(real_all.shape[0])
            half = real_all.shape[0] // 2
            pred_blocks.append(np.asarray(real_all[order[:half]], dtype=np.float32))
            real_blocks.append(np.asarray(real_all[order[half : 2 * half]], dtype=np.float32))
            pred_labels.append(np.full(half, t))
            real_labels.append(np.full(half, t))
            used.append(t)
            print(f"  {t}: replicate halves {half}/{half}", flush=True)
            continue
        if donor:
            got = _donor_effect(t, donor)
            if got is not None:
                d_genes, d_vec = got
                ref = _pooled_lfc_reference(t, context)
                if ref is None:
                    scale_failures.append({"target": t, "status": "no-pooled-reference"})
                    got = None
                else:
                    r_genes, r_vec = ref
                    scaled, meta = donor_scaling.scale_donor_to_reference(
                        d_genes,
                        np.asarray(d_vec, dtype=np.float64),
                        r_genes,
                        r_vec,
                    )
                    meta["target"] = t
                    if scaled is None:
                        scale_failures.append(meta)
                        got = None
                    else:
                        scale_reports.append(meta)
                        got = (d_genes, scaled * amp)
            eff = got
        else:
            eff = _effect(
                t,
                amp=amp,
                weighted=weighted,
                arm=arm,
                context=context,
                gamma=gamma,
                top_k=top_k,
                agr_min=agr_min,
                rank_by_agr=rank_by_agr,
                min_sig=min_sig,
            )
        if eff is None:
            print(f"  {t}: skip (target not in the store)", flush=True)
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
            print(f"  {t}: skip (gene-axis overlap {hit} < 1000)", flush=True)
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
        # the applied L2 norm makes the per-context amplitude scale visible
        # instead of inferred: store units are not shared across contexts
        print(
            f"  {t}: genes_hit={hit} norm={float(np.linalg.norm(e)):.4f} "
            f"pred={N_CELLS_PRED} real={real.shape[0]}",
            flush=True,
        )
    if not used:
        return {
            "status": "abort",
            "reason": "no target produced a usable effect",
            "donor_scaling": scaling_receipt(),
        }

    def mk(blocks, labels, ctrl_block):
        X_ = np.vstack([ctrl_block.astype(np.float32)] + blocks)
        obs_ = {
            "target": np.concatenate(
                [np.full(ctrl_block.shape[0], CONTROL_LABEL), np.concatenate(labels)]
            )
        }
        b = ad.AnnData(X=X_, obs=obs_, var={"gene": genes})
        b.obs.index = [f"c{i}" for i in range(b.n_obs)]
        b.var.index = genes
        return b

    label = tag or (f"x-{donor}" if donor else arm)
    if not tag:  # an explicit tag is already unique per arm
        if gamma != 1.0:
            label += f"-g{str(gamma).replace('.', 'p')}"
        if top_k:
            label += f"-k{top_k}"
        if agr_min:
            label += f"-a{str(agr_min).replace('.', 'p')}"
        if min_sig > 1:
            label += f"-n{min_sig}"
    workdir = OUT_ROOT / (f"score-{context}-{label}" if context != "k562" else f"score-{label}")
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
        "context": context,
        "donor": donor,
        "donor_scaling": scaling_receipt(),
        "arm": arm,
        "amp": amp,
        "weighted": weighted,
        "gamma": gamma,
        "top_k": top_k,
        "agr_min": agr_min,
        "rank_by_agr": rank_by_agr,
        "min_sig": min_sig,
        "tag": tag or arm,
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
        rep["metrics"] = next((row for row in rows if row.get("statistic") == "mean"), {})
    (workdir / "result.json").write_text(json.dumps(rep, indent=2, default=str))
    vol.commit()
    print(json.dumps({k: rep[k] for k in ("status", "arm", "n_targets", "returncode")}, indent=2))
    return rep


@app.function(volumes={"/kytos-vol": vol}, timeout=7200, cpu=(8.0, 8.0), memory=(40960, 40960))
def donor_build(contexts: str = "", n_targets: int = 150) -> dict:
    """Write one compact donor store per cell line: IV-pooled OWN deltas for the
    union of the four target contexts' held-out targets.

    Reads each L0 member once (full T x G matrices are ~1.4 GB each), so the arms
    later read a ~40 MB file instead of paying that cost per target.
    """
    import anndata as ad
    import numpy as np

    import donor_scaling

    want = [c.strip() for c in contexts.split(",") if c.strip()] or [
        "k562",
        "rpe1",
        "jurkat",
        "hepg2",
    ]
    held: dict[str, list[str]] = {}
    for ctx in want:
        ev = OUT_ROOT / "data" / f"{ctx}_heldout_cells.h5ad"
        if not ev.exists():
            return {"status": "abort", "reason": f"no prepared file for {ctx}"}
        a = ad.read_h5ad(ev, backed="r")
        held[ctx] = sorted({str(t) for t in a.obs["pert"].unique() if str(t) != "non-targeting"})
    union = sorted({t for ts in held.values() for t in ts})
    print(f"union of held-out targets: {len(union)}", flush=True)

    DONOR_ROOT.mkdir(parents=True, exist_ok=True)
    idx = _donor_index()
    rep = {"status": "ok", "union_targets": len(union), "donors": {}}
    union_set = set(union)
    for ctx, stores in sorted(idx.items()):
        store_infos = []
        for e in stores:
            z = np.load(e["dir"] / "stats.npz")
            tg = z["targets"].astype(str)
            cov = z["covered"].astype(bool)
            covered = {
                str(t) for t, ok in zip(tg.tolist(), cov.tolist()) if ok and str(t) in union_set
            }
            store_infos.append(
                {
                    "kind": str(e["manifest"].get("lfc_kind", "?")),
                    "coverage": covered,
                    "payload": e,
                }
            )
        selection = donor_scaling.choose_lfc_kind(store_infos)
        selected = [store_infos[i]["payload"] for i in selection["selected_indices"]]
        excluded = [store_infos[i]["payload"] for i in selection["excluded_indices"]]
        selection_report = {
            "policy": selection["policy"],
            "kind": selection["kind"],
            "n_union_targets": selection["n_union_targets"],
            "kind_report": selection["kind_report"],
            "used_datasets": [str(x["manifest"]["_dataset"]) for x in selected],
            "excluded_datasets": [str(x["manifest"]["_dataset"]) for x in excluded],
        }

        num = None
        den = None
        genes = None
        per_store = 0
        for e in selected:
            z = np.load(e["dir"] / "stats.npz")
            tg = z["targets"].astype(str)
            cov = z["covered"].astype(bool)
            rows = [i for i, t in enumerate(tg.tolist()) if t in union_set]
            rows = [i for i in rows if cov[i]]
            if not rows:
                continue
            z_genes = z["genes"].astype(str)
            if genes is None:
                genes = z_genes
                num = np.zeros((len(union), genes.size), dtype=np.float64)
                den = np.zeros((len(union), genes.size), dtype=np.float64)
            elif not np.array_equal(genes, z_genes):
                raise ValueError(f"gene axis mismatch in donor store {e['dir']}")
            tmap = {t: j for j, t in enumerate(union)}
            lfc_all = np.asarray(z["lfc"], dtype=np.float32)
            se_all = np.asarray(z["se"], dtype=np.float32)
            for i in rows:
                j = tmap.get(str(tg[i]))
                if j is None:
                    continue
                lfc = np.asarray(lfc_all[i], dtype=np.float64)
                se = np.asarray(se_all[i], dtype=np.float64)
                w = np.where(np.isfinite(se) & (se > 1e-6), 1.0 / np.maximum(se, 1e-6) ** 2, 0.0)
                ok = np.isfinite(lfc) & (w > 0)
                num[j] += np.where(ok, lfc * w, 0.0)
                den[j] += np.where(ok, w, 0.0)
            per_store += 1
            del lfc_all, se_all
        if genes is None:
            rep["donors"][ctx] = {"n_stores_used": 0, "kind_selection": selection_report}
            continue
        vec = np.where(den > 0, num / np.maximum(den, 1e-12), np.nan).astype(np.float32)
        covered_targets = [t for j, t in enumerate(union) if np.isfinite(vec[j]).any()]
        np.savez_compressed(
            DONOR_ROOT / f"{ctx}.npz",
            targets=np.array(covered_targets, dtype="U"),
            genes=genes,
            lfc=(
                np.stack([vec[union.index(t)] for t in covered_targets]) if covered_targets else vec
            ),
            kinds=np.array([selection_report["kind"]], dtype="U"),
        )
        rep["donors"][ctx] = {
            "n_stores_used": per_store,
            "n_targets": len(covered_targets),
            "n_genes": int(genes.size),
            "kind_selection": selection_report,
        }
        print(f"{ctx}: {per_store} stores -> {len(covered_targets)} targets", flush=True)
    vol.commit()
    return rep


@app.function(volumes={"/kytos-vol": vol}, timeout=1800, cpu=(4.0, 4.0), memory=(32768, 32768))
def donor_audit(context: str = "k562") -> dict:
    """Which cell lines can donate, with how many stores, and how many of this
    context's held-out targets each one actually covers."""
    import anndata as ad
    import numpy as np

    idx = _donor_index()
    ev = OUT_ROOT / "data" / f"{context}_heldout_cells.h5ad"
    held: list[str] = []
    if ev.exists():
        a = ad.read_h5ad(ev, backed="r")
        obs = a.obs
        held = sorted({str(t) for t in obs["pert"].unique() if str(t) != "non-targeting"})
    out = {"target_context": context, "n_heldout": len(held), "donors": []}
    for ctx, stores in sorted(idx.items()):
        covered = set()
        for e in stores:
            z = np.load(e["dir"] / "stats.npz")
            tg = z["targets"].astype(str)
            cov = z["covered"].astype(bool)
            covered |= set(tg[cov].tolist())
        out["donors"].append(
            {
                "context": ctx,
                "n_stores": len(stores),
                "datasets": [e["manifest"]["_dataset"] for e in stores],
                "kinds": sorted({str(e["manifest"].get("lfc_kind", "?")) for e in stores}),
                "heldout_covered": int(sum(1 for t in held if t in covered)),
            }
        )
    out["donors"].sort(key=lambda d: -d["heldout_covered"])
    return out


@app.function(volumes={"/kytos-vol": vol}, timeout=1800, cpu=(4.0, 4.0), memory=(32768, 32768))
def diag(context: str = "k562", n_targets: int = 3) -> dict:
    """Inspect the L1/L2 slices: how usable are the vote arrays and the effect?"""
    import numpy as np

    spec = CTX[context]
    l1 = _l1_arrays(spec)
    l2 = _l2_arrays(spec)
    out = {
        "context": context,
        "l1_targets": int(l1["targets"].size),
        "n_genes": int(l1["lfc"].shape[1]),
        "lfc_nonfinite_frac": float((~np.isfinite(l1["lfc"])).mean()),
        "agree_nonfinite_frac": float((~np.isfinite(l1["agree"])).mean()),
        "agree_quantiles_all": [
            float(np.nanquantile(l1["agree"], q)) for q in (0.0, 0.25, 0.5, 0.75, 0.99, 1.0)
        ],
        "n_voting_quantiles": [
            float(np.nanquantile(l1["n_voting"], q)) for q in (0.0, 0.5, 0.99, 1.0)
        ],
        "frac_voting_zero_or_nan": float(
            ((l1["n_voting"] <= 0) | ~np.isfinite(l1["n_voting"])).mean()
        ),
        "de_prob_nonfinite_frac": float((~np.isfinite(l2["de_prob"])).mean()),
        "per_target": [],
    }
    # the prepared file's axis must be readable: a symbol-vs-ID mismatch shows up
    # as a zero gene-axis overlap and aborts every target downstream
    ev = OUT_ROOT / "data" / f"{context}_heldout_cells.h5ad"
    if ev.exists():
        import anndata as ad

        a_backed = ad.read_h5ad(ev, backed="r")
        out["file_genes_sample"] = [str(g) for g in a_backed.var_names[:5]]
        out["file_var_cols"] = [str(c) for c in a_backed.var.columns]
        out["file_var_index_dtype"] = str(a_backed.var_names.dtype)
        out["file_gene_name_vals"] = (
            [str(v) for v in a_backed.var["gene_name"][:5]] if "gene_name" in a_backed.var else []
        )
        out["store_genes_sample"] = [str(g) for g in l2["genes"][:5]]
        out["gene_axis_overlap"] = int(
            len(set(map(str, a_backed.var_names)) & set(map(str, l2["genes"])))
        )
    finite = np.isfinite(l1["lfc"]).sum(axis=1)
    best = np.argsort(-finite)[: int(n_targets)]
    out["targets_with_most_coverage"] = [
        {"target": str(l1["targets"][i]), "n_finite": int(finite[i])} for i in best
    ]
    for t in [l1["targets"][i] for i in best]:
        k = l1["idx"].get(str(t))
        j = l2["idx"].get(str(t))
        agree = np.asarray(l1["agree"][k], dtype=np.float64)
        cov = np.isfinite(np.asarray(l1["lfc"][k], dtype=np.float64))
        if cov.any():
            a_cov = agree[cov]
            out.setdefault("covered_stats", []).append(
                {
                    "target": str(t),
                    "n_covered": int(cov.sum()),
                    "agree_min": float(np.min(a_cov)),
                    "agree_median": float(np.median(a_cov)),
                    "agree_max": float(np.max(a_cov)),
                    "frac_ge_0p75": float((a_cov >= 0.75).mean()),
                    "frac_ge_0p9": float((a_cov >= 0.9).mean()),
                    "frac_exactly_1": float((a_cov >= 0.999).mean()),
                    "n_voting_median": float(np.median(l1["n_voting"][k][cov])),
                }
            )
        eff = _effect(str(t), amp=DE_AMP[context], weighted=True, context=context, agr_min=0.9)
        plain = _effect(str(t), amp=DE_AMP[context], weighted=True, context=context)
        kept = plain_kept = None
        if eff is not None and plain is not None:
            kept = float((np.asarray(eff[1]) != 0).mean())
            plain_kept = float((np.asarray(plain[1]) != 0).mean())
        out["per_target"].append(
            {
                "target": str(t),
                "has_l2": j is not None,
                "agree_ge_0p9_frac": float(np.nanmean(agree >= 0.9)),
                "agree_ge_0p75_frac": float(np.nanmean(agree >= 0.75)),
                "agree_median": float(np.nanmedian(agree)),
                "effect_kept_frac_at_a90": (
                    None if kept is None or not plain_kept else kept / max(1e-12, plain_kept)
                ),
                "effect_nan_frac_at_a90": None if eff is None else float(np.isnan(eff[1]).mean()),
            }
        )
    return out


@app.local_entrypoint()
def main(
    stage: str = "prep",
    n_targets: int = N_TARGETS,
    arm: str = "shipped",
    source: str = "essential",
    sample: str = "random",
    context: str = "k562",
    grid: str = "",
) -> None:
    if stage == "prep":
        rep = prep.remote(n_targets, N_CONTROL, source, sample, context)
        print(json.dumps(rep, indent=2, default=str))
        return
    if stage == "donor_build":
        print(json.dumps(donor_build.remote(grid, n_targets), indent=2), flush=True)
        return
    if stage == "donors":
        print(json.dumps(donor_audit.remote(context), indent=2), flush=True)
        return
    if stage == "matrix":
        donors = [d for d in (grid.split(",") if grid else DONORS) if d.strip()]
        print(f"matrix filed target count: {MATRIX_N_TARGETS} per row", flush=True)
        calls = []
        for tgt in ("k562", "rpe1", "jurkat", "hepg2"):
            for d in donors:
                if d.strip() == tgt:  # in-context borrowing would be leakage
                    continue
                tag = f"x-{d}"
                calls.append(
                    (
                        f"{tgt}<-{d}",
                        score.spawn(
                            MATRIX_N_TARGETS,
                            "",
                            MATRIX_AMP[tgt],
                            False,
                            "",
                            tgt,
                            1.0,
                            0,
                            0.0,
                            False,
                            1,
                            tag and d,
                        ),
                    )
                )
        for name, fc in calls:
            r = fc.get()
            mean_row = next((x for x in (r.get("agg") or []) if x.get("statistic") == "mean"), {})
            print(
                f"x {name}: "
                + json.dumps(
                    {
                        "pds": mean_row.get("pds_cosine"),
                        "fid": mean_row.get("de_wilcoxon_direction_fidelity_yield_raw"),
                        "reach": mean_row.get("de_wilcoxon_direction_reach_raw"),
                        "jac": mean_row.get("de_wilcoxon_sig_jaccard"),
                        "nmae": mean_row.get("de_wilcoxon_lfc_nmae"),
                        "mse_cap_norm": mean_row.get("expr_mse_unbiased_capped_norm"),
                        "n": r.get("n_targets"),
                    }
                ),
                flush=True,
            )
        return
    if stage == "diag":
        print(json.dumps(diag.remote(context, n_targets), indent=2, default=str))
        return
    if stage == "sign":
        amp = DE_AMP[context]
        calls = []
        for name, a, k, n in SIGN_ARMS:
            calls.append(
                (
                    name,
                    score.spawn(
                        n_targets,
                        "",
                        amp,
                        True,
                        f"sign-{name}",
                        context,
                        1.0,
                        k,
                        a,
                        bool(k),
                        n,
                    ),
                )
            )
        for name, fc in calls:
            r = fc.get()
            rows = r.get("agg") or []
            met = next((row for row in rows if row.get("statistic") == "mean"), {})
            print(
                f"sign-{name}: "
                + json.dumps(
                    {
                        "pds": met.get("pds_cosine"),
                        "fid": met.get("de_wilcoxon_direction_fidelity_yield_raw"),
                        "reach": met.get("de_wilcoxon_direction_reach_raw"),
                        "jac": met.get("de_wilcoxon_sig_jaccard"),
                        "nmae": met.get("de_wilcoxon_lfc_nmae"),
                        "mse": met.get("expr_mse_unbiased"),
                    }
                ),
                flush=True,
            )
        return
    if stage == "de":
        amp = DE_AMP[context]
        calls = []
        for name, g, k in DE_ARMS:
            calls.append((name, score.spawn(n_targets, "", amp, True, f"de-{name}", context, g, k)))
        for name, fc in calls:
            r = fc.get()
            rows = r.get("agg") or []
            met = next((row for row in rows if row.get("statistic") == "mean"), {})
            print(
                f"de-{name}: "
                + json.dumps(
                    {
                        "pds": met.get("pds_cosine"),
                        "fid": met.get("de_wilcoxon_direction_fidelity_yield_raw"),
                        "reach": met.get("de_wilcoxon_direction_reach_raw"),
                        "jac": met.get("de_wilcoxon_sig_jaccard"),
                        "nmae": met.get("de_wilcoxon_lfc_nmae"),
                        "mse": met.get("expr_mse_unbiased"),
                    }
                ),
                flush=True,
            )
        return
    if stage == "sweep":
        amps = [float(x) for x in grid.split(",") if x.strip()] if grid else GRID_FOCUS
        calls = []
        for w in (False, True):
            for a in amps:
                tag = f"sweep-{'w' if w else 'u'}-{str(a).replace('.', 'p')}"
                calls.append((tag, score.spawn(n_targets, "", a, w, tag, context)))
        for tag, fc in calls:
            r = fc.get()
            # agg_results.csv is one row per statistic; the first row is `count`,
            # not a metric — the per-target average lives in the `mean` row
            rows = r.get("agg") or []
            met = next((row for row in rows if row.get("statistic") == "mean"), {})
            line = {
                "pds": met.get("pds_cosine"),
                "fid": met.get("de_wilcoxon_direction_fidelity_yield_raw"),
                "reach": met.get("de_wilcoxon_direction_reach_raw"),
                "jac": met.get("de_wilcoxon_sig_jaccard"),
                "nmae": met.get("de_wilcoxon_lfc_nmae"),
                "mse": met.get("expr_mse_unbiased"),
            }
            print(f"{tag}: {json.dumps(line)}", flush=True)
        return
    print(json.dumps(score.remote(n_targets, arm, context=context), indent=2, default=str))
