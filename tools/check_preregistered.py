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
import ast
import datetime as dt
import json
import re
import sys
from pathlib import Path

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
PREREG_NAME = "PREDECLARED.md"
# Runs whose mechanism must not be public yet live here (gitignored) and carry a
# digest in the public seal ledger instead. A seal is what keeps "filed before the
# compute" provable while the text stays closed - see tools/seal_preregistration.py.
PRIVATE = EXPERIMENTS / "_private"
SEALS = EXPERIMENTS / "_seals.jsonl"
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


# Arm names that are unambiguous: run ids are `kNNN` and contexts are `k562` /
# `rpe1` / ..., so only the gate families are checked. k219 was half-testable
# because its PREDECLARED named a `k300`-alone arm that SIGN_ARMS does not define;
# this catches that class of drift before the compute is spent.
# Only the `a*` gate family is enumerated in an arm table. `w-4` / `u-1` name an
# interface at a grid amplitude (generated as `sweep-{w,u}-{amp>`, so they cannot
# be "undeclared"), and `k562` is a context, not an arm.
ARM_TOKEN = re.compile(r"^(a\d{1,3}(?:k\d{1,4}|n\d{1,2})?)$")
ADVISORY = "advisory: "
BACKTICK = re.compile(r"`([^`]+)`")
TOOLS = Path(__file__).resolve().parents[1] / "tools"


def arm_tables(tools_dir: Path = TOOLS) -> set[str]:
    """Every arm name declared in a module-level `*ARMS` table under tools/."""
    names: set[str] = set()

    def harvest(node) -> None:
        if isinstance(node, (ast.List, ast.Tuple)):
            for elt in node.elts:
                harvest(elt)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            names.add(node.value)
        elif isinstance(node, (ast.Tuple, ast.Set)) and node.elts:
            # (name, ...) rows: the first element is the arm label
            harvest(node.elts[0])

    for py in sorted(tools_dir.glob("*.py")):
        try:
            tree = ast.parse(py.read_text())
        except (SyntaxError, OSError):
            continue
        for node in tree.body:
            if not isinstance(node, (ast.Assign, ast.AnnAssign)):
                continue
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            label = ""
            for t in targets:
                if isinstance(t, ast.Name):
                    label = t.id
            if not label.endswith("ARMS"):
                continue
            harvest(node.value)
    return names


def declared_arm_tokens(text: str) -> set[str]:
    return {t.strip() for t in BACKTICK.findall(text) if ARM_TOKEN.match(t.strip())}


def prediction_parity(run_dir: Path, text: str) -> list[str]:
    """Every declared prediction must have an outcome, and vice versa."""
    reasons: list[str] = []
    declared = {
        m.group(0)
        for m in re.finditer(
            r"P\d+", " ".join(line for line in text.splitlines() if line.startswith("**P"))
        )
    }
    facts_p = run_dir / "facts.json"
    if not facts_p.is_file():
        return reasons
    try:
        facts = json.loads(facts_p.read_text())
    except (json.JSONDecodeError, OSError):
        return reasons
    outcomes = {str(o.get("id", "")) for o in (facts.get("prediction_outcomes") or [])}
    pending = {str(p) for p in (facts.get("pending") or [])}
    if not outcomes and not pending:
        # Runs filed before the outcomes block existed recorded their verdicts in
        # RESULTS.md. That is a visible ledger gap, not a compliance failure -
        # rewriting those receipts would launder history.
        if declared:
            reasons.append(
                f"{ADVISORY}{run_dir.name}: {len(declared)} prediction(s) filed, "
                "no prediction_outcomes block"
            )
        return reasons
    missing = declared - outcomes - pending
    if missing:
        reasons.append(
            f"{run_dir.name}: predictions with no recorded outcome: {', '.join(sorted(missing))}"
        )
    invented = (outcomes | pending) - declared
    if invented:
        reasons.append(
            f"{run_dir.name}: outcomes for predictions never declared: "
            f"{', '.join(sorted(invented))}"
        )
    return reasons


def check_arms(run_dir: Path, text: str, known: set[str]) -> list[str]:
    """Warn when a run names an arm the tooling does not define."""
    used = declared_arm_tokens(text)
    if not used:
        return []
    unknown = sorted(used - known)
    if not unknown:
        return []
    return [
        f"{ADVISORY}{run_dir.name}: arm(s) not defined in any tools/*ARMS table: "
        f"{', '.join(unknown)}"
    ]


