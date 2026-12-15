"""Tests for the local Qollab four-node selection audit."""

import importlib.util
from pathlib import Path

import pytest

AUDIT = Path(__file__).resolve().parent.parent / "tools" / "qollab_selection_audit.py"


@pytest.fixture(scope="module")
def result():
    spec = importlib.util.spec_from_file_location("qollab_selection_audit", AUDIT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.audit()


def test_connected_slice_and_case_counts(result):
    assert len(result["connected_four_node_slices"]) == 17
    assert result["deletion_controlled_four_node_slices"] == [
        [0, 3, 8, 11],
        [0, 8, 11, 17],
        [0, 8, 11, 19],
    ]
    assert result["case_count_per_time"] == 9


def test_t2_selected_case_and_pattern_counts(result):
    t2 = result["by_time"]["2.0"]
    assert t2["cases"] == 9
    assert t2["quantum_increased"] == 6
    assert t2["classical_decreased"] == 3
    assert t2["quantum_up_classical_down"] == 3

    selected = t2["selected_case"]
    assert selected["recorded_quantum"] == pytest.approx(0.19051, abs=1e-4)
    assert selected["altered_quantum"] == pytest.approx(0.40502, abs=1e-4)
    assert selected["recorded_classical"] == pytest.approx(0.07991, abs=1e-4)
    assert selected["altered_classical"] == pytest.approx(0.05758, abs=1e-4)
    assert selected["divergence"] == pytest.approx(0.23684, abs=1e-4)


def test_selected_case_is_among_top_t2_divergences(result):
    top = result["by_time"]["2.0"]["top_divergence"]
    assert len(top) == 3
    assert all(case["divergence"] == pytest.approx(0.23684, abs=1e-3) for case in top)
    assert result["by_time"]["2.0"]["selected_case"] in top
