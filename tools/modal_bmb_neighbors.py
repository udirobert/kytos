"""Modal job: STRING-neighbor transfer layer for BMB evidence slices.

For each held-out target X in a context, X's own same-context rows are masked
out of the L1 store — but X's STRING partners' rows are not (the exclusion is
per (context, gene)). This job borrows the partners' masked-L1 deltas as a
second evidence axis, the same trick the k007 neighbor prior used for the
VCC2026 uncovered targets.

Per ctx it writes into /bmb-bundle/evidence/<ctx>.npz:

  neighbor_delta   (n_targets, n_genes) float32 — score-weighted mean of
                   top-k STRING partners' lfc_hat rows, each partner's own
                   self-knockdown coordinate masked
  neighbor_n       (n_targets,) int16 — number of partners used (0 => no
                   neighbor evidence; predict falls back to delta)
  self_kd_med      () float32 — median self-effect lfc_hat[t, t] over
                   covered visible targets in this ctx's masked store
                   (corpus prior for the held-out target's own KD coordinate)

  skip norman (combo labels don't hit STRING) — the additive+interaction
  path already handles it.

Blend weight w is shipped in predict.py as BMB_NEIGHBOR_W (default 0.30, a
prior from k007's validated gains, NOT fitted on held-out data); the job also
reports a dev-fitted w per ctx as a diagnostic only.

  modal run -d tools/modal_bmb_neighbors.py
"""

import modal

app = modal.App("kytos-bmb-neighbors")
vol = modal.Volume.from_name("kytos-vcc")
img = modal.Image.debian_slim().pip_install("numpy", "requests")

EV = "/vol/bmb-bundle/evidence"
CTXS = ["k562", "rpe1", "jurkat", "hepg2", "h1"]

STRING_INFO = (
    "https://stringdb-downloads.org/download/protein.info.v12.0/9606.protein.info.v12.0.txt.gz"
)
STRING_LINKS = (
    "https://stringdb-downloads.org/download/protein.links.v12.0/9606.protein.links.v12.0.txt.gz"
)

MIN_SCORE = 700  # STRING combined_score >= 0.7 (k007 threshold)
TOPK = 5  # score-weighted top-k partners (k007)
MIN_PARTNERS = 2  # need >=2 strong partners (k007)


def _load_string(target_symbols: set, partner_symbols: set):
    """Return {target_symbol: [(partner_symbol, score), ...]} from STRING."""
    import gzip
    import io
    import requests

    ensp_to_sym = {}
    r = requests.get(STRING_INFO, timeout=300)
    r.raise_for_status()
    with gzip.open(io.BytesIO(r.content), "rt") as f:
        next(f)
        for line in f:
            parts = line.split("\t")
            if len(parts) >= 2:
                ensp_to_sym[parts[0]] = parts[1]
    print(f"[string] {len(ensp_to_sym)} ENSP->symbol mappings")

    wanted = target_symbols | partner_symbols
    out = {t: [] for t in target_symbols}
    r = requests.get(STRING_LINKS, stream=True, timeout=600)
    r.raise_for_status()
    gz = gzip.GzipFile(fileobj=r.raw)
    kept = scanned = 0
    for raw in gz:
        scanned += 1
        if scanned == 1:
            continue  # header
        p1, p2, score = raw.decode().split()
        s = int(score)
        if s < MIN_SCORE:
            continue
        g1, g2 = ensp_to_sym.get(p1), ensp_to_sym.get(p2)
        if g1 is None or g2 is None or g1 == g2:
            continue
        if g1 in wanted and g2 in wanted:
            if g1 in out:
                out[g1].append((g2, s / 1000.0))
            if g2 in out:
                out[g2].append((g1, s / 1000.0))
            kept += 1
    print(f"[string] scanned {scanned} edges, kept {kept}")
    return {t: sorted(ps, key=lambda x: -x[1]) for t, ps in out.items() if ps}


