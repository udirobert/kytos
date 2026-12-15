"""Tests for prepared post-submission Qollab experiment panels."""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
EDGE_PANEL = ROOT / "qollab" / "edge_panel.py"
SOURCE_PANEL = ROOT / "qollab" / "source_panel.py"


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def edge_panel():
    return load_module(EDGE_PANEL, "qollab_edge_panel")


@pytest.fixture()
def source_panel():
    return load_module(SOURCE_PANEL, "qollab_source_panel")


def test_edge_panel_cases(edge_panel):
    assert len(edge_panel.CASES) == 5
    assert edge_panel.CASES[0] == ("recorded", None)
    assert [deleted for _, deleted in edge_panel.CASES[1:]] == edge_panel.RECORDED_EDGES
    assert edge_panel.case_edges((0, 2)) == [(0, 1), (1, 2), (2, 3)]


def test_edge_panel_references(edge_panel):
    assert edge_panel.ideal_site_probability(edge_panel.RECORDED_EDGES, 2.0) == pytest.approx(
        0.19051, abs=1e-4
    )
    assert edge_panel.ideal_site_probability(edge_panel.case_edges((0, 2)), 2.0) == pytest.approx(
        0.40502, abs=1e-4
    )
    assert edge_panel.classical_site_probability(
        edge_panel.case_edges((0, 2)), 2.0
    ) == pytest.approx(0.05758, abs=1e-4)
    assert edge_panel.classical_site_probability(
        edge_panel.case_edges((2, 3)), 2.0
    ) == pytest.approx(0.0, abs=1e-8)


def test_edge_panel_marginals_orientation(edge_panel):
    pair_four_site = "11" + "0" * 8
    measured = edge_panel.site_marginals({pair_four_site: 2048}, 2048)
    assert measured[:4] == [0.0] * 4
    assert measured[4] == 1.0


def test_source_panel_cases(source_panel):
    assert len(source_panel.CASES) == 8
    assert [case[0] for case in source_panel.CASES] == ["recorded"] * 4 + ["altered"] * 4
    assert [case[2] for case in source_panel.CASES] == list(range(4)) * 2


def test_source_panel_references(source_panel):
    assert source_panel.ideal_site_probability(source_panel.ALTERED_EDGES, 0, 2.0) == pytest.approx(
        0.40502, abs=1e-4
    )
    assert source_panel.classical_site_probability(
        source_panel.ALTERED_EDGES, 0, 2.0
    ) == pytest.approx(0.05758, abs=1e-4)
    assert source_panel.ideal_site_probability(source_panel.ALTERED_EDGES, 3, 2.0) == pytest.approx(
        0.15784, abs=1e-4
    )


def test_source_panel_marginals_orientation(source_panel):
    pair_seven_site = "11" + "0" * 14
    measured = source_panel.site_marginals({pair_seven_site: 2048}, 2048)
    assert measured[:7] == [0.0] * 7
    assert measured[7] == 1.0


def test_panel_circuits_when_qiskit_available(edge_panel, source_panel):
    pytest.importorskip("qiskit")

    edge_qc = edge_panel.build_circuit()
    assert edge_qc.num_qubits == 10
    assert edge_qc.num_clbits == 10
    assert [inst.operation.name for inst in edge_qc.data] == ["hamiltonian"] * 5 + ["measure"] * 10

    source_qc = source_panel.build_circuit()
    assert source_qc.num_qubits == 16
    assert source_qc.num_clbits == 16
    hamiltonians = [inst for inst in source_qc.data if inst.operation.name == "hamiltonian"]
    assert len(hamiltonians) == 8
    assert [[source_qc.find_bit(q).index for q in inst.qubits] for inst in hamiltonians] == [
        [2 * i, 2 * i + 1] for i in range(8)
    ]
    assert sum(inst.operation.name == "x" for inst in source_qc.data) == sum(
        bin(source).count("1") for _, _, source in source_panel.CASES
    )
