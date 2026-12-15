"""Discover experiment runs with facts.json."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class RunSummary:
    run_id: str
    path: Path
    facts: dict
    meta: dict  # from meta.json — carries data_status (probe/mock/final)


def _load_json(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def _load_meta(run_dir: Path) -> dict:
    """Load meta.json alongside facts.json; tolerate its absence."""
    return _load_json(run_dir / "meta.json")


def _integrate_final_result(facts: dict, meta: dict, final: dict) -> tuple[dict, dict]:
    """Expose a post-season final_result.json through the normal render paths.

    Final scores were hidden during the competition, so k043's facts.json was
    written with an empty metrics block. The retrieved official result now lives
    beside it; folding it into the in-memory copies keeps the site truthful
    without rewriting the frozen submission receipt.
    """
    if not final:
        return facts, meta
    facts = dict(facts)
    meta = dict(meta)
    metrics = dict(facts.get("headline_metrics") or {})
    if final.get("overall") is not None and metrics.get("overall") is None:
        metrics["overall"] = final["overall"]
    for key, value in (final.get("components") or {}).items():
        if metrics.get(key) is None:
            metrics[key] = value
    facts["headline_metrics"] = metrics

    scores = dict(meta.get("scores") or {})
    for key in ("rank", "overall", "final_entries", "partition", "panel"):
        if final.get(key) is not None and scores.get(key) is None:
            scores[key] = final[key]
    meta["scores"] = scores
    meta["final_result"] = final
    return facts, meta


def run_sort_key(run: RunSummary) -> tuple[str, str]:
    """Chronological ordering for the public record, with run id as a stable tiebreak."""
    created = run.meta.get("created_at") or run.meta.get("created") or run.facts.get("created")
    return (str(created or ""), run.run_id)


def run_workstream(run: RunSummary) -> str:
    """Coarse product/workstream bucket used by the Observatory navigation."""
    track = str(run.facts.get("track") or "").lower()
    run_id = run.run_id.lower()
    if "vqcc" in track or re.match(r"^q\d+", run_id):
        return "vqcc"
    if run_id.startswith("bmb"):
        return "biomodelbench"
    if run_id.startswith("agh"):
        return "infrastructure"
    return "virtual-cell"


def discover_runs(experiments_dir: Path) -> list[RunSummary]:
    experiments_dir = experiments_dir.resolve()
    if not experiments_dir.is_dir():
        raise FileNotFoundError(experiments_dir)

    runs: list[RunSummary] = []
    for child in sorted(experiments_dir.iterdir()):
        if not child.is_dir() or child.name.startswith("."):
            continue
        facts_path = child / "facts.json"
        if not facts_path.is_file():
            continue
        facts = json.loads(facts_path.read_text(encoding="utf-8"))
        meta = _load_meta(child)
        facts, meta = _integrate_final_result(facts, meta, _load_json(child / "final_result.json"))
        runs.append(RunSummary(run_id=child.name, path=child, facts=facts, meta=meta))
    runs.sort(key=run_sort_key)
    return runs
