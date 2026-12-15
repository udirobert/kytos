"""Static enforcement for the pinned cell-eval2 vcc2026 metric contract.

These tests are deliberately lightweight. They do not import the scorer; they
make sure every local artifact that speaks for the scorer is speaking about the
same pinned contract.
"""

from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kytos import metric_contract as mc  # noqa: E402


def _read(path: str) -> str:
    return (ROOT / path).read_text()


def test_document_declares_the_pin_and_all_six_members():
    doc = _read("docs/metric-contract.md")
    assert mc.CELL_EVAL2_REVISION in doc
    assert mc.CELL_EVAL2_VERSION in doc
    assert mc.PDEX_VERSION in doc
    for metric in mc.SCORED_METRICS:
        assert metric in doc


def test_smoke_harness_pin_and_metric_list_match_contract():
    source = _read("tools/check_cell_eval2_contract.py")
    tree = ast.parse(source)
    expected = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "EXPECTED_VCC2026" for t in node.targets
        ):
            expected = ast.literal_eval(node.value)
    assert expected is not None
    assert set(expected) == set(mc.SCORED_METRICS)
    assert f'"{mc.CELL_EVAL2_REVISION}"' in source
    assert '"0.16.0"' in source


def test_modal_cell_scorer_uses_the_same_pin_and_preset():
    source = _read("tools/modal_k207_cell_score.py")
    assert f'CELL_EVAL2_PIN = "{mc.CELL_EVAL2_REVISION}"' in source
    assert re.search(r'PRESET\s*=\s*["\']vcc2026["\']', source)
    assert "pdex==0.3.0" in source


def test_contract_doc_preserves_the_unfloored_scoring_rule():
    doc = _read("docs/metric-contract.md")
    assert "unfloored below zero" in doc
    assert "must never be called an official" in doc
    for metric in sorted(mc.UNFLOORED_SCORED_METRICS):
        assert metric in doc
    # The legacy compatibility scorer's hard zero clip must not be described as
    # the vcc2026 competition path.
    assert "legacy hard-coded `max(0, score)`" in doc
    assert "`score_metrics`/real-bundle path" in doc


def test_scoring_policy_constants_encode_the_pin():
    assert set(mc.SCORING_POLICIES) == set(mc.SCORED_METRICS)
    for metric in mc.UNFLOORED_SCORED_METRICS:
        assert mc.SCORING_POLICIES[metric]["clamp_low"] is None
        assert mc.SCORING_POLICIES[metric]["metric_min"] == 0.0
    assert mc.SCORING_POLICIES[mc.EXPR_MSE_SCORED]["clamp_low"] == 0.0
    assert mc.SCORING_POLICIES[mc.EXPR_MSE_SCORED]["clamp_high"] == 1.0
    assert mc.SCORING_POLICIES[mc.LFC_NMAE]["clamp_low"] == -6.0


def test_expression_metric_names_cannot_be_conflated():
    assert mc.EXPR_MSE_SCORED == "expr_mse_unbiased_capped_norm"
    assert mc.EXPR_MSE_DIAGNOSTIC == "expr_mse_unbiased"
    assert mc.EXPR_MSE_SCORED != mc.EXPR_MSE_DIAGNOSTIC
    assert mc.SHORT_TO_RAW["mse"] == mc.EXPR_MSE_DIAGNOSTIC
    assert mc.SHORT_TO_RAW["mse_norm"] == mc.EXPR_MSE_SCORED


def test_anchor_files_reference_the_pinned_scorer():
    for ctx in mc.ANCHOR_CONTEXTS:
        path = ROOT / "experiments" / "anchors" / f"{ctx}-cell-vcc2026.json"
        anchor = json.loads(path.read_text())
        assert mc.CELL_EVAL2_REVISION in anchor["scorer"]
        assert "vcc2026" in anchor["scorer"]


def test_policy_mean_requires_exactly_the_six_scored_members():
    spans = {
        mc.PDS: 0.5,
        mc.FID: 0.5,
        mc.REACH: 0.5,
        mc.JACCARD: 0.5,
        mc.LFC_NMAE: 0.5,
        mc.EXPR_MSE_SCORED: 0.5,
    }
    assert abs(mc.policy_mean(spans) - 0.5) < 1e-12
    for metric in mc.SCORED_METRICS:
        incomplete = dict(spans)
        incomplete.pop(metric)
        try:
            mc.policy_mean(incomplete)
        except ValueError as exc:
            assert "exactly the six" in str(exc)
        else:
            raise AssertionError(f"policy_mean accepted a missing {metric}")


def test_replicate_scale_linear_core_matches_local_span_arithmetic():
    """Fixture-level scorer semantics pinned from score_one at the scorer revision.

    With a measured baseline ``b`` and measured replicate ``r`` installed as the
    scoring anchor, the official linear core is ``(u-b)/(r-b)`` for both
    directions. These samples exercise above-floor, below-floor, and worse-than-
    zero behavior without needing the large scorer bundle.
    """
    samples = [
        (mc.PDS, 0.70, 0.50, 0.90),
        (mc.FID, 0.20, 0.05, 0.80),
        (mc.REACH, 0.01, 0.10, 0.95),
        (mc.JACCARD, 0.00, 0.15, 0.40),
        (mc.LFC_NMAE, 1.20, 1.00, 0.50),
        (mc.EXPR_MSE_SCORED, 1.10, 1.00, 0.20),
    ]
    for metric, user, base, replicate in samples:
        if metric in mc.LOWER_IS_BETTER:
            official = 1.0 - ((user - replicate) / (base - replicate))
        else:
            official = (user - base) / (replicate - base)
        assert abs(official - mc.span(user, base, replicate)) < 1e-12


def test_negative_replicate_scale_scores_are_not_zero_clipped_for_bounded_members():
    # u=0, b=0.5, r=0.9 is a below-floor but valid bounded-member outcome. The
    # real policy must carry it as -1.25, not the compatibility scorer's zero.
    x = mc.span(0.0, 0.5, 0.9)
    assert x == -1.25
    for metric in sorted(mc.UNFLOORED_SCORED_METRICS):
        assert mc.scored_member_from_span(metric, x) == -1.25
    assert mc.scored_member_from_span(mc.LFC_NMAE, -8.0) == -6.0
    assert mc.scored_member_from_span(mc.EXPR_MSE_SCORED, -1.0) == 0.0
