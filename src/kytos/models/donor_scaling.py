"""Donor-unit utilities for the k222 transfer matrix.

The L0 evidence stores do not share a universal effect unit. These helpers make
the two matrix policies explicit and testable: one `lfc_kind` per donor, and a
target-wise magnitude calibration against the pooled public reference.
"""

from __future__ import annotations

from typing import Any

import numpy as np

KIND_POLICY = "max_union_target_coverage_then_store_count_then_kind"
SCALE_POLICY = "targetwise_l2_norm_to_pooled_l1_lfc"


def choose_lfc_kind(store_infos: list[dict[str, Any]]) -> dict[str, Any]:
    """Choose the single `lfc_kind` a donor may use.

    `store_infos` entries must carry `kind` and `coverage` (a set of union-target
    names that store covers). The winning kind is the one with the largest number
    of distinct covered union targets; ties go to the larger store count and then
    to the lexicographically first kind name. The input order is the final stable
    tie-break, so the result is deterministic for a fixed store list.
    """
    if not store_infos:
        raise ValueError("choose_lfc_kind needs at least one store")

    groups: dict[str, dict[str, Any]] = {}
    for i, info in enumerate(store_infos):
        kind = str(info.get("kind") or "?")
        coverage = {str(x) for x in info.get("coverage", set())}
        group = groups.setdefault(kind, {"indices": [], "coverage": set()})
        group["indices"].append(i)
        group["coverage"] |= coverage

    ranked = sorted(
        groups.items(),
        key=lambda item: (-len(item[1]["coverage"]), -len(item[1]["indices"]), item[0]),
    )
    kind, winning = ranked[0]
    selected = set(winning["indices"])
    return {
        "policy": KIND_POLICY,
        "kind": kind,
        "selected_indices": sorted(selected),
        "excluded_indices": [i for i in range(len(store_infos)) if i not in selected],
        "n_union_targets": len(winning["coverage"]),
        "kind_report": {
            k: {
                "n_stores": len(v["indices"]),
                "n_union_targets": len(v["coverage"]),
            }
            for k, v in sorted(groups.items())
        },
    }


def scale_donor_to_reference(
    donor_genes,
    donor_vec,
    reference_genes,
    reference_vec,
    min_overlap: int = 1000,
) -> tuple[np.ndarray | None, dict[str, Any]]:
    """Scale a donor vector to the reference vector's target-wise L2 norm.

    Only genes present in both axes and finite in both vectors enter the norm
    estimate. The returned vector preserves the donor axis and its NaNs; it is
    not truncated to the overlap. Failure returns `(None, meta)` rather than a
    silent fallback, because a missing scale reference is coverage information.
    """
    d_genes = np.asarray(donor_genes).astype(str)
    r_genes = np.asarray(reference_genes).astype(str)
    d_vec = np.asarray(donor_vec, dtype=np.float64)
    r_vec = np.asarray(reference_vec, dtype=np.float64)
    if d_vec.shape[0] != d_genes.shape[0] or r_vec.shape[0] != r_genes.shape[0]:
        raise ValueError("gene axis and effect vector lengths differ")

    dpos = {g: i for i, g in enumerate(d_genes)}
    pairs = [(dpos[g], j) for j, g in enumerate(r_genes) if g in dpos]
    meta: dict[str, Any] = {
        "policy": SCALE_POLICY,
        "min_overlap": int(min_overlap),
        "n_axis_overlap": len(pairs),
    }
    if len(pairs) < min_overlap:
        meta["status"] = "under-covered"
        return None, meta

    di = np.asarray([p[0] for p in pairs], dtype=int)
    ri = np.asarray([p[1] for p in pairs], dtype=int)
    finite = np.isfinite(d_vec[di]) & np.isfinite(r_vec[ri])
    di = di[finite]
    ri = ri[finite]
    meta["n_overlap"] = int(di.size)
    if di.size < min_overlap:
        meta["status"] = "under-covered"
        return None, meta

    donor_norm = float(np.linalg.norm(d_vec[di]))
    reference_norm = float(np.linalg.norm(r_vec[ri]))
    meta["donor_norm"] = donor_norm
    meta["reference_norm"] = reference_norm
    if not np.isfinite(donor_norm) or not np.isfinite(reference_norm):
        meta["status"] = "nonfinite-norm"
        return None, meta
    if donor_norm <= 1e-12 or reference_norm <= 1e-12:
        meta["status"] = "zero-norm"
        return None, meta

    factor = reference_norm / donor_norm
    meta["factor"] = float(factor)
    meta["status"] = "ok"
    return d_vec * factor, meta