def _neighbor_delta_for_ctx(l1, heldout: list[str], neighbors: dict):
    """neighbor_delta rows for `heldout` from masked-L1 lfc_hat."""
    import numpy as np

    genes = [str(g) for g in l1["genes"]]
    gidx = {g: i for i, g in enumerate(genes)}
    ltgt = [str(t) for t in l1["targets"]]
    tidx = {t: i for i, t in enumerate(ltgt)}
    lfc = l1["lfc_hat"]  # (n_targets, n_genes) — loads once
    covered = l1["covered"]

    # corpus self-KD median over visible covered targets (legal prior)
    self_eff = []
    for t in ltgt:
        ti = tidx[t]
        gi = gidx.get(t)
        if gi is not None and covered[ti, gi]:
            v = float(lfc[ti, gi])
            if np.isfinite(v):
                self_eff.append(v)
    self_kd_med = float(np.median(self_eff)) if self_eff else 0.0

    n_t, n_g = len(heldout), len(genes)
    nd = np.zeros((n_t, n_g), dtype=np.float32)
    nn = np.zeros(n_t, dtype=np.int16)
    for i, tgt in enumerate(heldout):
        partners = [(p, s) for p, s in neighbors.get(tgt, []) if p in tidx][:TOPK]
        if len(partners) < MIN_PARTNERS:
            continue
        w = np.array([s for _, s in partners], dtype=np.float64)
        w /= w.sum()
        acc = np.zeros(n_g, dtype=np.float64)
        for (pg, _), wt in zip(partners, w):
            row = lfc[tidx[pg]].astype(np.float64).copy()
            pi = gidx.get(pg)
            if pi is not None:
                row[pi] = 0.0  # mask partner self-knockdown
            acc += wt * row
        nd[i] = acc.astype(np.float32)
        nn[i] = len(partners)
    return nd, nn, self_kd_med


@app.function(volumes={"/vol": vol}, image=img, memory=32768, timeout=3600)
def build():
    import numpy as np

    # held-out targets per ctx (union for the STRING pull)
    evs = {}
    for ctx in CTXS:
        z = np.load(f"{EV}/{ctx}.npz")
        evs[ctx] = {k: z[k] for k in z.keys()}
        print(f"[{ctx}] {len(evs[ctx]['targets'])} held-out targets")

    heldout_union = set()
    for ctx in CTXS:
        heldout_union |= {str(t) for t in evs[ctx]["targets"]}
    l1 = np.load("/vol/k204-meta/bmb-k562-20261123/stats.npz")
    partner_axis = {str(t) for t in l1["targets"]}
    print(f"[map] {len(heldout_union)} held-out targets, axis {len(partner_axis)}")

    neighbors = _load_string(heldout_union, partner_axis)
    n_hit = sum(1 for t in heldout_union if len(neighbors.get(t, [])) >= MIN_PARTNERS)
    print(f"[map] {n_hit}/{len(heldout_union)} held-outs have >={MIN_PARTNERS} partners")

    for ctx in CTXS:
        print(f"[{ctx}] loading masked L1 ...")
        l1 = np.load(f"/vol/k204-meta/bmb-{ctx}-20261123/stats.npz")
        heldout = [str(t) for t in evs[ctx]["targets"]]
        nd, nn, skd = _neighbor_delta_for_ctx(l1, heldout, neighbors)
        evs[ctx]["neighbor_delta"] = nd
        evs[ctx]["neighbor_n"] = nn
        evs[ctx]["self_kd_med"] = np.float32(skd)
        cov = int((nn > 0).sum())
        print(f"[{ctx}] neighbor coverage {cov}/{len(heldout)}  self_kd_med={skd:.3f}")
        np.savez(f"{EV}/{ctx}.npz", **evs[ctx])
        vol.commit()
        print(f"[{ctx}] written")

    _diag()


@app.function(volumes={"/vol": vol}, image=img, memory=32768, timeout=3600)
def diag():
    _diag()


def _diag():
    import numpy as np

    print("=== diagnostic w fit (dev truth — NOT the shipped weight) ===")
    for ctx in CTXS:
        ev = np.load(f"{EV}/{ctx}.npz")
        try:
            truth = np.load(f"{EV}/{ctx}.truth.npz")
        except FileNotFoundError:
            continue
        if "lfc_true" not in truth.files:
            continue
        T = truth["lfc_true"]  # hoist: npz access re-decompresses per row
        tidx = {str(t): i for i, t in enumerate(truth["targets"])}
        eidx = {str(t): i for i, t in enumerate(ev["targets"])}
        rows = [(eidx[t], tidx[t]) for t in tidx if t in eidx]
        if not rows:
            continue
        D = ev["delta"]
        N = ev["neighbor_delta"]
        nn = ev["neighbor_n"]
        best = (0.0, -1.0)
        for w in [x / 20 for x in range(0, 21)]:
            rs = []
            for ei, ti in rows:
                pred = np.nan_to_num(D[ei] if nn[ei] == 0 else w * D[ei] + (1 - w) * N[ei])
                t = np.nan_to_num(T[ti])
                a, b = pred - pred.mean(), t - t.mean()
                d = np.sqrt((a * a).sum() * (b * b).sum())
                if d > 0:
                    rs.append(float((a * b).sum() / d))
            med = float(np.median(rs)) if rs else -1
            if med > best[1]:
                best = (w, med)
        print(
            f"[{ctx}] dev-fitted w={best[0]:.2f} -> median r {best[1]:.3f} "
            f"(delta-only rows {len(rows)})"
        )


@app.local_entrypoint()
def main(build_only: bool = False, diag_only: bool = True):
    if build_only:
        build.remote()
    if diag_only:
        diag.remote()
