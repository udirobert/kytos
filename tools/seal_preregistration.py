"""Seal a pre-registration: publish the digest, keep the content private.

Why this exists
---------------
`docs/vcc-2027-program.md` rule 2 requires predictions to be *filed before the
compute runs*. Publishing the predictions is what makes that believable, but
publishing them also hands our next mechanism to anyone reading the repo.

A seal splits the two: the **digest and timestamp** of a PREDECLARED file go into
a public ledger (`experiments/_seals.jsonl`, committed before the run), while the
file itself can live in the gitignored `experiments/_private/`. After the
competition window we reveal the text and anyone can check it hashes to the seal
that was committed earlier — the ordering is provable without the disclosure.

Usage::

    python tools/seal_preregistration.py seal experiments/_private/k224-x
    python tools/seal_preregistration.py verify         # local content vs seals
    python tools/seal_preregistration.py list

`seal` is idempotent for identical content and appends a `revision` bump when the
content changes, so an edited prediction is visible as an edit rather than a
silent replacement.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
EXPERIMENTS = REPO / "experiments"
SEALS = EXPERIMENTS / "_seals.jsonl"
PREREG = "PREDECLARED.md"


def _rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(REPO))
    except ValueError:
        return str(path)


def _digest(path: Path) -> tuple[str, int]:
    data = path.read_bytes()
    return hashlib.sha256(data).hexdigest(), len(data)


def read_seals(path: Path | None = None) -> list[dict]:
    path = SEALS if path is None else path
    if not path.is_file():
        return []
    out = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def _append(record: dict, path: Path | None = None) -> None:
    path = SEALS if path is None else path
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(record, sort_keys=True) + "\n")


def seal(run_dir: Path, note: str = "", seals: Path | None = None, filename: str = PREREG) -> dict:
    """Append a seal for `run_dir/<filename>`, bumping revision on change."""
    seals = SEALS if seals is None else seals
    prereg = run_dir / filename
    if not prereg.is_file():
        raise FileNotFoundError(f"no {filename} in {run_dir}")
    digest, nbytes = _digest(prereg)
    rel = _rel(prereg)
    prior = [s for s in read_seals(seals) if s.get("path") == rel]
    if prior and prior[-1].get("sha256") == digest:
        return {**prior[-1], "status": "already-sealed"}
    record = {
        "run_id": run_dir.name,
        "path": rel,
        "sha256": digest,
        "bytes": nbytes,
        "revision": (prior[-1].get("revision", 1) + 1) if prior else 1,
        "sealed_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "note": note,
    }
    _append(record, seals)
    return {**record, "status": "sealed"}


def verify(seals: Path | None = None) -> list[dict]:
    """Compare the LATEST seal per path with whatever local content exists.

    A re-seal adds a revision rather than replacing the record, so the file is only
    expected to match its newest revision; an older revision is history, not drift.
    """
    seals = SEALS if seals is None else seals
    latest: dict[str, dict] = {}
    for rec in read_seals(seals):
        prev = latest.get(rec.get("path", ""))
        if prev is None or rec.get("revision", 1) >= prev.get("revision", 1):
            latest[rec.get("path", "")] = rec
    rows = []
    for s in latest.values():
        path = REPO / s["path"]
        if not path.is_file():
            rows.append({**s, "state": "content-not-present"})
            continue
        digest, nbytes = _digest(path)
        state = "ok" if digest == s.get("sha256") else "MISMATCH"
        rows.append({**s, "state": state, "local_sha256": digest, "local_bytes": nbytes})
    return rows


def seals_for(run_name: str, seals: Path | None = None) -> list[dict]:
    return [s for s in read_seals(seals) if s.get("run_id") == run_name]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_seal = sub.add_parser("seal", help="seal a run's PREDECLARED.md")
    p_seal.add_argument("run_dir")
    p_seal.add_argument("--note", default="")
    p_seal.add_argument(
        "--file", default=PREREG, help=f"file to seal inside the run dir (default {PREREG})"
    )
    sub.add_parser("verify", help="check local content against the seals")
    sub.add_parser("list", help="print the seal ledger")
    args = ap.parse_args(argv)

    if args.cmd == "seal":
        rec = seal(Path(args.run_dir), note=args.note, filename=args.file)
        print(json.dumps(rec, indent=2, sort_keys=True))
        return 0
    if args.cmd == "verify":
        rows = verify()
        bad = [r for r in rows if r["state"] == "MISMATCH"]
        print(json.dumps(rows, indent=2, sort_keys=True))
        print(
            f"\n{len(rows)} seal(s): "
            f"{sum(r['state'] == 'ok' for r in rows)} ok, "
            f"{sum(r['state'] == 'content-not-present' for r in rows)} not present, "
            f"{len(bad)} mismatched",
            file=sys.stderr,
        )
        return 1 if bad else 0
    rows = read_seals()
    for r in rows:
        print(
            f"{r.get('sealed_at')}  {r.get('run_id'):34s} rev{r.get('revision')}  "
            f"{str(r.get('sha256'))[:16]}  {r.get('path')}"
        )
    print(f"\n{len(rows)} seal(s) in {_rel(SEALS)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
