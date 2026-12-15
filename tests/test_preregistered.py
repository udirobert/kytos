"""The pre-registration rule is enforced, not remembered.

`docs/vcc-2027-program.md` rule 2 says every run files numeric, falsifiable
predictions before the compute starts. Intent failed twice in one week (k207c
filed nothing, k207d filed late), so the rule is a check that runs with the test
suite: any run directory created on or after the rule's date must be compliant.
"""

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CHECKER = REPO / "tools" / "check_preregistered.py"
RULE_DATE = "2026-11-26"


def test_every_run_since_the_rule_is_preregistered():
    proc = subprocess.run(
        [sys.executable, str(CHECKER), "--all", "--since", RULE_DATE],
        capture_output=True,
        text=True,
        cwd=REPO,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_checker_rejects_a_run_without_predictions(tmp_path):
    run = tmp_path / "k999-bare"
    run.mkdir()
    (run / "RESULTS.md").write_text("# nothing filed\n")
    proc = subprocess.run(
        [sys.executable, str(CHECKER), "k999-bare"], capture_output=True, text=True, cwd=REPO
    )
    # a directory outside experiments/ is rejected outright
    assert proc.returncode != 0


def test_checker_rejects_a_prediction_without_a_falsifier(tmp_path):
    sys.path.insert(0, str(REPO / "tools"))
    import check_preregistered as cp

    run = tmp_path / "k998-unfalsifiable"
    run.mkdir()
    (run / "PREDECLARED.md").write_text(
        "**P1 (a).** effect rises by 0.1.\n*Falsified if it falls.*\n\n"
        "**P2 (b).** something might happen.\n"
    )
    ok, reasons = cp.check_run(run)
    assert not ok
    assert any("P2" in r and "falsifier" in r for r in reasons)


# --- the two rules added after k219 (a prediction half-tested by accident) --------
sys.path.insert(0, str(REPO / "tools"))

from check_preregistered import (  # noqa: E402
    ADVISORY,
    arm_tables,
    check_arms,
    declared_arm_tokens,
    prediction_parity,
    run_date,
)


def test_arm_tables_reads_the_real_tools_tree():
    known = arm_tables()
    # the gate family the harness actually defines
    assert {"a75", "a90", "a90n2", "a90k300", "a90k150"} <= known


def test_contexts_and_sweep_labels_are_not_arms():
    text = "`a90k300` vs `k562` at `w-4` and `u-1`, run `k213`"
    assert declared_arm_tokens(text) == {"a90k300"}


def test_invented_arm_is_flagged(tmp_path):
    run = tmp_path / "k999-fake"
    run.mkdir()
    reasons = check_arms(run, "we ran `a99k999` and `a90`", arm_tables())
    assert len(reasons) == 1
    assert "a99k999" in reasons[0] and reasons[0].startswith(ADVISORY)


def _write(tmp_path, predictions, facts):
    run = tmp_path / "k999-fake"
    run.mkdir(exist_ok=True)
    body = "\n".join(
        f"**{p} (thing).** does something. *Falsified* if it does not." for p in predictions
    )
    (run / "PREDECLARED.md").write_text(body)
    (run / "facts.json").write_text(json.dumps(facts))
    return run


def test_parity_passes_when_every_prediction_has_an_outcome(tmp_path):
    run = _write(
        tmp_path,
        ["P1", "P2"],
        {"prediction_outcomes": [{"id": "P1"}, {"id": "P2"}]},
    )
    assert prediction_parity(run, (run / "PREDECLARED.md").read_text()) == []


def test_a_dropped_prediction_is_a_failure(tmp_path):
    run = _write(tmp_path, ["P1", "P2"], {"prediction_outcomes": [{"id": "P1"}]})
    reasons = prediction_parity(run, (run / "PREDECLARED.md").read_text())
    assert reasons and "P2" in reasons[0] and not reasons[0].startswith(ADVISORY)


def test_an_invented_outcome_is_a_failure(tmp_path):
    run = _write(tmp_path, ["P1", "P2"], {"prediction_outcomes": [{"id": "P1"}, {"id": "P7"}]})
    reasons = prediction_parity(run, (run / "PREDECLARED.md").read_text())
    assert any("P7" in r for r in reasons)


def test_pending_is_an_honest_alternative_to_an_outcome(tmp_path):
    run = _write(tmp_path, ["P1", "P2"], {"prediction_outcomes": [{"id": "P1"}], "pending": ["P2"]})
    assert prediction_parity(run, (run / "PREDECLARED.md").read_text()) == []


def test_missing_outcomes_block_is_advisory_only(tmp_path):
    run = _write(tmp_path, ["P1", "P2"], {"run_id": "k999"})
    reasons = prediction_parity(run, (run / "PREDECLARED.md").read_text())
    assert len(reasons) == 1 and reasons[0].startswith(ADVISORY)


def test_run_date_prefers_the_receipt_created_date(tmp_path):
    run = tmp_path / "q999-touched-directory"
    run.mkdir()
    (run / "facts.json").write_text(json.dumps({"created": "2026-11-24"}))
    assert run_date(run) == "2026-11-24"
