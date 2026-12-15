"""Tests for the post-submission Qollab measured time sweep."""

import importlib.util
from pathlib import Path

import pytest

SWEEP_MAIN = Path(__file__).resolve().parent.parent / "qollab" / "time_sweep.py"


def load_module():
    spec = importlib.util.spec_from_file_location("qollab_time_sweep", SWEEP_MAIN)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def module():
    return load_module()


def test_cases_are_five_times_for_both_graphs(module):
    assert len(module.CASES) == 10
    assert [case[0] for case in module.CASES] == ["recorded"] * 5 + ["altered"] * 5
    assert [case[2] for case in module.CASES[:5]] == module.TIMES
    assert [case[2] for case in module.CASES[5:]] == module.TIMES
    assert all(case[1] == module.RECORDED_EDGES for case in module.CASES[:5])
    assert all(case[1] == module.ALTERED_EDGES for case in module.CASES[5:])


def test_site_marginals_orientation(module):
    pair_zero_site = "0" * 18 + "11"
    pair_nine_site = "11" + "0" * 18
    measured = module.site_marginals({pair_zero_site: 2048}, 2048)
    assert measured[0] == 1.0
    assert measured[1:] == [0.0] * 9
    measured = module.site_marginals({pair_nine_site: 2048}, 2048)
    assert measured[:9] == [0.0] * 9
    assert measured[9] == 1.0


def test_reference_values_still_match_submission(module):
    assert module.ideal_site_probability(module.RECORDED_EDGES, 2.0) == pytest.approx(
        0.19051, abs=1e-4
    )
    assert module.ideal_site_probability(module.ALTERED_EDGES, 2.0) == pytest.approx(
        0.40502, abs=1e-4
    )
    assert module.classical_site_probability(module.RECORDED_EDGES, 2.0) == pytest.approx(
        0.07991, abs=1e-4
    )
    assert module.classical_site_probability(module.ALTERED_EDGES, 2.0) == pytest.approx(
        0.05758, abs=1e-4
    )


def test_single_20q_circuit_when_qiskit_available(module):
    pytest.importorskip("qiskit")
    qc = module.build_circuit()
    assert qc.num_qubits == 20
    assert qc.num_clbits == 20
    ops = [inst.operation.name for inst in qc.data]
    assert ops == ["hamiltonian"] * 10 + ["measure"] * 20
    pairs = [[qc.find_bit(q).index for q in inst.qubits] for inst in qc.data[:10]]
    assert pairs == [[2 * i, 2 * i + 1] for i in range(10)]
