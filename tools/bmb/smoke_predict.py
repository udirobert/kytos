"""End-to-end smoke test for the BMB bundle adapter.

Fabricates a minimal inputs_dir (controls.h5ad + contract.json) and an
inputs df, then calls final_model/predict.py for one context and asserts
the output contract shape: one row per input, `expr` non-negative vector
on the evidence gene axis, `de_genes` fixed-length ranked list.

Run after package_bundle.py has pulled evidence slices:
  python3 tools/bmb/smoke_predict.py --ctx k562
  python3 tools/bmb/smoke_predict.py --ctx norman   # exercises A_B combos
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

BUNDLE = Path(__file__).resolve().parent / "final_model"
sys.path.insert(0, str(BUNDLE))
import predict as adapter  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ctx", default="k562")
    ap.add_argument("--n", type=int, default=4)
    args = ap.parse_args()

    import anndata as ad

    ev = np.load(BUNDLE / "evidence" / f"{args.ctx}.npz")
    genes = ev["genes"].astype(str)
    targets = ev["targets"].astype(str)
    G = len(genes)

    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        # controls.h5ad: 32 control cells, positive expression, on a
        # shuffled subset of our gene axis (plus extras to test reindex)
        rng = np.random.default_rng(0)
        var = np.concatenate([genes[: G - 10], ["FAKE_GENE_X", "FAKE_GENE_Y"]])
        ctl = ad.AnnData(
            X=rng.lognormal(1.0, 0.3, size=(32, len(var))).astype(np.float32),
            var=pd.DataFrame(index=var),
        )
        ctl.write_h5ad(tdp / "controls.h5ad")
        (tdp / "contract.json").write_text(json.dumps({"dataset": args.ctx}))

        pick = list(rng.choice(targets, min(args.n, len(targets)), replace=False))
        if args.ctx == "norman":
            combo = [t for t in targets if "_" in t][:1]
            if combo:
                pick = combo + pick[: args.n - 1]
        df = pd.DataFrame(
            {
                "dataset": [f"test_{args.ctx}"] * len(pick),
                "perturbation": pick,
            }
        )

        out = adapter.predict(df, tdp)
        assert len(out) == len(df), "row count changed"
        assert "expr" in out.columns and "de_genes" in out.columns
        e0 = np.asarray(out["expr"].iloc[0], dtype=np.float32)
        assert e0.shape == (G,), f"expr len {e0.shape} != {G}"
        assert np.isfinite(e0).all() and (e0 >= 0).all(), "expr non-finite/negative"
        # de_genes is a list-typed output: contract.yaml declares
        # {type: list, items: [{name: gene}], max_items: 50}, and the shape
        # was verified against a real bmb-hub validation loop on 2026-11-24,
        # so each cell is a dict of named scalar arrays, padded to exactly 50.
        for dl in out["de_genes"]:
            assert isinstance(dl, dict) and "gene" in dl, f"de_genes shape {type(dl)}"
            assert len(dl["gene"]) == 50, f"de_genes len {len(dl['gene'])}"
            assert all(isinstance(g, str) for g in dl["gene"]), "de_genes non-str"
        hit = out["expr"].iloc[0]
        print(
            f"OK ctx={args.ctx}: {len(out)} rows, expr[{G}] >=0, "
            f"de_genes[0][:5]={out['de_genes'].iloc[0]['gene'][:5]}, "
            f"expr[0].max={float(np.max(hit)):.3f}"
        )


if __name__ == "__main__":
    main()
