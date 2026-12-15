"""The seal makes a private pre-registration verifiable, and it is not a loophole.

Policy: `docs/publication-policy.md`. A sealed run publishes a digest before the
compute and hides the text; these tests check that (a) tampering with the text is
detected, and (b) the pre-registration rule still applies to private runs, so
"put it in _private/" cannot be used to skip filing a prediction.
"""

import json
import os
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

import check_preregistered as cp  # noqa: E402
import seal_preregistration as sp  # noqa: E402

PRED = """\
# k999 — a private probe

**P1 (first thing).** It moves by at least 0.03. *Falsified* if it moves < 0.01.

**P2 (second thing).** It stays under 0.10. *Falsified* if it exceeds 0.15.
"""


def _run(tmp_path, name="k999-private", body=PRED):
    run = tmp_path / "_private" / name
    run.mkdir(parents=True)
    (run / "PREDECLARED.md").write_text(body)
    return run


def _ledger(tmp_path):
    return tmp_path / "_seals.jsonl"


def test_seal_records_a_digest_and_verifies(tmp_path):
    run = _run(tmp_path)
    seals = _ledger(tmp_path)
    rec = sp.seal(run, seals=seals)
    assert rec["status"] == "sealed" and rec["revision"] == 1
    assert len(rec["sha256"]) == 64
    assert sp.verify(seals=seals)[0]["state"] == "ok"


def test_sealing_identical_content_is_idempotent(tmp_path):
    run = _run(tmp_path)
    seals = _ledger(tmp_path)
    sp.seal(run, seals=seals)
    again = sp.seal(run, seals=seals)
    assert again["status"] == "already-sealed"
    assert len(sp.read_seals(seals)) == 1


def test_editing_a_sealed_prediction_is_visible(tmp_path):
    run = _run(tmp_path)
    seals = _ledger(tmp_path)
    sp.seal(run, seals=seals)
    (run / "PREDECLARED.md").write_text(PRED.replace("0.03", "0.30"))
    assert sp.verify(seals=seals)[0]["state"] == "MISMATCH"
    bumped = sp.seal(run, seals=seals)
    assert bumped["revision"] == 2
    assert sp.verify(seals=seals)[0]["state"] == "ok"


def test_a_seal_can_cover_a_design_note(tmp_path):
    run = _run(tmp_path)
    (run / "DESIGN.md").write_text("how we would build it\n")
    rec = sp.seal(run, seals=_ledger(tmp_path), filename="DESIGN.md")
    assert rec["path"].endswith("DESIGN.md")


def _point_checker_at(monkeypatch, tmp_path):
    monkeypatch.setattr(cp, "EXPERIMENTS", tmp_path)
    monkeypatch.setattr(cp, "PRIVATE", tmp_path / "_private")
    monkeypatch.setattr(cp, "SEALS", _ledger(tmp_path))


def test_private_run_without_a_seal_is_non_compliant(tmp_path, monkeypatch):
    run = _run(tmp_path)
    _point_checker_at(monkeypatch, tmp_path)
    ok, reasons = cp.check_run(run)
    assert not ok and "no seal" in reasons[0]


def test_private_run_with_a_matching_seal_is_compliant(tmp_path, monkeypatch):
    run = _run(tmp_path)
    _point_checker_at(monkeypatch, tmp_path)
    sp.seal(run, seals=_ledger(tmp_path))
    ok, reasons = cp.check_run(run)
    assert ok, reasons


def test_private_run_with_tampered_content_is_non_compliant(tmp_path, monkeypatch):
    run = _run(tmp_path)
    _point_checker_at(monkeypatch, tmp_path)
    sp.seal(run, seals=_ledger(tmp_path))
    (run / "PREDECLARED.md").write_text(PRED.replace("0.03", "0.30"))
    ok, reasons = cp.check_run(run)
    assert not ok and "does not match the seal" in reasons[0]


def test_sealed_run_still_needs_two_falsifiable_predictions(tmp_path, monkeypatch):
    run = _run(tmp_path, body="**P1 (only one).** Moves by 0.03. *Falsified* if not.\n")
    _point_checker_at(monkeypatch, tmp_path)
    sp.seal(run, seals=_ledger(tmp_path))
    ok, reasons = cp.check_run(run)
    assert not ok and any("need >= 2" in r for r in reasons)


def test_a_clone_without_the_private_content_still_passes(tmp_path, monkeypatch):
    """The committed seal is the record; the text is allowed to be absent."""
    run = _run(tmp_path)
    _point_checker_at(monkeypatch, tmp_path)
    sp.seal(run, seals=_ledger(tmp_path))
    (run / "PREDECLARED.md").unlink()
    ok, reasons = cp.check_run(run)
    assert ok, reasons


def test_the_real_ledger_covers_the_real_private_notes():
    """Every sealed record in the repo points at a path that exists locally."""
    if os.environ.get("CI") == "true" and not (REPO / "experiments/_private").is_dir():
        pytest.skip("sealed private notes are intentionally local-only")
    rows = sp.read_seals()
    for row in rows:
        assert (REPO / row["path"]).is_file(), row["path"]
        assert len(row["sha256"]) == 64
        json.loads(json.dumps(row))  # serialisable
