"""Analyze the k222 normalized cross-context transfer matrix.

Reads the small scorer receipts downloaded from the Modal volume, span-normalizes
raw means against the schema-v2 anchors, ranks each target row, and evaluates the
three predictions filed in ``experiments/k222-transfer-matrix/PREDECLARED.md``.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kytos import metric_contract as mc  # noqa: E402

TARGETS = ("k562", "rpe1", "jurkat", "hepg2")
PANEL_DONORS = frozenset(TARGETS)
NEGATIVE_DONORS = frozenset({"hek293t", "hct116"})
DONOR_ORDER = ("k562", "rpe1", "jurkat", "hepg2", "hek293t", "hct116")
MIN_RANK_COVERAGE = 50
EXPECTED_N_TARGETS = 150


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text())


def receipt_metrics(payload: dict[str, Any]) -> dict[str, float]:
    metrics = payload.get("metrics") or {}
    return {str(k): float(v) for k, v in metrics.items() if k != "statistic"}


def result_filename(target: str, donor: str) -> str:
    return f"result-{target}-x-{donor}.json"


def analyze_receipt(path: Path, anchor: dict[str, Any]) -> dict[str, Any]:
    payload = load_json(path)
    raw = receipt_metrics(payload)
    spans = mc.span_map(raw, anchor)
    scaling = payload.get("donor_scaling") or {}
    return {
        "status": payload.get("status"),
        "returncode": payload.get("returncode"),
        "target": payload.get("context"),
        "donor": payload.get("donor"),
        "n_scored": payload.get("n_targets"),
        "coverage_fraction": None
        if payload.get("n_targets") is None
        else float(payload["n_targets"]) / EXPECTED_N_TARGETS,
        "rank_eligible": (payload.get("n_targets") or 0) >= MIN_RANK_COVERAGE,
        "raw": raw,
        "span": spans,
        "signed_span_mean": sum(spans.values()) / len(spans) if spans else None,
        "policy_mean": mc.policy_mean(spans) if spans else None,
        "scaling": {
            "policy": scaling.get("policy"),
            "n_scaled": scaling.get("n_scaled"),
            "n_failed": scaling.get("n_failed"),
            "failure_counts": scaling.get("failure_counts"),
            "factor_median": scaling.get("factor_median"),
            "factor_min": scaling.get("factor_min"),
            "factor_max": scaling.get("factor_max"),
            "overlap_median": scaling.get("overlap_median"),
        },
        "receipt": str(path),
    }


def load_cells(results_dir: Path, anchors_dir: Path) -> list[dict[str, Any]]:
    cells = []
    missing = []
    for target in TARGETS:
        anchor = load_json(anchors_dir / f"{target}-cell-vcc2026.json")
        for donor in DONOR_ORDER:
            if donor == target:
                continue
            path = results_dir / result_filename(target, donor)
            if not path.is_file():
                missing.append(str(path))
                continue
            cell = analyze_receipt(path, anchor)
            if cell["target"] != target or cell["donor"] != donor:
                raise ValueError(f"receipt identity mismatch in {path}")
            cells.append(cell)
    if missing:
        raise FileNotFoundError("missing matrix receipts: " + ", ".join(missing))
    return cells


def _eligible(row_cells: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [c for c in row_cells if c["rank_eligible"] and c["policy_mean"] is not None]


def evaluate_rows(
    cells: list[dict[str, Any]], anchors: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    rows = {}
    for target in TARGETS:
        row_cells = [c for c in cells if c["target"] == target]
        eligible = _eligible(row_cells)
        ranked = sorted(eligible, key=lambda c: (-c["policy_mean"], DONOR_ORDER.index(c["donor"])))
        pooled = anchors[target]["spans"]["u-2p0"]["policy_mean"]
        rows[target] = {
            "pooled_reference_arm": "u-2p0",
            "pooled_policy_mean": float(pooled),
            "ranked_donors": [
                {
                    "donor": c["donor"],
                    "policy_mean": c["policy_mean"],
                    "signed_span_mean": c["signed_span_mean"],
                    "n_scored": c["n_scored"],
                    "margin_below_pooled": float(pooled) - c["policy_mean"],
                }
                for c in ranked
            ],
            "under_covered": [
                {"donor": c["donor"], "n_scored": c["n_scored"]}
                for c in row_cells
                if not c["rank_eligible"]
            ],
        }
    return rows


def evaluate_predictions(rows: dict[str, Any]) -> list[dict[str, Any]]:
    p1_rows = {}
    p1_successes = 0
    p1_near_misses = 0
    for target, row in rows.items():
        pooled = row["pooled_policy_mean"]
        singles = [
            x for x in row["ranked_donors"] if x["donor"] in PANEL_DONORS and x["donor"] != target
        ]
        if not singles:
            p1_rows[target] = {"evaluable": False}
            continue
        best = max(x["policy_mean"] for x in singles)
        margin = pooled - best
        success = margin >= 0.04
        near = best >= pooled - 0.01
        p1_successes += int(success)
        p1_near_misses += int(near)
        p1_rows[target] = {
            "evaluable": True,
            "best_single": best,
            "margin_pooled_minus_best_single": margin,
            "abs_difference_from_pooled": abs(margin),
            "success_at_0p04": success,
            # The filed phrase "lands within 0.01" is ambiguous when a donor
            # exceeds the pooled arm. `near` is the one-sided scientific reading:
            # not more than 0.01 worse, which includes being better.
            "single_within_0p01": near,
            "single_abs_within_0p01": abs(margin) <= 0.01,
        }
    p1_outcome = (
        "held"
        if p1_successes >= 3
        else "falsified"
        if p1_near_misses >= 2
        else "not-held-inconclusive"
    )

    p2_rows = {}
    p2_count = 0
    for target in ("rpe1", "jurkat", "hepg2"):
        row = rows[target]
        singles = [
            x for x in row["ranked_donors"] if x["donor"] in PANEL_DONORS and x["donor"] != target
        ]
        top = singles[0]["donor"] if singles else None
        p2_count += int(top == "k562")
        p2_rows[target] = {"top_single_donor": top}
    p2_outcome = "held" if p2_count >= 2 else "falsified"

    p3_rows = {}
    p3_all_clear = True
    p3_any_near = False
    p3_complete = True
    worst_deficit = None
    for target, row in rows.items():
        pooled = row["pooled_policy_mean"]
        entries = {}
        for x in row["ranked_donors"]:
            if x["donor"] not in NEGATIVE_DONORS:
                continue
            deficit = pooled - x["policy_mean"]
            entries[x["donor"]] = {
                "policy_mean": x["policy_mean"],
                "deficit_below_pooled": deficit,
                "at_least_0p05_below": deficit >= 0.05,
            }
            p3_all_clear &= deficit >= 0.05
            p3_any_near |= deficit < 0.05
            worst_deficit = deficit if worst_deficit is None else min(worst_deficit, deficit)
        p3_complete &= set(entries) == set(NEGATIVE_DONORS)
        p3_rows[target] = entries
    if not p3_complete:
        p3_outcome = "unevaluable-under-covered"
    else:
        p3_outcome = "held" if p3_all_clear else "falsified"

    return [
        {
            "id": "P1",
            "outcome": p1_outcome,
            "success_rows_at_0p04": p1_successes,
            "rows_with_single_within_0p01": p1_near_misses,
            "detail": p1_rows,
        },
        {
            "id": "P2",
            "outcome": p2_outcome,
            "rows_where_k562_top_single": p2_count,
            "detail": p2_rows,
        },
        {
            "id": "P3",
            "outcome": p3_outcome,
            "worst_negative_control_deficit": worst_deficit,
            "detail": p3_rows,
        },
    ]


def analyze(results_dir: Path, anchors_dir: Path) -> dict[str, Any]:
    anchors = {target: load_json(anchors_dir / f"{target}-cell-vcc2026.json") for target in TARGETS}
    cells = load_cells(results_dir, anchors_dir)
    rows = evaluate_rows(cells, anchors)
    return {
        "run_id": "k222-transfer-matrix",
        "parameterization": {
            "interface": "dense",
            "amplitude": 2.0,
            "n_targets_per_row": EXPECTED_N_TARGETS,
            "donor_scaling": "targetwise_l2_norm_to_pooled_l1_lfc",
            "one_lfc_kind_per_donor": True,
        },
        "cells": cells,
        "rows": rows,
        "predictions": evaluate_predictions(rows),
    }


def markdown_table(report: dict[str, Any]) -> str:
    lines = [
        "| target | donor | policy mean | signed mean | n | margin below pooled |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for target in TARGETS:
        row = report["rows"][target]
        for x in row["ranked_donors"]:
            lines.append(
                f"| {target} | {x['donor']} | {x['policy_mean']:.4f} | "
                f"{x['signed_span_mean']:.4f} | {x['n_scored']} | {x['margin_below_pooled']:.4f} |"
            )
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--results-dir",
        type=Path,
        default=ROOT / "experiments" / "k222-transfer-matrix" / "remote-results",
    )
    parser.add_argument("--anchors-dir", type=Path, default=ROOT / "experiments" / "anchors")
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)

    report = analyze(args.results_dir, args.anchors_dir)
    text = json.dumps(report, indent=2, sort_keys=True)
    if args.out:
        args.out.write_text(text + "\n")
    print(text)
    print("\n" + markdown_table(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
