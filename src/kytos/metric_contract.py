"""Canonical cell-eval2/vcc2026 metric contract constants.

This module is deliberately dependency-free: the contract tests must be able to
run in the lightweight Observatory environment as well as in the full scientific
environment. The prose definitions and change-control rules live in
``docs/metric-contract.md``.
"""

from __future__ import annotations

from typing import Any

CELL_EVAL2_REPOSITORY = "https://github.com/ArcInstitute/cell-eval2"
CELL_EVAL2_REVISION = "5e64833518a6603a0301cbe28185d49c30f4a986"
CELL_EVAL2_VERSION = "0.16.0"
PDEX_VERSION = "0.3.0"
PRESET = "vcc2026"

PDS = "pds_cosine"
EXPR_MSE_SCORED = "expr_mse_unbiased_capped_norm"
EXPR_MSE_DIAGNOSTIC = "expr_mse_unbiased"
FID = "de_wilcoxon_direction_fidelity_yield_raw"
REACH = "de_wilcoxon_direction_reach_raw"
JACCARD = "de_wilcoxon_sig_jaccard"
LFC_NMAE = "de_wilcoxon_lfc_nmae"

SCORED_METRICS = (
    PDS,
    EXPR_MSE_SCORED,
    FID,
    REACH,
    JACCARD,
    LFC_NMAE,
)

# Short names used in anchor files and program tables. `mse` is intentionally
# mapped to the diagnostic uncapped value because that is what the 2026-11-26
# anchor artifacts recorded; docs/metric-contract.md marks this as a migration
# debt rather than silently calling it the scored metric.
SHORT_TO_RAW = {
    "pds": PDS,
    "mse": EXPR_MSE_DIAGNOSTIC,
    "mse_norm": EXPR_MSE_SCORED,
    "fid": FID,
    "reach": REACH,
    "jac": JACCARD,
    "jaccard": JACCARD,
    "nmae": LFC_NMAE,
    "lfc_nmae": LFC_NMAE,
}

RAW_TO_SHORT = {
    PDS: "pds",
    EXPR_MSE_SCORED: "mse_norm",
    EXPR_MSE_DIAGNOSTIC: "mse",
    FID: "fid",
    REACH: "reach",
    JACCARD: "jac",
    LFC_NMAE: "nmae",
}

LOWER_IS_BETTER = frozenset({EXPR_MSE_SCORED, EXPR_MSE_DIAGNOSTIC, LFC_NMAE})
HIGHER_IS_BETTER = frozenset({PDS, FID, REACH, JACCARD})

# Scaled-member policies at the pin. These are scoring policies, not raw-metric
# ranges: the four BOUNDED_UNFLOORED members are [0, 1] as metrics but may make
# negative contributions after baseline/replicate normalization.
SCORING_POLICIES = {
    PDS: {
        "direction": "higher",
        "anchor": 1.0,
        "clamp_low": None,
        "clamp_high": None,
        "metric_min": 0.0,
    },
    EXPR_MSE_SCORED: {
        "direction": "lower",
        "anchor": 0.0,
        "clamp_low": 0.0,
        "clamp_high": 1.0,
    },
    FID: {
        "direction": "higher",
        "anchor": 1.0,
        "clamp_low": None,
        "clamp_high": None,
        "metric_min": 0.0,
    },
    REACH: {
        "direction": "higher",
        "anchor": 1.0,
        "clamp_low": None,
        "clamp_high": None,
        "metric_min": 0.0,
    },
    JACCARD: {
        "direction": "higher",
        "anchor": 1.0,
        "clamp_low": None,
        "clamp_high": None,
        "metric_min": 0.0,
    },
    LFC_NMAE: {
        "direction": "lower",
        "anchor": 0.0,
        "clamp_low": -6.0,
        "clamp_high": None,
    },
}

UNFLOORED_SCORED_METRICS = frozenset({PDS, FID, REACH, JACCARD})

ANCHOR_SHORT_ORDER = ("pds", "fid", "reach", "jac", "nmae", "mse")

ANCHOR_CONTEXTS = ("k562", "rpe1", "jurkat", "hepg2")

PRESET_INVARIANTS = {
    "control": "non-targeting",
    "control_source": "real",
    "input_type": "counts",
    "max_counts_per_cell": 1_000_000.0,
    "target_sum": 1_000_000.0,
    "bulk_target_sum": 50_000.0,
    "filter_gene_min_cpm_cell": 5.0,
    "de_method": "wilcoxon",
    "de_mean_calc": "arithmetic",
    "de_epsilon": 1e-9,
    "de_fdr_scope": "per_pert",
    "de_p_adj_threshold": 0.05,
    "reach_purity_floor": 0.9,
    "lfc_nmae_min_gate_size": 10,
    "pds_rank_denominator": "n-1",
    "pds_tie_policy": "midrank",
    "pds_exclusion_scope": "panel",
}


