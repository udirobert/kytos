"""Coverage and schema checks for the cell-level anchor artifacts."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from kytos import metric_contract as mc  # noqa: E402

ANCHOR_DIR = ROOT / "experiments" / "anchors"
MIGRATED_CONTEXTS = set(mc.ANCHOR_CONTEXTS)


def _anchor(ctx: str) -> dict:
    return json.loads((ANCHOR_DIR / f"{ctx}-cell-vcc2026.json").read_text())


def _official_channels() -> set[str]:
    return set(mc.SCORED_METRICS)


def test_all_context_anchors_exist_and_declare_contract_metadata():
    for ctx in mc.ANCHOR_CONTEXTS:
        path = ANCHOR_DIR / f"{ctx}-cell-vcc2026.json"
        assert path.exists(), f"missing anchor for {ctx}"
        anchor = json.loads(path.read_text())
        meta = anchor.get("metric_contract") or {}
        assert meta.get("scorer_revision") == mc.CELL_EVAL2_REVISION
        assert meta.get("contract_doc") == "docs/metric-contract.md"
        assert meta.get("scored_expression_metric") == mc.EXPR_MSE_SCORED
        assert meta.get("clipped_mean_is_not_official_score") is True
        assert isinstance(meta.get("signed_spans_complete"), bool)
        assert meta.get("schema_version") == 2
        assert meta.get("recorded_expression_metric") == mc.EXPR_MSE_SCORED


def test_floor_and_ceiling_cover_the_contexts_channels():
    for ctx in mc.ANCHOR_CONTEXTS:
        anchor = _anchor(ctx)
        expected = _official_channels()
        assert mc.canonical_anchor_channels(anchor) == expected, ctx


def test_every_arm_has_the_same_channels_as_the_anchor():
    for ctx in mc.ANCHOR_CONTEXTS:
        anchor = _anchor(ctx)
        column_map = anchor.get("column_map") or {}
        expected = mc.canonical_anchor_channels(anchor)
        assert anchor.get("spans"), ctx
        for arm, entry in anchor["spans"].items():
            got = set(mc.canonical_arm_metrics(entry, column_map))
            assert got == expected, f"{ctx}/{arm}: missing {sorted(expected - got)}"


def test_signed_spans_metadata_matches_schema_version():
    for ctx in mc.ANCHOR_CONTEXTS:
        anchor = _anchor(ctx)
        meta = anchor["metric_contract"]
        assert meta.get("schema_version") == 2
        assert meta["signed_spans_complete"] is True
        for entry in anchor["spans"].values():
            assert "signed_span_mean" in entry
            assert "policy_mean" in entry


def test_migrated_signed_and_policy_means_are_exact_arithmetic():
    for ctx in sorted(MIGRATED_CONTEXTS):
        anchor = _anchor(ctx)
        column_map = anchor.get("column_map") or {}
        for arm, entry in anchor["spans"].items():
            spans = mc.canonical_arm_metrics(entry, column_map)
            signed = sum(spans.values()) / len(spans)
            policy = mc.policy_mean(spans)
            assert abs(entry["signed_span_mean"] - signed) < 1e-12, (ctx, arm)
            assert abs(entry["policy_mean"] - policy) < 1e-12, (ctx, arm)


def test_k562_invalid_legacy_average_was_removed_by_the_v2_migration():
    anchor = _anchor("k562")
    assert "reconstructed_vcc2026_average" not in anchor
    assert "legacy_unclipped_mean" not in anchor
    assert any("invalid zero-clipped aggregate" in c for c in anchor.get("caveats", []))
    assert anchor["metric_contract"]["recorded_expression_metric"] == mc.EXPR_MSE_SCORED


def test_policy_mean_refuses_the_diagnostic_expression_metric():
    spans = {
        mc.PDS: 0.5,
        mc.FID: 0.5,
        mc.REACH: 0.5,
        mc.JACCARD: 0.5,
        mc.LFC_NMAE: 0.5,
        mc.EXPR_MSE_DIAGNOSTIC: 0.5,
    }
    try:
        mc.policy_mean(spans)
    except ValueError as exc:
        assert "unexpected" in str(exc) and mc.EXPR_MSE_DIAGNOSTIC in str(exc)
    else:
        raise AssertionError("policy_mean accepted a diagnostic metric")


def test_policy_mean_applies_the_pinned_member_policies():
    spans = {
        mc.PDS: -0.25,
        mc.FID: -0.5,
        mc.REACH: -0.75,
        mc.JACCARD: -1.0,
        mc.LFC_NMAE: -8.0,
        mc.EXPR_MSE_SCORED: -2.0,
    }
    # pds/fid/reach/jaccard are unfloored; nmae floors at -6; expression clamps
    # at zero. Mean: (-0.25 -0.5 -0.75 -1 -6 +0) / 6.
    assert abs(mc.policy_mean(spans) - (-8.5 / 6.0)) < 1e-12


def test_k562_golden_arm_metrics_reproduce_the_anchor_spans():
    """Cross-check the k562 base/a90k300 scorer receipts against stored spans.

    The k562 anchor was migrated to full-precision scored-metric spans on
    2026-12-15, so this validates both the raw receipt lineage and the
    normalization arithmetic tightly.
    """
    anchor = _anchor("k562")
    for arm in ("base", "a90k300"):
        receipt = json.loads(
            (ROOT / "experiments" / "k212-de-sign-gate" / "arms" / f"result-{arm}.json").read_text()
        )
        computed = mc.span_map(receipt["metrics"], anchor)
        stored = mc.canonical_arm_metrics(anchor["spans"][arm])
        assert set(computed) == set(stored)
        for metric, value in stored.items():
            assert abs(computed[metric] - value) < 1e-12, (arm, metric, computed[metric], value)


def test_every_schema_v2_arm_names_an_existing_source_receipt():
    for ctx in mc.ANCHOR_CONTEXTS:
        anchor = _anchor(ctx)
        for arm, entry in anchor["spans"].items():
            receipt = entry.get("source_receipt")
            assert receipt, f"{ctx}/{arm} lacks source_receipt"
            assert (ROOT / receipt).is_file(), f"{ctx}/{arm} missing {receipt}"


def test_amplitude_arm_keys_use_canonical_file_tag_spelling():
    import re

    pattern = re.compile(r"^[uw]-\d+p\d+$")
    for ctx in mc.ANCHOR_CONTEXTS:
        anchor = _anchor(ctx)
        for arm in anchor["spans"]:
            if arm.startswith(("u-", "w-")):
                assert pattern.match(arm), f"{ctx}/{arm} is not canonical p-spelling"


def test_base_replicates_the_matching_amplitude_arm_within_float_noise():
    expected = {"k562": "w-4p0", "rpe1": "w-1p0", "jurkat": "w-4p0"}
    for ctx, amp_arm in expected.items():
        anchor = _anchor(ctx)
        for metric, base_value in anchor["spans"]["base"]["span"].items():
            amp_value = anchor["spans"][amp_arm]["span"][metric]
            assert abs(base_value - amp_value) < 1e-12, (ctx, metric, base_value, amp_value)


def test_anchor_lineage_checker_recomputes_every_arm_and_endpoint():
    import check_anchor_lineage

    for ctx in mc.ANCHOR_CONTEXTS:
        report = check_anchor_lineage.check_anchor(ANCHOR_DIR / f"{ctx}-cell-vcc2026.json")
        assert report["ok"], report["failures"]
        assert report["checked_arms"] == len(_anchor(ctx)["spans"])