def check_private(run_dir: Path) -> list[str]:
    """A private run is compliant only if it is sealed, and its content matches."""
    from seal_preregistration import _digest, seals_for

    recorded = seals_for(run_dir.name, seals=SEALS)
    if not recorded:
        return [
            f"{run_dir.name}: under _private/ but has no seal in {SEALS.name}; "
            "an unsealed filing cannot be shown to precede the compute"
        ]
    prereg = run_dir / PREREG_NAME
    if not prereg.is_file():
        return []  # content absent in this clone; the committed seal is the record
    digest, _ = _digest(prereg)
    if digest != recorded[-1].get("sha256"):
        return [
            f"{run_dir.name}: sealed content does not match the seal "
            f"(rev {recorded[-1].get('revision')}); re-seal if the edit is intended"
        ]
    return []


def check_run(run_dir: Path) -> tuple[bool, list[str]]:
    """Return (ok, reasons) for one run directory."""
    reasons: list[str] = []
    if PRIVATE in run_dir.parents:
        reasons.extend(check_private(run_dir))
        if reasons:
            return False, reasons
        if not (run_dir / PREREG_NAME).is_file():
            # sealed, and the text is not in this clone: the committed digest is
            # the public record, so there is nothing further to check here
            return True, []
    path = run_dir / PREREG_NAME
    if not path.is_file():
        private_dir = PRIVATE / run_dir.name
        private_path = private_dir / PREREG_NAME
        try:
            from seal_preregistration import seals_for

            sealed = bool(seals_for(run_dir.name, seals=SEALS))
        except (ImportError, OSError, json.JSONDecodeError):
            sealed = False
        if sealed:
            reasons.extend(check_private(private_dir))
            if reasons:
                return False, reasons
            if private_path.is_file():
                path = private_path
            else:
                return True, []
        elif is_measurement_only(run_dir):
            return True, []
        else:
            return False, [f"{run_dir.name}: no {PREREG_NAME} and not marked measurement_only"]

    text = path.read_text()
    starts = [m.start() for m in PREDICTION_RE.finditer(text)]
    blocks = []
    for i, start in enumerate(starts):
        end = starts[i + 1] if i + 1 < len(starts) else len(text)
        blocks.append(text[start:end])

    if len(blocks) < 2:
        reasons.append(f"{run_dir.name}: {len(blocks)} prediction block(s), need >= 2")

    known_arms = arm_tables()
    reasons.extend(check_arms(run_dir, text, known_arms))
    reasons.extend(prediction_parity(run_dir, text))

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
    candidates: list[Path] = []
    for d in sorted(EXPERIMENTS.iterdir()):
        if not d.is_dir() or d.name.startswith("."):
            continue
        if d.name == PRIVATE.name:
            candidates.extend(sorted(p for p in d.iterdir() if p.is_dir()))
            continue
        if d.name.startswith("_"):
            continue
        candidates.append(d)
    for d in candidates:
        if (
            (d / "facts.json").is_file()
            or (d / "RESULTS.md").is_file()
            or (d / PREREG_NAME).is_file()
        ):
            out.append(d)
    return out


def run_date(run_dir: Path) -> str:
    """Best available creation date for a run receipt.

    Directory mtime is not creation time: it changes when an entry is added or
    removed, which made q011 look newer than its receipt. Most run receipts carry
    an explicit ISO `created` date in facts.json; use that first and keep the
    filesystem timestamp as the fallback for older/looser receipts.
    """
    facts = run_dir / "facts.json"
    if facts.is_file():
        try:
            created = json.loads(facts.read_text()).get("created")
        except (json.JSONDecodeError, OSError):
            created = None
        if isinstance(created, str):
            try:
                return dt.date.fromisoformat(created[:10]).isoformat()
            except ValueError:
                pass
    return dt.date.fromtimestamp(run_dir.stat().st_mtime).isoformat()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("runs", nargs="*", help="run directory names under experiments/")
    ap.add_argument("--all", action="store_true", help="audit every run directory")
    ap.add_argument(
        "--strict",
        action="store_true",
        help="treat undeclared-arm warnings as failures too",
    )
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
        advisory_only = bool(reasons) and all(r.startswith(ADVISORY) for r in reasons)
        if ok or (advisory_only and not args.strict):
            if reasons:
                cleaned = (r[len(ADVISORY) :] if r.startswith(ADVISORY) else r for r in reasons)
                print(f"warn {d.name}: {'; '.join(r.split(': ', 1)[-1] for r in cleaned)}")
            else:
                print(f"ok   {d.name}")
            continue
        # a run that predates the rule is reported, not rewritten
        modified = run_date(d)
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
