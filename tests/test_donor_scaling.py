import numpy as np
import pytest

from kytos.models.donor_scaling import choose_lfc_kind, scale_donor_to_reference


def test_lfc_kind_choice_prefers_union_coverage_and_never_mixes():
    infos = [
        {"kind": "log1p-sc", "coverage": {"a", "b"}},
        {"kind": "log1p-sc", "coverage": {"a"}},
        {"kind": "norm-mean", "coverage": {"a", "b", "c"}},
    ]
    out = choose_lfc_kind(infos)
    assert out["kind"] == "norm-mean"
    assert out["selected_indices"] == [2]
    assert out["excluded_indices"] == [0, 1]
    assert out["n_union_targets"] == 3


def test_lfc_kind_tie_breaks_by_store_count_then_name():
    infos = [
        {"kind": "z-kind", "coverage": {"a"}},
        {"kind": "z-kind", "coverage": {"a"}},
        {"kind": "a-kind", "coverage": {"a"}},
    ]
    out = choose_lfc_kind(infos)
    assert out["kind"] == "z-kind"
    assert out["selected_indices"] == [0, 1]

    one_each = [infos[0], infos[2]]
    out = choose_lfc_kind(one_each)
    assert out["kind"] == "a-kind"
    assert out["selected_indices"] == [1]


def test_donor_scaling_matches_reference_l2_norm_on_shared_finite_genes():
    donor_genes = np.array(["g1", "g2", "g3", "donor-only"])
    ref_genes = np.array(["g1", "g2", "g3", "ref-only"])
    donor = np.array([3.0, 4.0, np.nan, 100.0])
    ref = np.array([6.0, 8.0, 1.0, 999.0])
    scaled, meta = scale_donor_to_reference(donor_genes, donor, ref_genes, ref, min_overlap=2)
    assert meta["status"] == "ok"
    assert meta["factor"] == pytest.approx(2.0)
    assert scaled[:2] == pytest.approx([6.0, 8.0])
    assert scaled[3] == pytest.approx(200.0)
    assert np.isnan(scaled[2])


def test_donor_scaling_fails_closed_below_overlap_or_zero_norm():
    genes = np.array(["g1", "g2"])
    donor = np.array([1.0, 0.0])
    ref = np.array([1.0, 0.0])
    scaled, meta = scale_donor_to_reference(genes, donor, genes, ref, min_overlap=3)
    assert scaled is None and meta["status"] == "under-covered"

    scaled, meta = scale_donor_to_reference(genes, np.zeros(2), genes, ref, min_overlap=2)
    assert scaled is None and meta["status"] == "zero-norm"


def test_k222_amendment_matches_runner_constants():
    import ast
    from pathlib import Path

    repo = Path(__file__).resolve().parents[1]
    tree = ast.parse((repo / "tools" / "modal_k207_cell_score.py").read_text())
    values = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "MATRIX_AMP" for t in node.targets
        ):
            values = ast.literal_eval(node.value)
    assert values == {"k562": 2.0, "rpe1": 2.0, "jurkat": 2.0, "hepg2": 2.0}

    matrix_n = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "MATRIX_N_TARGETS" for t in node.targets
        ):
            matrix_n = ast.literal_eval(node.value)
    assert matrix_n == 150

    predeclared = (repo / "experiments" / "k222-transfer-matrix" / "PREDECLARED.md").read_text()
    assert "`s = 2.0`" in predeclared
    assert "exactly one `lfc_kind`" in predeclared
    assert "||pooled_lfc_hat||2 / ||donor_lfc||2" in predeclared
