"""Compare a rerun of the k562 golden arm with its pinned scorer reference.

The reference is `experiments/anchors/k562-golden-arm-vcc2026.json`, extracted
from the tracked k212 `result-base.json` receipt. A candidate is expected to be
the same shape as the Modal runner's `result.json`: a mapping with `context`,
arm parameters, `n_targets`, `targets`, and a `metrics` row.

Usage::

    python tools/check_golden_arm.py path/to/result.json
    python tools/check_golden_arm.py path/to/result.json --tolerance 1e-12

This utility is dependency-free. It does not run the scorer; it verifies that a
scorer rerun reproduces the pinned golden output.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REFERENCE = ROOT / "experiments" / "anchors" / "k562-golden-arm-vcc2026.json"


def _float(value, key: str) -> float:
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"metric {key!r} is not numeric: {value!r}") from exc


def compare(candidate_path: Path, reference_path: Path, tolerance: float) -> dict:
    ref = json.loads(reference_path.read_text())
    cand = json.loads(candidate_path.read_text())
    failures = []
    warnings = []

    if cand.get("context") != ref["context"]:
        failures.append(f"context: expected {ref['context']!r}, got {cand.get('context')!r}")
    if int(cand.get("n_targets", -1)) != int(ref["sample"]["n_targets"]):
        failures.append(
            f"n_targets: expected {ref['sample']['n_targets']}, got {cand.get('n_targets')}"
        )

    targets = cand.get("targets")
    if isinstance(targets, list):
        digest = hashlib.sha256("\n".join(map(str, targets)).encode()).hexdigest()
        if digest != ref["sample"]["targets_sha256"]:
            failures.append("target list digest differs from the golden sample")
    else:
        failures.append("candidate has no target list")

    for key, expected in ref["arm"].items():
        if key == "name":
            continue
        if cand.get(key) != expected:
            failures.append(f"arm parameter {key}: expected {expected!r}, got {cand.get(key)!r}")

    metrics = cand.get("metrics") or {}
    diffs = {}
    for key, expected in ref["metrics"].items():
        if key not in metrics:
            failures.append(f"missing metric {key}")
            continue
        try:
            actual = _float(metrics[key], key)
        except ValueError as exc:
            failures.append(str(exc))
            continue
        if not math.isfinite(actual) or not math.isfinite(float(expected)):
            if actual != expected:
                failures.append(f"{key}: expected {expected!r}, got {actual!r}")
            continue
        diff = abs(actual - float(expected))
        diffs[key] = diff
        if diff > tolerance:
            failures.append(f"{key}: expected {expected!r}, got {actual!r} (diff {diff:.3g})")

    return {
        "ok": not failures,
        "candidate": str(candidate_path),
        "reference": str(reference_path),
        "tolerance": tolerance,
        "failures": failures,
        "warnings": warnings,
        "max_abs_metric_diff": max(diffs.values(), default=None),
        "metric_diffs": diffs,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--reference", type=Path, default=DEFAULT_REFERENCE)
    parser.add_argument("--tolerance", type=float, default=None)
    args = parser.parse_args(argv)

    ref = json.loads(args.reference.read_text())
    tolerance = args.tolerance
    if tolerance is None:
        tolerance = float(ref.get("comparison_tolerance", 1e-12))
    report = compare(args.candidate, args.reference, tolerance)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
