import json

import pytest

from tools.analyze_k222_matrix import analyze_receipt, evaluate_predictions


def _anchor():
    metrics = {
        "pds_cosine": (0.5, 1.0),
        "expr_mse_unbiased_capped_norm": (1.0, 0.0),
        "de_wilcoxon_direction_fidelity_yield_raw": (0.0, 1.0),
        "de_wilcoxon_direction_reach_raw": (0.0, 1.0),
        "de_wilcoxon_sig_jaccard": (0.0, 1.0),
        "de_wilcoxon_lfc_nmae": (1.0, 0.0),
    }
    return {
        "floor": {k: v[0] for k, v in metrics.items()},
        "ceiling": {k: v[1] for k, v in metrics.items()},
    }


def test_analyze_receipt_computes_spans_and_policy(tmp_path):
    raw = {
        "pds_cosine": "0.75",
        "expr_mse_unbiased_capped_norm": "0.5",
        "de_wilcoxon_direction_fidelity_yield_raw": "0.5",
        "de_wilcoxon_direction_reach_raw": "0.5",
        "de_wilcoxon_sig_jaccard": "0.5",
        "de_wilcoxon_lfc_nmae": "0.5",
    }
    payload = {
        "status": "ok",
        "returncode": 0,
        "context": "k562",
        "donor": "rpe1",
        "n_targets": 150,
        "metrics": {"statistic": "mean", **raw},
        "donor_scaling": {"policy": "x", "n_scaled": 150},
    }
    path = tmp_path / "receipt.json"
    path.write_text(json.dumps(payload))
    out = analyze_receipt(path, _anchor())
    assert out["policy_mean"] == 0.5
    assert out["signed_span_mean"] == 0.5
    assert out["rank_eligible"] is True
    assert set(out["span"]) == set(raw)


def test_prediction_rules_are_filed_thresholds():
    rows = {}
    for target, best_single, negative in [
        ("k562", 0.2, 0.1),
        ("rpe1", 0.2, 0.1),
        ("jurkat", 0.2, 0.1),
        ("hepg2", 0.2, 0.1),
    ]:
        donor_rows = []
        for donor in ("k562", "rpe1", "jurkat", "hepg2"):
            if donor != target:
                donor_rows.append(
                    {
                        "donor": donor,
                        "policy_mean": best_single if donor == "k562" else best_single - 0.1,
                        "signed_span_mean": 0.0,
                        "n_scored": 150,
                        "margin_below_pooled": 0.3 - best_single,
                    }
                )
        donor_rows.extend(
            [
                {
                    "donor": "hek293t",
                    "policy_mean": negative,
                    "signed_span_mean": 0.0,
                    "n_scored": 150,
                    "margin_below_pooled": 0.2,
                },
                {
                    "donor": "hct116",
                    "policy_mean": negative,
                    "signed_span_mean": 0.0,
                    "n_scored": 150,
                    "margin_below_pooled": 0.2,
                },
            ]
        )
        rows[target] = {"pooled_policy_mean": 0.3, "ranked_donors": donor_rows}

    outcomes = {x["id"]: x for x in evaluate_predictions(rows)}
    assert outcomes["P1"]["outcome"] == "held"
    assert outcomes["P1"]["success_rows_at_0p04"] == 4
    assert outcomes["P2"]["outcome"] == "held"
    assert outcomes["P2"]["rows_where_k562_top_single"] == 3
    assert outcomes["P3"]["outcome"] == "held"
    assert outcomes["P3"]["worst_negative_control_deficit"] == pytest.approx(0.2)
