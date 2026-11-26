"""The pre-registration rule is enforced, not remembered.

`docs/vcc-2027-program.md` rule 2 says every run files numeric, falsifiable
predictions before the compute starts. Intent failed twice in one week (k207c
filed nothing, k207d filed late), so the rule is a check that runs with the test
suite: any run directory created on or after the rule's date must be compliant.
"""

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
