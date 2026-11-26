"""The execution rehearsal proves determinism and fails closed on bad artifacts.

`docs/vcc-2027-program.md` grades execution on "rehearsal ×3". A rehearsal that
passes no matter what is worse than none, so these tests check both halves: the
run is byte-identical across repeats, and every contract check actually rejects a
tampered artifact.
"""

import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

from rehearse_submission import (  # noqa: E402
    Panel,
    build_panel,
    check,
    digest,
    generate,
    rehearse,
)

SMALL = Panel(contexts=1, targets=2, genes=60, cells=8, seed=3)


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    out = tmp_path_factory.mktemp("rehearsal")
    return rehearse(out, SMALL, repeats=3)


def test_rehearsal_passes_every_contract_check(run):
    failed = {k: v for k, v in run.checks.items() if not v.get("ok", True)}
    assert not failed, failed
    assert run.ok


def test_repeats_are_byte_identical(run):
    assert len(run.digests) == 3
    assert len(set(run.digests)) == 1
    assert run.checks["byte_identical_repeats"]["ok"]


def test_receipt_states_what_it_did_not_rehearse(run):
    # an honest rehearsal names its own blind spots
    assert any("cell-eval2" in x for x in run.not_rehearsed)
    assert any("vcc prep" in x for x in run.not_rehearsed)


def test_float_counts_are_rejected():
    data = build_panel(SMALL)
    art, _ = generate(SMALL, data)
    art["X"] = art["X"].astype(np.float64) + 0.5
    out = check(art, SMALL, data)
    assert not out["integer_counts"]["ok"]


def test_wrong_gene_axis_is_rejected():
    data = build_panel(SMALL)
    art, _ = generate(SMALL, data)
    art["var_genes"] = np.array([f"X{i}" for i in range(SMALL.genes)])
    out = check(art, SMALL, data)
    assert not out["gene_axis_exact"]["ok"]


def test_missing_control_block_is_rejected():
    data = build_panel(SMALL)
    art, _ = generate(SMALL, data)
    labels = np.array(art["obs_target"])
    labels[labels == "non-targeting"] = "T000|C0"
    art["obs_target"] = labels
    out = check(art, SMALL, data)
    assert not out["control_block_present"]["ok"]


def test_control_only_output_is_rejected():
    """The generator returning controls for every cell must not pass."""
    data = build_panel(SMALL)
    art, _ = generate(SMALL, data)
    n_blocks = SMALL.contexts * SMALL.targets + 1
    X = np.array(art["X"])
    X[SMALL.cells :] = np.tile(X[: SMALL.cells], (n_blocks - 1, 1))
    art["X"] = X
    out = check(art, SMALL, data)
    assert not out["effect_actually_applied"]["ok"]


def test_digest_changes_when_a_cell_changes():
    data = build_panel(SMALL)
    art, _ = generate(SMALL, data)
    before = digest(art)
    art["X"][0, 0] += 1
    assert digest(art) != before


def test_written_artifact_round_trips(run):
    """The jurkat axis bug (k218) was a lost gene index; catch that class here."""
    pytest.importorskip("anndata")
    check = run.checks["artifact_round_trip"]
    assert check["ok"]
    assert check.get("path", "").endswith(".h5ad")
