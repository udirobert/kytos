"""Tests for Observatory run discovery and grouping."""

from __future__ import annotations

from pathlib import Path

from frontend.observatory.render import _campaign_chapters
from frontend.observatory.runs import (
    RunSummary,
    _integrate_final_result,
    run_sort_key,
    run_workstream,
)


def _run(run_id: str, facts: dict | None = None, meta: dict | None = None) -> RunSummary:
    return RunSummary(run_id=run_id, path=Path(run_id), facts=facts or {}, meta=meta or {})


def test_final_result_fills_empty_or_null_metrics() -> None:
    facts = {"headline_metrics": {"overall": None, "pds": None}}
    meta = {"scores": {"rank": None}}
    final = {
        "overall": 0.138,
        "components": {"pds": 0.6},
        "rank": 312,
        "final_entries": 805,
        "partition": "test",
    }

    merged_facts, merged_meta = _integrate_final_result(facts, meta, final)

    assert merged_facts["headline_metrics"]["overall"] == 0.138
    assert merged_facts["headline_metrics"]["pds"] == 0.6
    assert merged_meta["scores"]["rank"] == 312
    assert merged_meta["scores"]["final_entries"] == 805
    assert merged_meta["scores"]["partition"] == "test"
    assert merged_meta["final_result"] is final


def test_run_sort_key_accepts_meta_created_and_facts_created() -> None:
    assert run_sort_key(_run("run-a", facts={"created": "2026-11-24"}))[0] == "2026-11-24"
    assert run_sort_key(_run("run-b", meta={"created": "2026-11-23"}))[0] == "2026-11-23"
    assert run_sort_key(_run("run-c", meta={"created_at": "2026-11-22T10:00:00Z"}))[0] == (
        "2026-11-22T10:00:00Z"
    )


def test_run_workstream_buckets_quantum_and_infrastructure() -> None:
    assert run_workstream(_run("q024-dqi-peephole")) == "vqcc"
    assert run_workstream(_run("bmb-probe")) == "biomodelbench"
    assert run_workstream(_run("agh-dallas-gpu-probe")) == "infrastructure"
    assert run_workstream(_run("k223-execution-rehearsal")) == "virtual-cell"


def test_campaign_chapters_group_recurring_campaigns_once() -> None:
    items = [
        (_run("q024-dqi-peephole"), None),
        (_run("k206-l3-swap"), None),
        (_run("q001-setup"), None),
    ]

    chapters = _campaign_chapters(items)

    assert [chapter["key"] for chapter in chapters] == ["vqcc", "k206"]
    assert [run.run_id for run, _ in chapters[0]["members"]] == [
        "q024-dqi-peephole",
        "q001-setup",
    ]
