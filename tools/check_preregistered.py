"""Refuse to run an experiment that has no filed prediction.

The rule this enforces is `docs/vcc-2027-program.md` rule 2: every run carries at
least two *numeric, falsifiable* predictions in its receipt before the compute
starts. It exists because intent failed twice in one week — k207c filed nothing
and k207d filed late — and because a prediction written afterwards is worthless.

Usage::

    python tools/check_preregistered.py k215-rpe1-sign-gate     # one run
    python tools/check_preregistered.py --all                   # audit history
    python tools/check_preregistered.py --all --since 2026-11-26

Exit status is 0 when every checked run is compliant, 1 otherwise. Runs older
than `--since` are reported but do not fail the check, because rewriting history
is worse than an honest ledger.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
PREREG_NAME = "PREDECLARED.md"
# "**P1 (label).** ..." -- a numbered prediction block
PREDICTION_RE = re.compile(r"^\*\*P\d+\b", re.MULTILINE)
# every prediction must state what would refute it
FALSIFIER_RE = re.compile(r"Falsified|\*Falsified", re.IGNORECASE)
# a prediction without a number is a wish
NUMBER_RE = re.compile(r"\d")


def is_measurement_only(run_dir: Path) -> bool:
    """A measurement run tests no hypothesis, so it files no prediction."""
    facts = run_dir / "facts.json"
    if not facts.is_file():
        return False
    try:
        return bool(json.loads(facts.read_text()).get("measurement_only", False))
    except (json.JSONDecodeError, OSError):
        return False


def check_run(run_dir: Path) -> tuple[bool, list[str]]:
    """Return (ok, reasons) for one run directory."""
    reasons: list[str] = []
    path = run_dir / PREREG_NAME
    if not path.is_file():
        if is_measurement_only(run_dir):
            return True, []
        return False, [f"{run_dir.name}: no {PREREG_NAME} and not marked measurement_only"]

    text = path.read_text()
    starts = [m.start() for m in PREDICTION_RE.finditer(text)]
    blocks = []
    for i, start in enumerate(starts):
        end = starts[i + 1] if i + 1 < len(starts) else len(text)
        blocks.append(text[start:end])

    if len(blocks) < 2:
        reasons.append(f"{run_dir.name}: {len(blocks)} prediction block(s), need >= 2")

    for i, block in enumerate(blocks, start=1):
        label = block.splitlines()[0][:60]
        if not FALSIFIER_RE.search(block):
            reasons.append(f"{run_dir.name}: P{i} has no falsifier ({label})")
        body = block.splitlines()[0]
        if not NUMBER_RE.search(body):
            reasons.append(f"{run_dir.name}: P{i} states no number ({label})")

    return (not reasons), reasons


def run_dirs() -> list[Path]:
    """Run directories: anything with a facts.json or a RESULTS.md."""
    out = []
    for d in sorted(EXPERIMENTS.iterdir()):
        if not d.is_dir() or d.name.startswith(("_", ".")):
            continue
        if (d / "facts.json").is_file() or (d / "RESULTS.md").is_file():
            out.append(d)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("runs", nargs="*", help="run directory names under experiments/")
    ap.add_argument("--all", action="store_true", help="audit every run directory")
    ap.add_argument(
        "--since",
        default="2026-11-26",
        help="ISO date; runs whose directory mtime is older are reported but do not fail",
    )
    args = ap.parse_args(argv)

    targets: list[Path] = []
    if args.all:
        targets = run_dirs()
    else:
        for name in args.runs:
            d = EXPERIMENTS / name
            if not d.is_dir():
                print(f"FAIL {name}: not an experiments/ directory", file=sys.stderr)
                return 1
            targets.append(d)
    if not targets:
        print("nothing to check", file=sys.stderr)
        return 1

    failures = []
    stale_failures = []
    for d in targets:
        ok, reasons = check_run(d)
        if ok:
            print(f"ok   {d.name}")
            continue
        # a run that predates the rule is reported, not rewritten
        import datetime as dt

        modified = dt.date.fromtimestamp(d.stat().st_mtime).isoformat()
        if modified < args.since:
            stale_failures.append((d.name, reasons, modified))
            print(f"old  {d.name}: {'; '.join(r.split(': ', 1)[-1] for r in reasons)}")
        else:
            failures.append((d.name, reasons))
            print(f"FAIL {d.name}: {'; '.join(r.split(': ', 1)[-1] for r in reasons)}")

    print(
        f"\n{len(targets)} run(s): {len(targets) - len(failures) - len(stale_failures)} compliant, "
        f"{len(stale_failures)} predate the rule, {len(failures)} non-compliant"
    )
    if stale_failures:
        names = ", ".join(n for n, _, _ in stale_failures)
        print(f"predating the rule (reported, not failing): {names}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