def canonical_metric_key(key: str, column_map: dict[str, str] | None = None) -> str:
    """Return the raw scorer-column spelling for a metric key.

    Anchor artifacts have used both raw scorer names and short program names.
    A file-local ``column_map`` wins because it is the artifact's own schema
    declaration; otherwise the canonical short-name table is used.
    """
    if column_map and key in column_map:
        return column_map[key]
    return SHORT_TO_RAW.get(key, key)


def metric_key_map(keys, column_map: dict[str, str] | None = None) -> dict[str, str]:
    """Map a collection of artifact keys to their canonical scorer columns."""
    return {str(k): canonical_metric_key(str(k), column_map) for k in keys}


def span(raw: float, floor: float, ceiling: float) -> float:
    """Span-normalize a metric against a floor/ceiling pair.

    The same signed formula is used for higher- and lower-is-better metrics:
    ``(raw - floor) / (ceiling - floor)``. Negative values mean worse than the
    floor and must be preserved; any zero clipping is a separate display or
    legacy diagnostic transformation, never part of the span itself.
    """
    denominator = ceiling - floor
    if denominator == 0:
        raise ValueError("anchor floor and ceiling are identical")
    return (raw - floor) / denominator


def span_map(raw_metrics: dict[str, Any], anchor: dict[str, Any]) -> dict[str, float]:
    """Compute spans for raw scorer values using a possibly legacy-keyed anchor."""
    column_map = anchor.get("column_map") or {}
    floor = anchor.get("floor") or {}
    out = {}
    for key, floor_value in floor.items():
        canonical = canonical_metric_key(str(key), column_map)
        if canonical not in raw_metrics or key not in (anchor.get("ceiling") or {}):
            continue
        try:
            raw = float(raw_metrics[canonical])
            fl = float(floor_value)
            ce = float(anchor["ceiling"][key])
        except (TypeError, ValueError):
            continue
        out[canonical] = span(raw, fl, ce)
    return out


def numeric_metrics(mapping: dict[str, Any]) -> dict[str, float]:
    """Return only finite-looking numeric metric entries from a mapping."""
    out = {}
    for key, value in mapping.items():
        if isinstance(value, bool):
            continue
        if isinstance(value, (int, float)):
            out[str(key)] = float(value)
    return out


def arm_metric_entries(arm_entry: dict[str, Any]) -> dict[str, float]:
    """Extract the metric/span entries from either legacy arm schema.

    k562 stores ``spans[arm][metric]`` directly. rpe1, jurkat, and hepg2 store
    ``spans[arm]['span'][metric]`` beside summary metadata such as
    ``clipped_mean``. This helper hides only that shape difference; it does not
    canonicalize the metric names.
    """
    if not isinstance(arm_entry, dict):
        return {}
    inner = arm_entry.get("span")
    if isinstance(inner, dict):
        return numeric_metrics(inner)
    return numeric_metrics(arm_entry)


def canonical_arm_metrics(
    arm_entry: dict[str, Any], column_map: dict[str, str] | None = None
) -> dict[str, float]:
    """Extract one arm's metric values with canonical scorer-column keys."""
    entries = arm_metric_entries(arm_entry)
    return {canonical_metric_key(key, column_map): value for key, value in entries.items()}


def canonical_anchor_channels(anchor: dict[str, Any]) -> set[str]:
    """Canonical channels declared by an anchor's floor/ceiling tables."""
    column_map = anchor.get("column_map") or {}
    keys = set((anchor.get("floor") or {}).keys()) & set((anchor.get("ceiling") or {}).keys())
    return {canonical_metric_key(str(key), column_map) for key in keys}


def scored_member_from_span(metric: str, value: float) -> float:
    """Apply the pinned scaled-member policy to one span-like value.

    This helper assumes the input has already been normalized as
    ``(raw - floor) / (ceiling - floor)``. It is not a replacement for the
    official scorer because Kytos's local floor/ceiling are context anchors,
    not the operator's hidden bundle references. It is the correct aggregation
    rule for interpreting those local spans.
    """
    metric = canonical_metric_key(metric)
    if metric not in SCORING_POLICIES:
        raise ValueError(f"{metric!r} is not a scored vcc2026 member")
    x = float(value)
    if metric == EXPR_MSE_SCORED:
        return min(1.0, max(0.0, x))
    if metric == LFC_NMAE:
        return max(-6.0, x)
    return x


def policy_mean(spans: dict[str, float]) -> float:
    """Equal-weight mean of the six scored spans after the pinned member policies.

    Membership is deliberately strict: the pinned scorer raises rather than
    silently reducing the denominator when a reference metric is missing, so the
    local instrument must do the same.
    """
    missing = set(SCORED_METRICS) - set(spans)
    extra = set(spans) - set(SCORED_METRICS)
    if missing or extra:
        parts = []
        if missing:
            parts.append(f"missing {sorted(missing)}")
        if extra:
            parts.append(f"unexpected {sorted(extra)}")
        raise ValueError(
            "policy_mean requires exactly the six scored vcc2026 members: " + "; ".join(parts)
        )
    vals = [scored_member_from_span(metric, spans[metric]) for metric in SCORED_METRICS]
    return sum(vals) / len(vals)
