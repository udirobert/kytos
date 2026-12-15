"""Golden-arm reference checks for the pinned k562 cell-level harness."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

import check_golden_arm  # noqa: E402
from kytos import metric_contract as mc  # noqa: E402

REFERENCE = ROOT / "experiments" / "anchors" / "k562-golden-arm-vcc2026.json"
SOURCE = ROOT / "experiments" / "k212-de-sign-gate" / "arms" / "result-base.json"


def _reference() -> dict:
    return json.loads(REFERENCE.read_text())


def test_golden_reference_is_pinned_to_the_metric_contract():
    ref = _reference()
    contract = ref["contract"]
    assert contract["revision"] == mc.CELL_EVAL2_REVISION
    assert contract["package_version"] == mc.CELL_EVAL2_VERSION
    assert contract["pdex"] == mc.PDEX_VERSION
    assert contract["preset"] == "vcc2026"
    assert mc.EXPR_MSE_SCORED in ref["metrics"]
    assert mc.EXPR_MSE_DIAGNOSTIC in ref["metrics"]


def test_golden_reference_digest_is_self_consistent():
    ref = _reference()
    metric_blob = json.dumps(
        ref["metrics"], sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()
    assert hashlib.sha256(metric_blob).hexdigest() == ref["metrics_sha256"]


def test_golden_reference_exactly_matches_its_tracked_source_receipt():
    report = check_golden_arm.compare(SOURCE, REFERENCE, 0.0)
    assert report["ok"], report["failures"]
    assert report["max_abs_metric_diff"] == 0.0


def test_golden_checker_detects_metric_drift(tmp_path):
    cand = json.loads(SOURCE.read_text())
    cand["metrics"]["pds_cosine"] = str(float(cand["metrics"]["pds_cosine"]) + 1e-9)
    path = tmp_path / "drifted-result.json"
    path.write_text(json.dumps(cand))
    report = check_golden_arm.compare(path, REFERENCE, 1e-12)
    assert not report["ok"]
    assert any("pds_cosine" in failure for failure in report["failures"])


def test_golden_checker_detects_arm_recipe_drift(tmp_path):
    cand = json.loads(SOURCE.read_text())
    cand["amp"] = 3.0
    path = tmp_path / "wrong-arm-result.json"
    path.write_text(json.dumps(cand))
    report = check_golden_arm.compare(path, REFERENCE, 1e-12)
    assert not report["ok"]
    assert any("arm parameter amp" in failure for failure in report["failures"])
