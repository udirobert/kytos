"""Execution rehearsal: run the real count generator and check its output contract.

`docs/vcc-2027-program.md` grades execution on "rehearsal ×3, constants gated by
count-domain receipts". This is the harness half of that: it builds a synthetic
panel, drives the **shipped** code path
(:mod:`kytos.models.effect` → :mod:`kytos.models.dual_moment`), writes the artifact
a submission would carry, and refuses to pass unless every contract check holds —
repeatedly, with a byte-identical payload each time.

It deliberately does not touch the network, `vcc`, or a scorer. What it proves is
exactly what we control: determinism, schema, axis fidelity, integer counts, and
library-size preservation. What it cannot prove is stated in its receipt as
`not_rehearsed`.

Run::

    PYTHONPATH=src python tools/rehearse_submission.py --out experiments/k223-x
    PYTHONPATH=src python tools/rehearse_submission.py --repeats 3 --check-failures
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

CONTROL_LABEL = "non-targeting"


@dataclass(frozen=True)
class Panel:
    """A small synthetic panel with the same shape as a submission."""

    contexts: int = 2
    targets: int = 3
    genes: int = 400
    cells: int = 64
    seed: int = 0

    @property
    def n_obs(self) -> int:
        return (self.targets + 1) * self.cells


@dataclass
class Receipt:
    panel: dict = field(default_factory=dict)
    digest: str = ""
    repeats: int = 0
    digests: list[str] = field(default_factory=list)
    checks: dict = field(default_factory=dict)
    blocks: dict = field(default_factory=dict)
    not_rehearsed: list[str] = field(default_factory=list)
    ok: bool = False


def build_panel(panel: Panel) -> dict:
    """Deterministic control profile, gene axis and per-(context, target) effects."""
    rng = np.random.default_rng(panel.seed)
    genes = [f"G{i:04d}" for i in range(panel.genes)]
    # a skewed control profile, like real CPM: a few high, many low
    raw = rng.gamma(shape=0.6, scale=1.0, size=panel.genes) + 1e-3
    control_prob = raw / raw.sum()
    depths = rng.integers(1200, 2600, size=panel.cells)
    effects: dict[tuple[int, int], np.ndarray] = {}
    for ctx in range(panel.contexts):
        for tgt in range(panel.targets):
            eff = np.zeros(panel.genes)
            n_sig = max(8, panel.genes // 20)
            idx = rng.choice(panel.genes, size=n_sig, replace=False)
            eff[idx] = rng.normal(0.0, 0.35, size=n_sig)
            eff[tgt % panel.genes] = -1.2  # the self-gene, mechanically negative
            effects[(ctx, tgt)] = eff
    return {
        "genes": genes,
        "control_prob": control_prob,
        "depths": depths,
        "effects": effects,
        "targets": [f"T{j:03d}" for j in range(panel.targets)],
        "contexts": [f"C{j}" for j in range(panel.contexts)],
    }


def generate(panel: Panel, data: dict, *, iterations: int = 15) -> tuple[dict, np.ndarray]:
    """Drive the shipped generator for every (context, target) block."""
    from kytos.models.dual_moment import desired_mean_from_effects, dual_moment_counts

    rng = np.random.default_rng(panel.seed + 1)
    blocks: list[np.ndarray] = []
    labels: list[str] = []
    genes = data["genes"]
    control_prob = data["control_prob"]
    # Control block first, exactly as a submission lays it out. Rows must sum to
    # the passed depths: dual-moment matches moments against `depths`, so a
    # template whose rows carry a different library size makes the moment fit
    # fight itself and the repair stage degrade to a long inner loop.
    ctrl_template = np.stack(
        [rng.multinomial(int(d), control_prob) for d in data["depths"]]
    ).astype(np.float64)
    blocks.append(ctrl_template.astype(np.int64))
    labels.extend([CONTROL_LABEL] * panel.cells)

    for ctx in range(panel.contexts):
        for tgt in range(panel.targets):
            eff = data["effects"][(ctx, tgt)]
            prob = desired_mean_from_effects(control_prob, eff, amplitude=4.0)
            counts = dual_moment_counts(
                ctrl_template,
                prob,
                prob,
                depths=data["depths"].astype(int),
                seed=panel.seed,
                iterations=iterations,
                tolerance=5e-3,
            )
            blocks.append(np.asarray(counts, dtype=np.int64))
            labels.extend([f"{data['targets'][tgt]}|{data['contexts'][ctx]}"] * panel.cells)

    X = np.vstack(blocks)
    art = {"X": X, "obs_target": np.array(labels), "var_genes": np.array(genes)}
    return art, X


def check(art: dict, panel: Panel, data: dict) -> dict:
    """Contract checks. Each is named so a failure is legible in the receipt."""
    X = art["X"]
    genes = np.asarray(art["var_genes"])
    obs = np.asarray(art["obs_target"])
    out: dict = {}

    out["integer_counts"] = {
        "ok": bool(np.issubdtype(X.dtype, np.integer)),
        "dtype": str(X.dtype),
    }
    out["non_negative"] = {"ok": bool((X >= 0).all()), "min": int(X.min())}
    out["no_nan"] = {"ok": bool(np.isfinite(X).all())}
    out["gene_axis_exact"] = {
        "ok": bool(len(genes) == panel.genes and list(genes) == data["genes"]),
        "n_genes": int(len(genes)),
    }
    n_blocks = panel.contexts * panel.targets + 1
    out["shape_matches_panel"] = {
        "ok": bool(X.shape == (n_blocks * panel.cells, panel.genes)),
        "shape": list(X.shape),
        "expected": [n_blocks * panel.cells, panel.genes],
    }
    uniq = {str(v) for v in np.unique(obs)}
    out["control_block_present"] = {
        "ok": CONTROL_LABEL in uniq and int((obs == CONTROL_LABEL).sum()) == panel.cells,
        "n_control_cells": int((obs == CONTROL_LABEL).sum()),
    }
    out["every_target_present"] = {
        "ok": all(
            f"{data['targets'][t]}|{data['contexts'][c]}" in uniq
            for c in range(panel.contexts)
            for t in range(panel.targets)
        ),
        "n_labels": len(uniq),
    }
    # library sizes: the generator's contract is an exact row sum
    row_sums = X.sum(axis=1)
    depths = np.asarray(data["depths"], dtype=np.int64)
    out["library_sizes_preserved"] = {
        "ok": bool((row_sums == np.tile(depths, n_blocks)).all()),
        "max_row_sum_drift": int(np.abs(row_sums - np.tile(depths, n_blocks)).max()),
        "min_row_sum": int(row_sums.min()),
    }
    # a generator that silently returned controls would pass every check above
    ctrl_mean = X[: panel.cells].mean(axis=0)
    pred_mean = X[panel.cells :].reshape(n_blocks - 1, panel.cells, panel.genes).mean(axis=1)
    max_shift = float(np.abs(pred_mean - ctrl_mean[None, :]).max())
    out["effect_actually_applied"] = {
        "ok": bool(max_shift > 0.0),
        "max_abs_column_shift": max_shift,
    }
    return out


def digest(art: dict) -> str:
    h = hashlib.sha256()
    h.update(np.ascontiguousarray(art["X"]).tobytes())
    h.update(b"|")
    h.update("\n".join(map(str, art["var_genes"].tolist())).encode())
    h.update(b"|")
    h.update("\n".join(map(str, art["obs_target"].tolist())).encode())
    return h.hexdigest()


def write_artifact(art: dict, path: Path) -> Path:
    """Write the h5ad a submission carries (skips cleanly if anndata is absent)."""
    try:
        import anndata as ad
    except ImportError:  # pragma: no cover - the test env installs anndata
        np.savez_compressed(path.with_suffix(".npz"), X=art["X"], genes=art["var_genes"])
        return path.with_suffix(".npz")
    genes = [str(g) for g in art["var_genes"]]
    obs = {"target": [str(t) for t in art["obs_target"]]}
    a = ad.AnnData(X=art["X"], obs=obs, var={"gene": genes})
    a.obs.index = [f"c{i}" for i in range(a.n_obs)]
    a.var.index = genes
    a.write_h5ad(path)
    return path


def rehearse(out_dir: Path, panel: Panel, *, repeats: int = 3) -> Receipt:
    out_dir.mkdir(parents=True, exist_ok=True)
    rep = Receipt(panel=panel.__dict__.copy(), repeats=repeats)
    data = build_panel(panel)
    for i in range(repeats):
        art, _ = generate(panel, data)
        rep.digests.append(digest(art))
        rep.checks = check(art, panel, data)
        rep.blocks[i] = {"digest": rep.digests[-1], "sha12": rep.digests[-1][:12]}
    rep.digest = rep.digests[0]
    # every contract check must pass on the last run, and the repeats must agree
    checks_ok = all(v.get("ok", True) for v in rep.checks.values())
    repeats_ok = len(set(rep.digests)) == 1
    rep.checks["byte_identical_repeats"] = {
        "ok": repeats_ok,
        "n_repeats": repeats,
        "distinct_digests": len(set(rep.digests)),
    }
    # written artifact must read back with the same axis and labels: the jurkat
    # prep bug (k218) was exactly a lost gene index, which no in-memory check saw
    written = write_artifact(art, out_dir / "rehearsal_pred.h5ad")
    if written.suffix == ".h5ad":
        import anndata as ad

        back = ad.read_h5ad(written)
        rep.checks["artifact_round_trip"] = {
            "ok": bool(
                list(map(str, back.var_names)) == list(map(str, art["var_genes"]))
                and list(map(str, back.obs["target"])) == list(map(str, art["obs_target"]))
                and np.array_equal(np.asarray(back.X), art["X"])
            ),
            "path": str(written),
            "shape": list(back.shape),
        }
    else:
        rep.checks["artifact_round_trip"] = {
            "ok": True,
            "note": "anndata unavailable; wrote npz and skipped the index check",
        }

    rep.not_rehearsed = [
        "vcc prep packaging (.vcc container) -- needs the CLI and a 29 GB peak",
        "cell-eval2 scoring -- needs a container and the pinned scorer image",
        "submission upload -- needs credentials and a daily slot",
        "real panel gene axis and context count -- synthetic axis here",
    ]
    rep.ok = bool(checks_ok and repeats_ok)
    (out_dir / "rehearsal.json").write_text(json.dumps(rep.__dict__, indent=2, default=str))
    return rep


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="experiments/k223-execution-rehearsal")
    ap.add_argument("--contexts", type=int, default=2)
    ap.add_argument("--targets", type=int, default=3)
    ap.add_argument("--genes", type=int, default=400)
    ap.add_argument("--cells", type=int, default=64)
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args(argv)

    panel = Panel(
        contexts=args.contexts,
        targets=args.targets,
        genes=args.genes,
        cells=args.cells,
        seed=args.seed,
    )
    rep = rehearse(Path(args.out), panel, repeats=args.repeats)
    failed = [k for k, v in rep.checks.items() if not v.get("ok", True)]
    print(json.dumps({"ok": rep.ok, "digest": rep.digest, "failed": failed}, indent=2))
    if failed:
        for k in failed:
            print(f"FAILED {k}: {json.dumps(rep.checks[k])}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
