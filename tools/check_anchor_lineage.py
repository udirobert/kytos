"""Verify schema-v2 anchors against their source scorer receipts.

The check is deliberately dependency-free. For each context anchor it verifies:

* floor and ceiling values match the receipts named in ``metric_contract``;
* every arm's signed span is exactly the span recomputed from that arm's
  ``source_receipt``;
* ``signed_span_mean`` and ``policy_mean`` match the stored spans.

Usage::

    python tools/check_anchor_lineage.py
    python tools/check_anchor_lineage.py experiments/anchors/k562-cell-vcc2026.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kytos import metric_contract as mc  # noqa: E402

TOLERANCE = 1e-12


def _load(path: Path) -> dict:
    return json.loads(path.read_text())


def _metrics(path: Path) -> dict[str, float]:
    payload = _load(path)
    metrics = payload.get("metrics") or {}
    return {str(k): float(v) for k, v in metrics.items() if k != "statistic"}


def _validate_receipt(path: Path, context: str, failures: list[str], label: str) -> None:
    payload = _load(path)
    if payload.get("status") != "ok":
        failures.append(f"{label}: status is {payload.get('status')!r}, not 'ok'")
    if payload.get("returncode") != 0:
        failures.append(f"{label}: returncode is {payload.get('returncode')!r}, not 0")
    if payload.get("n_targets") != 150:
        failures.append(f"{label}: n_targets is {payload.get('n_targets')!r}, not 150")
    statistic = (payload.get("metrics") or {}).get("statistic")
    if statistic != "mean":
        failures.append(f"{label}: metrics row is {statistic!r}, not 'mean'")
    receipt_context = payload.get("context")
    if receipt_context is not None and receipt_context != context:
        failures.append(f"{label}: context is {receipt_context!r}, not {context!r}")


def check_anchor(path: Path, tolerance: float = TOLERANCE) -> dict:
    anchor = _load(path)
    failures: list[str] = []
    checked_arms = 0
    context = path.name.removesuffix("-cell-vcc2026.json")
    validated_receipts: set[Path] = set()

    for endpoint, key in (("floor_source", "floor"), ("ceiling_source", "ceiling")):
        source = anchor.get("metric_contract", {}).get(endpoint)
        if not source:
            failures.append(f"missing metric_contract.{endpoint}")
            continue
        source_path = ROOT / source
        if not source_path.is_file():
            failures.append(f"missing {endpoint} receipt {source}")
            continue
        if source_path not in validated_receipts:
            _validate_receipt(source_path, context, failures, endpoint)
            validated_receipts.add(source_path)
        metrics = _metrics(source_path)
        for metric in mc.SCORED_METRICS:
            expected = float(anchor[key][metric])
            actual = metrics.get(metric)
            if actual is None:
                failures.append(f"{key} receipt {source} lacks {metric}")
            elif abs(actual - expected) > tolerance:
                failures.append(f"{key}.{metric}: anchor {expected!r}, receipt {actual!r}")

    for arm, entry in (anchor.get("spans") or {}).items():
        receipt = entry.get("source_receipt")
        if not receipt:
            failures.append(f"{arm}: missing source_receipt")
            continue
        receipt_path = ROOT / receipt
        if not receipt_path.is_file():
            failures.append(f"{arm}: missing source receipt {receipt}")
            continue
        if receipt_path not in validated_receipts:
            _validate_receipt(receipt_path, context, failures, arm)
            validated_receipts.add(receipt_path)
        computed = mc.span_map(_metrics(receipt_path), anchor)
        stored = mc.canonical_arm_metrics(entry)
        if set(computed) != set(stored):
            failures.append(
                f"{arm}: metric set differs; computed-only {sorted(set(computed) - set(stored))}, "
                f"stored-only {sorted(set(stored) - set(computed))}"
            )
            continue
        for metric, expected in stored.items():
            actual = computed[metric]
            if abs(actual - expected) > tolerance:
                failures.append(
                    f"{arm}.{metric}: stored span {expected!r}, receipt-derived {actual!r}"
                )
        signed = sum(stored.values()) / len(stored)
        policy = mc.policy_mean(stored)
        if abs(float(entry["signed_span_mean"]) - signed) > tolerance:
            failures.append(f"{arm}: signed_span_mean does not match stored spans")
        if abs(float(entry["policy_mean"]) - policy) > tolerance:
            failures.append(f"{arm}: policy_mean does not match stored spans")
        checked_arms += 1

    return {
        "ok": not failures,
        "anchor": str(path),
        "checked_arms": checked_arms,
        "failures": failures,
        "tolerance": tolerance,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("anchors", type=Path, nargs="*")
    parser.add_argument("--tolerance", type=float, default=TOLERANCE)
    args = parser.parse_args(argv)

    paths = args.anchors or [
        ROOT / "experiments" / "anchors" / f"{ctx}-cell-vcc2026.json" for ctx in mc.ANCHOR_CONTEXTS
    ]
    reports = [check_anchor(path, args.tolerance) for path in paths]
    print(json.dumps(reports if len(reports) > 1 else reports[0], indent=2, sort_keys=True))
    return 0 if all(report["ok"] for report in reports) else 2


if __name__ == "__main__":
    sys.exit(main())
