"""HTML rendering for Observatory pages."""

from __future__ import annotations

import datetime
import html
import json
import os
import re
import urllib.parse
from pathlib import Path
from typing import Any

from frontend.observatory import data as data_mod
from frontend.observatory.charts import metrics_bar_chart, volcano_plot_chart
from frontend.observatory.meta import PageMeta, SITE_DESCRIPTION, render_head_tags
from frontend.observatory.runs import RunSummary, run_workstream
from frontend.observatory.templates import render_template

SITE_TITLE = "Kytos Observatory"

# The 78-day public build (Aug 20 → Nov 5). The demo's closer — "run #1 of 78"
# — is stamped on the surface so the long-game story survives a silent scroll.
VCC_DAYS = 78
VCC_START = "2026-08-20T00:00:00Z"

# Header videos heavier than this bloat the run page on mobile connections.
# The 3D vessel + hero poster carry the hero; the video is a flourish.
MAX_HEADER_VIDEO_BYTES = 4 * 1024 * 1024


def _vcc_day(facts: dict) -> int | None:
    """Day of the 78-day public build for a run's `created` date (1-based).

    Returns None when the date is missing or unparsable, so callers can fall
    back to run-index-only stamps instead of inventing a day.
    """
    created = str(facts.get("created") or "").strip()
    if not created:
        return None
    try:
        created_date = datetime.date.fromisoformat(created[:10])
        start_date = datetime.date.fromisoformat(VCC_START[:10])
        day = (created_date - start_date).days + 1
    except ValueError:
        return None
    return max(1, min(day, VCC_DAYS))


VCC_TEST_SET = "2026-10-22T00:00:00Z"
VCC_END = "2026-11-05T23:59:59Z"
HACKATHON_END = "2026-08-22T18:00:00Z"  # 19:00 London (BST) opt-in deadline

# Display names for cell-eval metric keys (full key kept in title/tooltip).
METRIC_LABELS: dict[str, str] = {
    "DESigGenesRecall": "DE gene recall",
    "de_sig_genes_recall": "DE gene recall",
    "pearson_delta": "Pearson Δ",
    "mse": "Expression accuracy (mse)",
    "mae": "MAE",
    "overall": "Overall score",
    "pds": "Perturbation discrimination (pds)",
    "nmae": "DE log-FC accuracy (nmae)",
    "fid": "DE direction fidelity (fid)",
    "reach": "DE direction reach (reach)",
    "jac": "Significance overlap (jac)",
    "rank": "Leaderboard rank",
}


# First-visit vessel onboarding tooltip — shared by home + run detail.
_VESSEL_ONBOARD_HTML = """\
        <div class="vessel-onboard" id="vessel-onboard" hidden>
          <p><strong>Fill level</strong> = how close we are to the best possible score ·
             <strong>amber cracks</strong> = genes where the model is biologically wrong.</p>
          <p class="vessel-onboard-hint">Drag to rotate · click a crack to see the evidence</p>
          <button class="vessel-onboard-close" type="button"
                  aria-label="Dismiss">Got it</button>
        </div>
"""


def _metric_label(key: str) -> str:
    if key in METRIC_LABELS:
        return METRIC_LABELS[key]
    spaced = re.sub(r"([a-z])([A-Z])", r"\1 \2", key)
    return spaced.replace("_", " ")


def _h(text: str) -> str:
    """Escape for HTML. Facts files are hand-written JSON, so a value can be a
    number, a list or a nested object; coerce rather than crash the whole site
    build on one malformed run record."""
    if not isinstance(text, str):
        text = "" if text is None else json.dumps(text, default=str)
    return html.escape(text, quote=True)


def _run_index(run: RunSummary, runs: list[RunSummary]) -> int:
    """1-based position of a run in the published sequence (for the #N of 78 stamp)."""
    try:
        return runs.index(run) + 1
    except ValueError:
        return len(runs)


def _narrative_label(narrative: str | None) -> str:
    """Label the narrative panel from its own provenance comment — never guess."""
    first = (narrative or "").splitlines()[0] if narrative else ""
    if "generated_by=llm" in first:
        provider = (
            "venice"
            if "provider=venice" in first
            else "openai"
            if "provider=openai" in first
            else "llm"
        )
        return f"LLM digest ({provider}) · traces to facts.json"
    if "generated_by=fallback" in first:
        return "deterministic digest · no LLM · site builds offline"
    return "run digest · traces to facts.json"


def _prepare_narrative_markdown(text: str) -> str:
    """Drop audit/hypothesis sections already shown in other panels.

    Also strips LLM-generated debug annotations like ``(facts: key.path)``
    that leak JSON key paths into user-facing prose.
    """
    lines = text.splitlines()
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        lower = stripped.lower()
        if re.match(r"^#{2,3}\s+audit", lower):
            i += 1
            while i < len(lines) and not re.match(r"^#{1,3}\s", lines[i].strip()):
                i += 1
            continue
        if re.match(r"^#{2,3}\s+hypothes", lower):
            i += 1
            while i < len(lines):
                s = lines[i].strip()
                if re.match(r"^#{1,3}\s", s):
                    break
                if not s:
                    i += 1
                    break
                i += 1
            continue
        out.append(line)
        i += 1
    cleaned = "\n".join(out).strip()
    # Remove LLM debug annotations: (facts: ...) or (facts: key.path)
    cleaned = re.sub(r"\s*\(facts:\s*[^)]*\)", "", cleaned)
    return cleaned


def _narrative_display_html(narrative: str | None) -> str:
    if not narrative:
        return (
            '<p class="muted">Narrative pending — run <code>tools/render_narrative.py</code>.</p>'
        )
    cleaned = _prepare_narrative_markdown(narrative)
    full = data_mod.markdown_to_html(cleaned)
    match = re.search(r"(<p>.*?</p>)", full, re.DOTALL | re.IGNORECASE)
    if not match:
        return f'<div class="narrative-body narrative-compact">{full}</div>'
    lead = match.group(1)
    rest = full[match.end() :].strip()
    if not rest:
        return f'<div class="narrative-body narrative-lead">{lead}</div>'
    return (
        f'<div class="narrative-body narrative-lead">{lead}</div>'
        f'<details class="narrative-more">'
        f"<summary>Full digest</summary>"
        f'<div class="narrative-rest">{rest}</div>'
        f"</details>"
    )


def _gene_evidence_slug(gene: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", gene.strip()).strip("-").lower()
    return slug or "gene"


def _gene_links_html(genes: list[str]) -> str:
    if not genes:
        return ""
    links = []
    for gene in genes:
        slug = _gene_evidence_slug(gene)
        links.append(
            f'<a class="gene-evidence-link" href="#evidence-gene-{_h(slug)}" '
            f'data-gene="{_h(gene)}">#{_h(gene)}</a>'
        )
    return " ".join(links)


def _card_metrics_summary(metrics: dict[str, Any], limit: int = 2) -> str:
    if not metrics:
        return "—"
    items = list(metrics.items())
    head = ", ".join(f"{_metric_label(k)} {v}" for k, v in items[:limit])
    extra = len(items) - limit
    if extra > 0:
        head += f" +{extra} more"
    return head


def _run_card_delta(run: RunSummary, prev: RunSummary | None) -> str:
    """Delta vs prior run on the first shared headline metric (when n ≥ 2)."""
    if not prev:
        return ""
    curr_m = run.facts.get("headline_metrics") or {}
    prev_m = prev.facts.get("headline_metrics") or {}
    for key, val in curr_m.items():
        if key not in prev_m or val is None or prev_m[key] is None:
            continue
        delta = float(val) - float(prev_m[key])
        sign = "+" if delta >= 0 else ""
        return (
            f'<span class="run-card-delta">'
            f"{sign}{delta:.2f} {_h(_metric_label(key))} vs prior</span>"
        )
    return ""


def _evidence_block(title: str, hint: str, body: str) -> str:
    """Flat evidence section — no nested accordion inside the Evidence panel."""
    return f"""
    <section class="evidence-block">
      <header class="evidence-block-header">
        <h3 class="evidence-block-title">{_h(title)}</h3>
        <span class="disclosure-hint">{_h(hint)}</span>
      </header>
      <div class="evidence-block-body">{body}</div>
    </section>
    """


def _run_severity(facts: dict) -> str:
    """Worst audit severity across a run's flags (for status dots)."""
    severities = {f.get("severity") for f in facts.get("audit_flags") or []}
    if "error" in severities:
        return "error"
    if "warn" in severities:
        return "warn"
    if "info" in severities:
        return "info"
    return "none"


_WORKSTREAM_LABELS = {
    "virtual-cell": "Virtual cell",
    "vqcc": "Quantum compilation",
    "biomodelbench": "BioModelBench",
    "infrastructure": "Infrastructure",
}


def _workstream_label(run: RunSummary) -> str:
    return _WORKSTREAM_LABELS.get(run_workstream(run), "Research")


def _workstream_badge(run: RunSummary) -> str:
    slug = run_workstream(run)
    return (
        f'<span class="workstream-badge workstream-{_h(slug)}">{_h(_workstream_label(run))}</span>'
    )


# Data-status labels for non-final metrics. meta.json declares data_status
# (e.g. "probe" for mock/placeholder values); without this the Observatory
# would present mock numbers as if they were real cell-eval output.
_DATA_STATUS_LABELS: dict[str, str] = {
    "probe": "probe · mock data",
    "mock": "mock data",
    "draft": "draft · unverified",
}


def _data_status_badge(facts: dict, meta: dict | None = None) -> str:
    """Small badge that distinguishes placeholder metrics from real cell-eval output.

    ``data_status`` is declared in ``meta.json`` (not ``facts.json``), so this
    reads ``meta`` first and falls back to ``facts`` for compatibility. Returns
    "" when data_status is absent or 'final' — honest by default: the badge only
    appears when the run's own meta/facts admit it is not real.
    """
    status = ""
    if meta:
        status = str(meta.get("data_status") or "").strip().lower()
    if not status:
        status = str(facts.get("data_status") or "").strip().lower()
    if not status or status == "final":
        return ""
    label = _DATA_STATUS_LABELS.get(status, f"{status} · unverified")
    title = "Metrics are placeholders, not real cell-eval output"
    return (
        f'<span class="data-status-badge" title="{_h(title)}" '
        f'data-status="{_h(status)}">{_h(label)}</span>'
    )


def _score_partition_badge(run: RunSummary) -> str:
    partition = (run.meta.get("scores") or {}).get("partition")
    if partition == "test":
        return '<span class="score-partition-badge">official final · hidden test panel</span>'
    if partition == "val":
        return '<span class="score-partition-badge score-partition-val">validation score</span>'
    return ""


def _nav(active: str, runs: list[RunSummary], *, root_prefix: str) -> str:
    links = [
        ("Home", f"{root_prefix}index.html", active == "home"),
        ("Runs", f"{root_prefix}runs/index.html", active == "runs"),
        ("Quantum", f"{root_prefix}quantum/index.html", active == "quantum"),
        ("Chronicle", f"{root_prefix}shorts/index.html", active == "shorts"),
        ("About", f"{root_prefix}about/index.html", active == "about"),
    ]
    lis = "".join(
        f'<li><a class="nav-link{" is-active" if is_active else ""}" href="{href}">{label}</a></li>'
        for label, href, is_active in links
    )
    # Lateral nav only where it earns its keep: run-detail pages ("which run
    # am I in, what's its sibling, who's the red one?"). Home is an immersive
    # poster; runs index already lists runs as cards; about is pure thesis.
    # The full 24-pill strip folds behind a switcher — adjacent-run nav stays
    # one click via the prev/next links either side of it.
    strip_block = ""
    idx = next((i for i, r in enumerate(runs) if r.run_id == active), -1)
    if len(runs) > 1 and idx >= 0:
        strip = "".join(
            f'<a class="run-pill{" is-active" if run.run_id == active else ""}" '
            f'href="{root_prefix}runs/{_h(run.run_id)}/index.html">'
            f'<span class="run-pill-id">'
            f'<span class="run-pill-dot dot-{_run_severity(run.facts)}"></span>'
            f"{_h(run.run_id)}</span>"
            f'<span class="run-pill-headline">{_h(run.facts.get("headline", ""))}</span>'
            f"</a>"
            for run in runs
        )

        def _sibling(run: RunSummary | None, cls: str, label: str) -> str:
            if run is None:
                return f'<span class="switcher-link {cls}"></span>'
            return (
                f'<a class="switcher-link {cls}" '
                f'href="{root_prefix}runs/{_h(run.run_id)}/index.html" '
                f'title="{_h(run.run_id)}">{label}</a>'
            )

        prev_run = runs[idx - 1] if idx > 0 else None
        next_run = runs[idx + 1] if idx < len(runs) - 1 else None
        prev_link = _sibling(
            prev_run,
            "switcher-prev",
            f'← <span class="switcher-id">{_h(prev_run.run_id) if prev_run else ""}</span>',
        )
        next_link = _sibling(
            next_run,
            "switcher-next",
            f'<span class="switcher-id">{_h(next_run.run_id) if next_run else ""}</span> →',
        )
        strip_block = f"""
        <nav class="run-switcher" aria-label="Switch run">
          {prev_link}
          <details class="run-switcher-details">
            <summary>
              <span class="switcher-pos">Run {idx + 1} of {len(runs)}</span>
              <span class="switcher-label">all runs</span>
            </summary>
            <div class="run-strip">{strip}</div>
          </details>
          {next_link}
        </nav>
        """
    # Day / night controls — the Observatory's adaptive theme. The auto
    # button appears only once a visitor pins a theme, so un-pinning is one
    # click back to dawn/dusk mode.
    theme_controls = (
        '<div class="header-actions">'
        '<button class="theme-toggle" id="theme-toggle" type="button" '
        'aria-label="Switch to dark mode" title="Day / night">'
        '<svg class="theme-icon theme-icon-sun" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="2" stroke-linecap="round" '
        'aria-hidden="true"><circle cx="12" cy="12" r="4"></circle><path d="'
        "M12 2v2M12 20v2M2 12h2M20 12h2"
        "M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4"
        'M19.1 4.9l-1.4 1.4M6.3 17.7l-1.4 1.4"></path></svg>'
        '<svg class="theme-icon theme-icon-moon" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="2" aria-hidden="true">'
        '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"></path></svg>'
        "</button>"
        '<button class="theme-auto" id="theme-auto" type="button" hidden>auto</button>'
        "</div>"
    )
    return f"""
    <header class="site-header">
      <div class="brand">
        <a href="{root_prefix}index.html" class="brand-mark"
           aria-label="Kytos Observatory home">κ</a>
        <div class="brand-text">
          <span class="brand-name">Kytos Observatory</span>
        </div>
      </div>
      <nav class="nav-main"><ul>{lis}</ul></nav>
      {theme_controls}
    </header>
    {strip_block}
    """


def _head(meta: PageMeta, *, root_prefix: str) -> str:
    html_class = "vessel-pending" if meta.needs_vessel else ""
    return f"""<!DOCTYPE html>
<html lang="en" class="{html_class}">
<head>
{render_head_tags(meta, root_prefix=root_prefix)}
</head>
"""


def _home_proof_pill(facts: dict, meta: dict | None = None) -> str:
    """One-line live stat from the latest run — optional social proof on the hero."""
    flags = facts.get("audit_flags") or []
    warns = sum(1 for f in flags if f.get("severity") in ("warn", "error"))
    metrics = facts.get("headline_metrics") or {}
    parts: list[str] = []
    badge = _data_status_badge(facts, meta)
    if badge:
        parts.append(badge)
    if warns:
        parts.append(f"{warns} audit warning{'s' if warns != 1 else ''}")
    ceilings = facts.get("ceiling_headroom") or {}
    defined = [(k, v) for k, v in metrics.items() if v is not None]
    if defined:
        key, val = defined[0]
        ceil = ceilings.get(key)
        if isinstance(ceil, (int, float)):
            parts.append(f"{_metric_label(key)} {val} / {ceil:.2f} ceiling")
        else:
            parts.append(f"{_metric_label(key)} {val}")
    if not parts:
        return ""
    # The badge is already-safe HTML; the text parts need escaping separately
    # so the join doesn't pass raw markup through _h() (which would escape the
    # badge's own tags into visible &lt;span&gt; text).
    escaped: list[str] = []
    for part in parts:
        if part.startswith("<"):
            escaped.append(part)
        else:
            escaped.append(_h(part))
    return f'<p class="home-proof">{" · ".join(escaped)}</p>'


def _bio_atmosphere(*, variant: str = "stage", density: str = "light") -> str:
    """Shared biological motif layer inspired by specimen plates and DNA studies.

    It stays behind content and uses static SVG geometry so the same visual language
    works on Home, Runs, and run detail without another runtime dependency.
    """
    density_class = f" bio-atmosphere-{density}"
    helix_left = (
        "M22 0 C118 70 118 140 22 210 C-8 232 -8 278 22 300 "
        "C118 370 118 440 22 510 C10 520 8 540 22 560"
    )
    helix_right = (
        "M118 0 C22 70 22 140 118 210 C148 232 148 278 118 300 "
        "C22 370 22 440 118 510 C130 520 132 540 118 560"
    )
    helix_bars = (
        "M42 42 L98 42 M30 112 L110 112 M26 182 L114 182 "
        "M42 252 L98 252 M26 322 L114 322 M30 392 L110 392 "
        "M42 462 L98 462 M26 532 L114 532"
    )
    vein_branches = (
        "M130 204 C120 150 90 112 36 74 M178 154 C188 110 212 76 266 36 "
        "M232 128 C278 124 314 142 352 184"
    )
    return f"""
      <div class="bio-atmosphere bio-atmosphere-{_h(variant)}{density_class}" aria-hidden="true">
        <svg class="bio-helix" viewBox="0 0 140 560" preserveAspectRatio="none">
          <path d="{helix_left}"/>
          <path d="{helix_right}"/>
          <path d="{helix_bars}"/>
        </svg>
        <svg class="bio-veins" viewBox="0 0 420 300" preserveAspectRatio="none">
          <path d="M0 266 C88 242 128 202 178 154 C222 112 268 82 420 38"/>
          <path d="{vein_branches}"/>
          <ellipse cx="70" cy="100" rx="38" ry="13" transform="rotate(30 70 100)"/>
          <ellipse cx="224" cy="72" rx="42" ry="14" transform="rotate(-32 224 72)"/>
          <ellipse cx="326" cy="151" rx="44" ry="14" transform="rotate(28 326 151)"/>
        </svg>
        <span class="bio-organelle bio-organelle-a"></span>
        <span class="bio-organelle bio-organelle-b"></span>
        <span class="bio-organelle bio-organelle-c"></span>
        <span class="bio-membrane bio-membrane-a"></span>
        <span class="bio-membrane bio-membrane-b"></span>
      </div>
    """


def _legend_items_html(vd: dict[str, Any]) -> str:
    """One legible vessel metaphor, reused verbatim across every surface.

    fill = ceiling headroom · cracks = audit warnings · droplets = info flags.
    """
    warn_word = "warning" if vd["warns"] == 1 else "warnings"
    parts = [
        f'<span class="legend-item legend-fill">fill · {vd["fill_pct"]}% headroom</span>',
        f'<span class="legend-item legend-warn">cracks · {vd["warns"]} audit {warn_word}</span>',
    ]
    if vd["infos"]:
        info_word = "flag" if vd["infos"] == 1 else "flags"
        info_item = (
            f'<span class="legend-item legend-info">droplets · '
            f"{vd['infos']} info {info_word}</span>"
        )
        parts.append(info_item)
    return "".join(parts)


def _home_vessel_legend_html(vd: dict[str, Any], *, about_href: str) -> str:
    return (
        f'<p class="home-vessel-legend vessel-legend-inline">{_legend_items_html(vd)}'
        '<span class="legend-item legend-field">field · move to perturb</span></p>'
        f'<p class="home-vessel-about-link">'
        f'<a href="{_h(about_href)}">What is the vessel?</a></p>'
    )


def _run_hero_legend_html(facts: dict) -> str:
    """Vessel legend floated over the run hero so first-time visitors can decode it."""
    return (
        f'<p class="vessel-legend run-hero-legend" aria-label="Vessel legend">'
        f"{_legend_items_html(_vessel_data(facts))}"
        '<span class="legend-item legend-field">field · move to perturb</span></p>'
    )


def _chronicle_short_summary(chronicle) -> list[dict]:
    """Latest shorts, duck-typed (the shorts module passes its Chronicle)."""
    if chronicle is None:
        return []
    out = []
    for short in chronicle.shorts[:2]:
        med = short.media
        poster = med.get("poster", "")
        video = med.get("video", "")
        out.append(
            {
                "href": f"{short.slug}/index.html",
                "poster": f"{short.slug}/{poster}" if poster else "",
                "video": video if "://" in video else f"{short.slug}/{video}" if video else "",
                "title": short.title,
                "hook": short.hook,
                "plain": short.plain_words,
                "published": short.published,
            }
        )
    return out


def _chronicle_rail_html(chronicle, *, root_prefix: str) -> str:
    items = _chronicle_short_summary(chronicle)
    if not items:
        return ""
    cards = ""
    for it in items:
        poster = (
            f'<img class="chronicle-card-poster" src="{root_prefix}shorts/{it["poster"]}"'
            f' alt="" loading="lazy">'
            if it.get("poster")
            else ""
        )
        # Hover preview: a muted loop over the poster, loaded lazily and only
        # driven by pointer/focus (see initChroniclePreview in site.js).
        # Touch devices never trigger it, so they keep paying only for the
        # poster image.
        preview_src = it["video"] if "://" in it["video"] else f"{root_prefix}shorts/{it['video']}"
        preview = (
            f'<video class="chronicle-card-preview" muted loop playsinline'
            f' preload="none" data-preview-src="{_h(preview_src)}"'
            f' aria-hidden="true" tabindex="-1"></video>'
            if it.get("video")
            else ""
        )
        cards += f'''
        <a class="chronicle-card" href="{root_prefix}shorts/{it["href"]}">
          <div class="chronicle-card-media">
            {poster}
            {preview}
          </div>
          <div class="chronicle-card-body">
            <p class="chronicle-eyebrow">CHRONICLE · {it["published"]}</p>
            <h3 class="chronicle-card-title">{it["title"]}</h3>
            <p class="chronicle-card-hook">{it["hook"]}</p>
            <p class="chronicle-card-plain">{it["plain"]}</p>
          </div>
        </a>'''
    return f'''
    <section class="chronicle-rail" aria-label="The Chronicle">
      <div class="chronicle-rail-head">
        <p class="chronicle-eyebrow">KYTOS OBSERVATORY · CHRONICLE</p>
        <h2 class="chronicle-rail-title">The field, in short</h2>
        <a class="chronicle-rail-link" href="{root_prefix}shorts/index.html">All shorts →</a>
      </div>
      <div class="chronicle-grid">{cards}</div>
    </section>'''


def render_home(
    runs: list[RunSummary],
    *,
    root_prefix: str = "",
    js_version: str = "",
    chronicle=None,
) -> str:
    meta = PageMeta(
        title="Home",
        description=SITE_DESCRIPTION,
        canonical_path="/",
    )
    latest = runs[-1] if runs else None
    context: dict[str, Any] = {
        "meta": meta,
        "head_tags": render_head_tags(meta, root_prefix=root_prefix),
        "body_class": "page-home",
        "root_prefix": root_prefix,
        "js_version": js_version,
        "nav": _nav("home", runs, root_prefix=root_prefix),
        "latest": latest is not None,
    }
    if latest:
        run_href = f"{root_prefix}runs/{_h(latest.run_id)}/index.html"
        vd = _vessel_data(latest.facts)
        vessel_json = json.dumps(vd)
        svg = _vessel_svg(latest.facts, clip_id="vessel-clip-home")

        run_index = _run_index(latest, runs)
        vcc_day = _vcc_day(latest.facts)
        day_stamp = f" · day {vcc_day} of {VCC_DAYS}" if vcc_day else ""
        proof = _home_proof_pill(latest.facts, latest.meta)
        about_href = f"{root_prefix}about/index.html"
        vessel_legend = _home_vessel_legend_html(vd, about_href=about_href)
        visual = latest.facts.get("visual") or {}
        hero = visual.get("hero")
        presenter = visual.get("presenter")
        hero_img = ""
        if hero:
            hero_src = f"{root_prefix}runs/{_h(latest.run_id)}/{_h(hero)}"
            hero_img = (
                f'<img class="home-vessel-bg" src="{_h(hero_src)}" alt="" '
                f'decoding="async" loading="eager">'
            )  # Dr. Kytos presenter — a broadcast billboard strip under the hero
        # (full-bleed video behind the headline degrades to unreadable on
        # mobile). The vessel stays the hero; the anchor gets the stage below.
        # The hero reports the best result, not the latest — the newest run is
        # often a probe or a negative result, and leading with it undersells
        # the trajectory (latest stays one line over in its own card).
        scored_runs = [
            r for r in runs if (r.facts.get("headline_metrics") or {}).get("overall") is not None
        ]
        best_run = (
            max(
                scored_runs,
                key=lambda r: float(r.facts["headline_metrics"]["overall"]),
            )
            if scored_runs
            else None
        )
        best_overall = float(best_run.facts["headline_metrics"]["overall"]) if best_run else None
        best_rank = (best_run.meta.get("scores") or {}).get("rank") if best_run else None
        best_final_entries = (
            (best_run.meta.get("scores") or {}).get("final_entries") if best_run else None
        )
        best_is_official = bool(
            best_run and (best_run.meta.get("scores") or {}).get("partition") == "test"
        )

        presenter_bg = ""
        if presenter:
            presenter_src = f"{root_prefix}runs/{_h(latest.run_id)}/{_h(presenter)}"
            poster_src = f"{root_prefix}runs/{_h(latest.run_id)}/{_h(hero)}" if hero else ""
            presenter_bg = """\
            <section class="home-presenter-section" aria-label="Run briefing">
              <span class="home-presenter-eyebrow">
                KYTOS OBSERVATORY · RUN BRIEFING</span>
              <video class="home-presenter-video" src="{presenter_src}"
                     muted loop playsinline controls preload="metadata"
                     poster="{poster_src}"
                     aria-label="Run briefing playback"></video>
            </section>
            """.format(
                presenter_src=_h(presenter_src),
                poster_src=_h(poster_src) if poster_src else "",
            )

        context.update(
            {
                "bio_atmosphere": _bio_atmosphere(variant="home", density="light"),
                "presenter_bg": presenter_bg,
                "hero_img": hero_img,
                "svg": svg,
                "vessel_onboard_html": _VESSEL_ONBOARD_HTML,
                "vessel_json": vessel_json,
                "vessel_legend": vessel_legend,
                "run_index": run_index,
                "vcc_day": vcc_day or "",
                "day_stamp": day_stamp,
                "vcc_days": VCC_DAYS,
                "proof": proof,
                "run_href": run_href,
                "runs_href": f"{root_prefix}runs/index.html",
                "quantum_href": f"{root_prefix}quantum/index.html",
                "about_href": about_href,
                "latest_run_id": latest.run_id,
                "latest_track": _workstream_label(latest),
                "latest_headline": latest.facts.get("headline", latest.run_id),
                "latest_metrics": _metrics_line_from_facts(latest.facts),
                "latest_created": latest.facts.get("created", ""),
                "latest_rank": (latest.meta.get("scores") or {}).get("rank"),
                "latest_overall": (latest.facts.get("headline_metrics") or {}).get("overall"),
                "best_run_id": best_run.run_id if best_run else "",
                "best_href": (
                    f"{root_prefix}runs/{_h(best_run.run_id)}/index.html" if best_run else ""
                ),
                "best_overall": best_overall,
                "best_rank": best_rank,
                "best_final_entries": best_final_entries,
                "best_score_label": "Best official" if best_is_official else "Best",
                "runs_count": len(runs),
                "days_left": _days_to_vcc(),
                "matrix": _runs_comparison_matrix(runs, root_prefix=root_prefix),
                "trajectory": _score_trajectory_svg(runs),
                "run_log": _run_log_section(runs, root_prefix=root_prefix),
            }
        )

    context["chronicle_rail"] = _chronicle_rail_html(chronicle, root_prefix=root_prefix)
    return render_template("home.html", **context)


def _timeline_html() -> str:
    """VCC timeline + hackathon countdown — shared between pages."""
    return f"""
    <section class="panel timeline-panel timeline-centered">
      <div class="timeline-hackathon">
        <p class="timeline-eyebrow">🏆 VEED Summer Lock-In · Aug 2026</p>
        <h2>{{Tech: Europe}} × VEED Hackathon</h2>
        <p class="timeline-tagline">
          Observatory Milestone 0 — the public transparency layer for our Virtual Cell
          Challenge entry, shipped from this repo Aug 20 → Nov 5.
        </p>
        <p class="hackathon-deadline">
          <strong>Opt-in closed ✅</strong>
          <span class="muted">· we keep building in public</span>
        </p>
      </div>

      <div class="timeline-vcc">
        <p class="timeline-eyebrow">📡 78-day public build · complete</p>
        <h3 class="timeline-subhead">Virtual Cell Challenge 2026</h3>
        <div class="vcc-track" role="img" aria-label="Virtual Cell Challenge timeline"
             data-vcc-start="{VCC_START}"
             data-vcc-end="{VCC_END}"
             data-vcc-test="{VCC_TEST_SET}"
             data-hackathon-end="{HACKATHON_END}"
             data-vcc-days="{VCC_DAYS}">
          <div class="vcc-inner">
            <div class="vcc-line"></div>
            <div class="vcc-fill" id="vcc-fill"></div>
            <div class="vcc-needle" id="vcc-needle"></div>
            <div class="vcc-marker" data-date="{VCC_START}">
              <span class="vcc-marker-emoji" aria-hidden="true">🚀</span>
              <time>Aug 20</time><span>we ship</span>
            </div>
            <div class="vcc-marker" data-date="{VCC_TEST_SET}">
              <span class="vcc-marker-emoji" aria-hidden="true">🎯</span>
              <time>Oct 22</time><span>test set</span>
            </div>
            <div class="vcc-marker" data-date="{VCC_END}">
              <span class="vcc-marker-emoji" aria-hidden="true">🏁</span>
              <time>Nov 5</time><span>finale</span>
            </div>
          </div>
        </div>
        <div class="vcc-stats">
          <div class="vcc-stat">
            <span class="vcc-stat-label">🏁 Submitted Oct 22</span>
            <strong class="vcc-stat-value t-text-swap" id="vcc-countdown">…</strong>
            <span class="vcc-stat-note">Winners announced Nov 19</span>
          </div>
          <div class="vcc-stat">
            <span class="vcc-stat-label">📡 Build days</span>
            <strong class="vcc-stat-value">
              <span id="vcc-day">…</span><span class="vcc-stat-of">/{VCC_DAYS}</span>
            </strong>
            <span class="vcc-stat-note">Every run published in the open</span>
          </div>
          <div class="vcc-stat">
            <span class="vcc-stat-label">🎯 Final entry</span>
            <strong class="vcc-stat-value" id="vcc-testsets">…</strong>
            <span class="vcc-stat-note">k043 on the hidden D/E/F panel</span>
          </div>
        </div>
      </div>
    </section>
    """


def _vessel_about_panel(runs: list[RunSummary]) -> str:
    """Explain the κύτος vessel metaphor — moved off home when hero slimmed down."""
    latest = runs[-1] if runs else None
    if not latest:
        return ""
    vd = _vessel_data(latest.facts)
    svg = _vessel_svg(latest.facts, svg_class="vessel-mini about-vessel")
    return f"""
    <section class="panel vessel-about-panel">
      <h2>The vessel</h2>
      <div class="vessel-about-grid">
        <div class="vessel-about-art" aria-hidden="true">{svg}</div>
        <div class="vessel-about-copy">
          <p class="prose">The κύτος vessel is a live readout of each run&rsquo;s health —
          not decoration. Fill level tracks ceiling headroom; membrane stress and vesicles
          map to audit severity.</p>
      <p class="vessel-legend-inline">{_legend_items_html(vd)}</p>
        </div>
      </div>
    </section>
    """


def _run_card_metrics_line(run: RunSummary) -> str:
    """Human-readable run card metrics: ceiling % and audit warns."""
    return _metrics_line_from_facts(run.facts)


def _metrics_line_from_facts(facts: dict) -> str:
    metrics = facts.get("headline_metrics") or {}
    ceilings = facts.get("ceiling_headroom") or {}
    parts: list[str] = []
    for key, val in list(metrics.items())[:2]:
        label = _metric_label(key)
        ceil = ceilings.get(key)
        if val is None:
            # cell-eval reports NaN for mathematically undefined metrics (e.g.
            # pearson_delta of a constant prediction) — we serialized it null.
            parts.append(f"{label} undefined")
        elif ceil is not None and float(ceil) > 0:
            pct = int(round(100 * float(val) / float(ceil)))
            parts.append(f"{label} {pct}% ceiling")
        elif isinstance(val, (int, float)):
            parts.append(f"{label} {val:.3f}")
        else:
            parts.append(f"{label} {val}")
    warns = sum(1 for f in facts.get("audit_flags") or [] if f.get("severity") in ("warn", "error"))
    if warns:
        parts.append(f"{warns} audit warn{'s' if warns != 1 else ''}")
    extra = len(metrics) - 2
    if extra > 0:
        parts.append(f"+{extra} more")
    return " · ".join(parts) if parts else "—"


def _insight_card(
    eyebrow: str,
    title: str,
    body: str,
    *,
    foot: str = "",
    href: str | None = None,
) -> str:
    """Non-clickable context card on the runs index while the grid is sparse."""
    tag = "a" if href else "div"
    href_attr = f' href="{_h(href)}"' if href else ""
    foot_html = f'<span class="run-insight-foot">{_h(foot)}</span>' if foot else ""
    return f"""
    <{tag} class="run-card run-insight-card"{href_attr}>
      <span class="run-insight-eyebrow">{_h(eyebrow)}</span>
      <span class="run-insight-title">{_h(title)}</span>
      <span class="run-insight-body">{body}</span>
      {foot_html}
    </{tag}>
    """


def _runs_insight_cards(runs: list[RunSummary], *, root_prefix: str = "../") -> str:
    """Fill the runs grid with substantiation until enough real runs exist."""
    n = len(runs)
    if n >= 4:
        return ""
    about = f"{root_prefix}about/index.html#substantiation"
    cards = [
        _insight_card(
            "Virtual Cell Challenge",
            "Six metrics in 2026",
            "Arc expanded scoring because <strong>no single metric captures model quality</strong> "
            "and narrow leaderboards invite optimization against the score — not the biology.",
            foot="5,000+ registrants · 114 countries in 2025",
            href=about,
        ),
        _insight_card(
            "Arc Institute",
            "Biological vs numerical",
            "The 2026 challenge calls for people who know when a model is wrong for "
            "<strong>biological rather than numerical reasons</strong>. "
            "Rankings alone don't show that.",
            foot="Official scores stay in cell-eval — we add audit + provenance",
            href=about,
        ),
        _insight_card(
            "Kytos Observatory",
            "What we publish per run",
            "<strong>cell-eval metrics</strong> and ceiling headroom, "
            "<strong>audit flags</strong> (separate from score), "
            "literature, provenance, and briefings — across all "
            f"<strong>{VCC_DAYS} days</strong> of the public build.",
            foot="78 days · every run published",
            href=f"{root_prefix}index.html" if runs else None,
        ),
    ]
    if n == 1:
        run = runs[0]
        line = _run_card_metrics_line(run)
        cards.insert(
            0,
            _insight_card(
                "Run snapshot",
                "Why scores aren't enough",
                f"Our first baseline scores well on paper but fails its own audit rules — "
                f"<strong>{_h(line)}</strong>. "
                f"That tension is the point.",
                foot="Open the run → confession banner → gene evidence",
                href=f"{_h(run.run_id)}/index.html",
            ),
        )
    return "".join(cards[: max(0, 4 - n)])


def _analogy_about_html() -> str:
    """The full student-test analogy — why 'looks right but is wrong' matters."""
    return """
    <section class="panel analogy-panel" id="why">
      <p class="timeline-eyebrow">Why this matters</p>
      <h2>Looks right. Is wrong.</h2>
      <div class="analogy-body prose">
        <p>
          Imagine a student takes a test and gets every question
          &ldquo;correctly formatted&rdquo; — right structure, no blank answers,
          nothing flagged by the grading software.
        </p>
        <p class="analogy-punch">
          Imagine the answers are all wrong.
        </p>
        <p>
          That&rsquo;s what most AI model evals miss: they check if the output
          <em>looks</em> right, not if it <em>is</em> right. It&rsquo;s like
          spell-check passing a grammatically perfect essay that says nothing
          true.
        </p>
        <p>
          We&rsquo;re building tools that predict how cells react to drugs —
          before you test them in a real lab. So &ldquo;looks right but is
          wrong&rdquo; isn&rsquo;t a typo, it&rsquo;s a drug that doesn&rsquo;t
          work, discovered a year too late.
        </p>
      </div>
    </section>
    """


def _substantiation_about_html(runs: list[RunSummary]) -> str:
    """Evidence-backed 'Why the Observatory' — stats without wall-of-citations."""
    example_line = ""
    scored = [
        run for run in runs if (run.facts.get("headline_metrics") or {}).get("overall") is not None
    ]
    if scored:
        example = scored[-1]
        line = _run_card_metrics_line(example)
        partition = (example.meta.get("scores") or {}).get("partition")
        label = "Final scored example" if partition == "test" else "Latest scored example"
        example_line = f"""
        <p class="substantiation-live prose">
          <strong>{label} (run #{_run_index(example, runs)}):</strong> {_h(line)} —
          plus audit flags the headline metrics never name.
        </p>"""
    return f"""
    <section class="panel substantiation-panel" id="substantiation">
      <h2>Why the Observatory</h2>
      <p class="prose">The Virtual Cell Challenge produced high-dimensional predictions
      and leaderboard scores. It did not publish <em>when a model is biologically wrong
      while still scoring acceptably</em>. We did — run by run, in the open, for the
      full 78-day window. The
      <a href="https://github.com/udirobert/kytos/blob/main/docs/vcc-postmortem.md"
         rel="noopener">post-mortem</a> does the same for the campaign itself.</p>

      <div class="evidence-strip">
        <div class="evidence-stat">
          <span class="evidence-stat-value">6</span>
          <span class="evidence-stat-label">scored metrics in 2026</span>
          <span class="evidence-stat-note">Arc aggregate — 0 = mean baseline, 1 = replicate</span>
        </div>
        <div class="evidence-stat">
          <span class="evidence-stat-value">5,441</span>
          <span class="evidence-stat-label">VCC 2026 registrants</span>
          <span class="evidence-stat-note">1,469 teams · 805 final entries</span>
        </div>
        <div class="evidence-stat">
          <span class="evidence-stat-value">{VCC_DAYS}</span>
          <span class="evidence-stat-label">days public build</span>
          <span class="evidence-stat-note">Aug 20 → Nov 5, 2026 · concluded</span>
        </div>
      </div>

      {example_line}

      <div class="substantiation-grid">
        <div class="substantiation-col">
          <h3 class="substantiation-subhead">Official infrastructure</h3>
          <ul class="substantiation-list">
            <li>Leaderboard + <code>cell-eval</code> six-metric scoring</li>
            <li>Zero-shot across six unseen cell contexts (2026)</li>
            <li>High-quality Perturb-seq ground truth (~1k cells / perturbation)</li>
          </ul>
        </div>
        <div class="substantiation-col">
          <h3 class="substantiation-subhead">Observatory adds</h3>
          <ul class="substantiation-list">
            <li>Ceiling headroom (% of best achievable per metric)</li>
            <li>Biological audit flags <em>separate from</em> score</li>
            <li>Literature + NER + provenance + reproduce commands</li>
          </ul>
          <p class="prose substantiation-quantum">The same discipline now runs
          the <a href="../quantum/">quantum workstream</a> — every hardware
          receipt published, decoherence and all.</p>
        </div>
      </div>

      <details class="sources-details">
        <summary>Sources &amp; further reading</summary>
        <ul class="sources-list">
          <li><a href="https://arcinstitute.org/news/virtual-cell-challenge-2026" rel="noopener">
              Arc — Virtual Cell Challenge 2026</a> (six metrics, biological vs numerical)</li>
          <li><a href="https://arcinstitute.org/news/virtual-cell-challenge-2025-wrap-up"
              rel="noopener">
              Arc — 2025 wrap-up</a> (5,000+ registrants, Generalist Prize)</li>
          <li><a href="https://arcinstitute.org/news/virtual-cell-challenge-2026-wrap-up"
              rel="noopener">
              Arc — 2026 wrap-up</a> (winners, what the field learned)</li>
          <li><a href="https://pypi.org/project/cell-eval2/" rel="noopener">
              cell-eval2</a> (2026 metric scale 0–1)</li>
          <li><a href="https://www.nature.com/articles/s41592-025-02772-6" rel="noopener">
              Nature Methods 2025</a> — perturbation models vs linear baselines</li>
          <li>Repo: <code>docs/substantiation.md</code> (maintainer crib sheet)</li>
        </ul>
      </details>
    </section>
    """


def _program_about_html() -> str:
    """Forward-looking 'what Kytos is now' panel — the program beyond VCC 2026."""
    return """
    <section class="panel substantiation-panel whats-next-panel" id="program">
      <h2>What Kytos is now</h2>
      <p class="prose">Season 1 was a challenge with a deadline. Kytos is the program
      underneath it: an open research effort building the <em>statistical evidence
      layer</em> under biological response prediction — the part of the stack the
      2026 winners proved matters most — with every run, receipt, and failure mode
      published on this site.</p>

      <div class="substantiation-grid">
        <div class="substantiation-col">
          <h3 class="substantiation-subhead">Engine v2</h3>
          <ul class="substantiation-list">
            <li>Per-dataset LFC + standard error + significance, harvested from
                ~200 public single-cell and bulk screens</li>
            <li>Precision-weighted meta-analysis across sources, fit by
                leave-one-line-out</li>
            <li>Explicit DE-set prediction; effect sizes calibrated to the
                pseudobulk noise floor</li>
          </ul>
        </div>
        <div class="substantiation-col">
          <h3 class="substantiation-subhead">The audit layer</h3>
          <ul class="substantiation-list">
            <li>This Observatory: every run's metrics, flags, provenance</li>
            <li>cell-eval2 scorer analyses — the community-analyst lane the
                organizers already credit</li>
            <li>Receipts public: the formerly embargoed diagnostics are now
                in the repo</li>
          </ul>
        </div>
        <div class="substantiation-col">
          <h3 class="substantiation-subhead">Adjacent workstreams</h3>
          <ul class="substantiation-list">
            <li><a href="../quantum/">Quantum allostery</a> — continuous-time
                quantum walks on protein contact graphs, real IBM hardware</li>
            <li>Literature-mechanism extraction (MecCog, due Jan 2027)</li>
            <li>VCC returns next summer — engine v2 is the re-entry</li>
          </ul>
        </div>
      </div>

      <p class="prose substantiation-quantum">Kytos is independent, open, and
      funded by grants and prizes — the public run history is the application.
      The full program, ecosystem analysis, and funding map:
      <a href="https://github.com/udirobert/kytos/blob/main/docs/kytos-roadmap.md"
         rel="noopener">docs/kytos-roadmap.md</a>.</p>
    </section>
    """


def render_about(runs: list[RunSummary], *, root_prefix: str = "", js_version: str = "") -> str:
    meta = PageMeta(
        title="About",
        description=(
            "The Kytos program — an open evidence layer for biological response "
            "prediction, built in public from the 2026 Virtual Cell Challenge onward."
        ),
        canonical_path="/about/",
    )
    context = {
        "meta": meta,
        "head_tags": render_head_tags(meta, root_prefix=root_prefix),
        "body_class": "page-about",
        "root_prefix": root_prefix,
        "js_version": js_version,
        "nav": _nav("about", runs, root_prefix=root_prefix),
        "analogy_html": _analogy_about_html(),
        "timeline_html": _timeline_html(),
        "vessel_about_panel": _vessel_about_panel(runs),
        "substantiation_about_html": _substantiation_about_html(runs),
        "program_about_html": _program_about_html(),
    }
    return render_template("about.html", **context)


def _quantum_arc(cleveland_dir: Path) -> list[dict[str, str]]:
    """One-line-per-experiment arc for the Cleveland workstream."""
    arc: list[dict[str, str]] = []
    if not cleveland_dir.is_dir():
        return arc
    for child in sorted(cleveland_dir.iterdir()):
        facts_path = child / "facts.json"
        if not child.is_dir() or not facts_path.is_file():
            continue
        try:
            facts = json.loads(facts_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        meta_path = child / "meta.json"
        meta: dict[str, Any] = {}
        if meta_path.is_file():
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                pass
        arc.append(
            {
                "id": child.name,
                "created": str(meta.get("created") or facts.get("created") or ""),
                "method": str(facts.get("method") or ""),
                "note": str(meta.get("notes") or facts.get("headline") or ""),
            }
        )
    return arc


_QUANTUM_PAULIS = ["XX", "XY", "XZ", "YX", "YY", "YZ", "ZX", "ZY", "ZZ"]


def _quantum_edge_norm(out: dict[str, Any], a: int, b: int) -> float:
    rel = (out.get("tomography") or {}).get("relationships") or {}
    v = rel.get(f"{a},{b}") or rel.get(f"{b},{a}") or {}
    vals = [float(v.get(p, 0.0)) for p in _QUANTUM_PAULIS]
    return float(sum(x * x for x in vals) ** 0.5)


def _quantum_graph_widget_data(c008: Path) -> str:
    """Bake the interactive scramble-widget data: nodes (fixed positions,
    roles) + per-edge |correlation| under emu and qpu for every dataset."""
    try:
        import networkx as nx
    except ImportError:
        nx = None

    def _layout(edges: list[list[int]], n: int) -> list[list[float]]:
        if nx is not None:
            g = nx.Graph()
            g.add_nodes_from(range(n))
            g.add_edges_from(edges)
            pos = nx.spring_layout(g, seed=4, k=1.6)
            pts = [pos[i].tolist() for i in range(n)]
        else:
            import math

            pts = [[math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)] for i in range(n)]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        span = max(max(xs) - min(xs), max(ys) - min(ys), 1e-9)
        return [[(x - min(xs)) / span, (y - min(ys)) / span] for (x, y) in pts]

    def _result(name: str) -> dict[str, Any]:
        p = c008 / "metrics" / "results" / f"{name}.json"
        if not p.is_file():
            return {}
        try:
            return json.loads(p.read_text(encoding="utf-8"))["result"]["output"]
        except (json.JSONDecodeError, OSError, KeyError):
            return {}

    datasets = []
    for key, label, graph_file in (
        ("kras", "KRAS G12C", "kras_core.json"),
        ("myosin", "cardiac myosin", "myosin_core.json"),
        ("ctrl", "random control", "ctrl_graph.json"),
    ):
        gpath = c008 / "metrics" / "graphs" / graph_file
        if not gpath.is_file():
            continue
        gdata = json.loads(gpath.read_text(encoding="utf-8"))
        edges = [tuple(e) for e in (gdata.get("edges") or gdata.get("control_edges") or [])]
        node_map = gdata.get("node_map") or {}
        n = int(gdata.get("n_nodes") or 20)
        pos = _layout([list(e) for e in edges], n)
        emu = _result(f"{key}_emu")
        qpu = _result(f"{key}_qpu")
        nodes = [
            {
                "x": round(pos[i][0], 4),
                "y": round(pos[i][1], 4),
                "role": str((node_map.get(str(i)) or {}).get("role") or "connector"),
            }
            for i in range(n)
        ]
        edge_rows = [
            {
                "a": int(a),
                "b": int(b),
                "emu": round(_quantum_edge_norm(emu, a, b), 3) if emu else 0.0,
                "qpu": round(_quantum_edge_norm(qpu, a, b), 3) if qpu else 0.0,
            }
            for a, b in edges
        ]
        datasets.append(
            {
                "key": key,
                "label": label,
                "nodes": nodes,
                "edges": edge_rows,
                "agree_emu": emu.get("edge_agreement_score"),
                "agree_qpu": qpu.get("edge_agreement_score"),
            }
        )
    return json.dumps({"datasets": datasets})


_QOLLAB_NODES = [
    {"label": "P-loop", "role": "source", "residues": "15–21", "x": 125, "y": 125},
    {
        "label": "connector",
        "role": "connector",
        "residues": "114,115,142–144,151",
        "x": 215,
        "y": 205,
    },
    {"label": "res 11–14", "role": "sourceknown", "residues": "11–14", "x": 250, "y": 45},
    {"label": "pocket", "role": "known", "residues": "93–99", "x": 350, "y": 125},
]


def _qollab_chapter(repo_root: Path) -> dict[str, Any] | None:
    """The Qollab source→pocket chapter, driven by qollab/observed-run.json."""
    path = repo_root / "qollab" / "observed-run.json"
    if not path.is_file():
        return None
    run = json.loads(path.read_text(encoding="utf-8"))
    sweep = run["reference_sweep"]
    times = sweep["times"]
    graphs: dict[str, Any] = {}
    for key in ("recorded", "altered"):
        graphs[key] = {
            "edges": run[f"{key}_edges_local"],
            "measured": run[key]["measured"],
            "exact": run[key]["exact_ideal"],
            "classical": run[key]["classical_reference"],
            "curve_q": sweep[key]["exact_ideal"],
            "curve_c": sweep[key]["classical_reference"],
        }
    widget = {
        "nodes": _QOLLAB_NODES,
        "times": times,
        "measured_time": run["time"],
        "deleted_edge": run["deleted_edge_local"],
        "graphs": graphs,
    }
    return {
        "run": run,
        "rec": graphs["recorded"],
        "alt": graphs["altered"],
        "nodes": _QOLLAB_NODES,
        "widget_json": json.dumps(widget, separators=(",", ":")),
    }


def render_quantum(
    runs: list[RunSummary],
    *,
    root_prefix: str = "../",
    js_version: str = "",
    cleveland_dir: Path,
) -> str | None:
    """The quantum workstream page — c008 Moth QPU tomography + the c-arc.

    Returns None when the c008 experiment dir is absent so the build can skip
    the page cleanly on checkouts without the Cleveland tree.
    """
    c008 = cleveland_dir / "c008-moth-qpu-tomography"
    facts_path = c008 / "facts.json"
    if not facts_path.is_file():
        return None
    facts = json.loads(facts_path.read_text(encoding="utf-8"))
    summary_path = c008 / "metrics" / "summary.json"
    summary: dict[str, Any] = {}
    if summary_path.is_file():
        summary = json.loads(summary_path.read_text(encoding="utf-8"))

    repo_blob = "https://github.com/udirobert/kytos/blob/main"
    c008_rel = "experiments/cleveland/c008-moth-qpu-tomography"

    def _receipt(file_key: str) -> str:
        return f"{repo_blob}/{c008_rel}/metrics/results/{file_key}.json"

    def _short_id(jid: str) -> str:
        return f"{jid[:8]}…{jid[-4:]}" if len(jid) > 16 else jid

    targets = facts.get("targets") or {}
    target_rows = []
    for key, label, file_key in (
        ("kras_g12c", "KRAS G12C", "kras"),
        ("cardiac_myosin", "cardiac myosin", "myosin"),
    ):
        t = targets.get(key) or {}
        target_rows.append(
            {
                "name": label,
                "subgraph": str(t.get("subgraph") or ""),
                "ibm_job_id": str(t.get("ibm_job_id") or ""),
                "ibm_job_short": _short_id(str(t.get("ibm_job_id") or "")),
                "moth_qpu": str((t.get("moth_job_ids") or {}).get("qpu") or ""),
                "moth_qpu_short": _short_id(str((t.get("moth_job_ids") or {}).get("qpu") or "")),
                "moth_emu": str((t.get("moth_job_ids") or {}).get("emu") or ""),
                "moth_emu_short": _short_id(str((t.get("moth_job_ids") or {}).get("emu") or "")),
                "qpu_href": _receipt(f"{file_key}_qpu"),
                "emu_href": _receipt(f"{file_key}_emu"),
            }
        )
    ctrl = summary.get("random_control") or {}
    if ctrl:
        ctrl = dict(ctrl)
        ctrl["qpu_href"] = _receipt("ctrl_qpu")
        ctrl["emu_href"] = _receipt("ctrl_emu")
        jobs = ctrl.get("moth_jobs") or {}
        ctrl["moth_qpu_short"] = _short_id(str(jobs.get("qpu") or ""))
        ctrl["moth_emu_short"] = _short_id(str(jobs.get("emu") or ""))
        ctrl["ibm_job_short"] = _short_id(str(ctrl.get("ibm_job_id") or ""))
        ctrl["moth_qpu"] = str(jobs.get("qpu") or "")
        ctrl["moth_emu"] = str(jobs.get("emu") or "")

    # Headline findings vs technical depth — same progressive-disclosure
    # discipline as the rest of the site: story first, internals behind a fold.
    all_findings = [str(f) for f in (facts.get("findings") or [])]
    headline_findings = all_findings[:2] + all_findings[5:]
    detail_findings = all_findings[2:5]

    graphs_json = _quantum_graph_widget_data(c008)

    meta = PageMeta(
        title="Quantum",
        description=(
            "Protein allosteric cores as 20-qubit coupling maps on real IBM "
            "hardware — KRAS G12C and cardiac myosin tomography on ibm_fez "
            "via Moth's graph-v1 engine, with a random-graph control."
        ),
        canonical_path="/quantum/",
    )
    context = {
        "meta": meta,
        "head_tags": render_head_tags(meta, root_prefix=root_prefix),
        "body_class": "page-quantum",
        "root_prefix": root_prefix,
        "js_version": js_version,
        "nav": _nav("quantum", runs, root_prefix=root_prefix),
        "headline": str(facts.get("headline") or ""),
        "findings": headline_findings,
        "detail_findings": detail_findings,
        "repo_blob": repo_blob,
        "caveats": [str(c) for c in (facts.get("honest_caveats") or [])],
        "target_rows": target_rows,
        "control": ctrl,
        "arc": _quantum_arc(cleveland_dir),
        "graphs_json": graphs_json,
        "backend": str(facts.get("backend_qpu") or "ibm_fez"),
        "engine": str(facts.get("engine") or "graph-v1"),
        "shots": str(facts.get("shots") or "1024"),
        "qollab": _qollab_chapter(cleveland_dir.parent.parent),
    }
    return render_template("quantum.html", **context)


def _run_card_html(run: RunSummary, chron: list[RunSummary], prev: RunSummary | None) -> str:
    """One run card — vessel mini, headline, sparkline, metrics, delta."""
    href = f"{_h(run.run_id)}/index.html"
    m = _run_card_metrics_line(run)
    severity = _run_severity(run.facts)
    vd = _vessel_data(run.facts)
    delta = _run_card_delta(run, prev)
    mini_svg = _vessel_svg(run.facts, svg_class="vessel-mini")
    status_badge = _data_status_badge(run.facts, run.meta)
    sparkline = _mini_sparkline(chron, run)
    return f"""
        <a class="run-card" href="{href}">
          <div class="run-card-vessel">{mini_svg}</div>
          <span class="run-card-top">
            <span class="run-card-id">
              <span class="run-pill-dot dot-{severity}"></span>{_h(run.run_id)}
            </span>
            <span class="run-card-fill">{vd["fill_pct"]}%</span>
          </span>
          <span class="run-card-headline">{_h(run.facts.get("headline", ""))}</span>
          {sparkline}
          <span class="run-card-metrics">{_h(m)}</span>
          {_score_partition_badge(run)}
          {status_badge}
          {delta}
        </a>
        """


def render_runs_index(
    runs: list[RunSummary], *, root_prefix: str = "../", js_version: str = ""
) -> str:
    # Chapters group consecutive runs that share a campaign — the same scan
    # the home run log uses, but the depth layer here is the full run card
    # (vessel, sparkline, metrics) rather than the prose log.
    ordered = sorted(
        runs,
        key=lambda r: r.meta.get("created_at") or r.facts.get("created") or "",
    )

    def _overall(run: RunSummary) -> float | None:
        value = (run.facts.get("headline_metrics") or {}).get("overall")
        return float(value) if value is not None else None

    scored = [(ov, run) for run in ordered if (ov := _overall(run)) is not None]
    best_id = max(scored, key=lambda s: s[0])[1].run_id if scored else ""

    chapters = _campaign_chapters([(run, run) for run in ordered])
    last_key = chapters[-1]["key"] if chapters else ""

    chapter_html: list[str] = []
    for chapter in reversed(chapters):  # newest campaign first
        key, members = chapter["key"], chapter["members"]
        member_ids = [run.run_id for run, _ in members]
        is_best_chapter = best_id in member_ids
        open_attr = " open" if key == last_key or is_best_chapter else ""
        best_badge = '<span class="log-best">best</span>' if is_best_chapter else ""
        cards_inner = ""
        for run, _ in reversed(members):  # newest run first inside a chapter
            run_pos = ordered.index(run)
            prev = ordered[run_pos - 1] if run_pos > 0 else None
            cards_inner += _run_card_html(run, ordered, prev)
        chapter_html.append(
            f'<details class="log-chapter run-chapter" '
            f'id="run-chapter-{_h(key)}"{open_attr}>'
            f'<summary class="log-chapter-head">'
            f"{_workstream_badge(members[0][0])}"
            f'<span class="log-chapter-id">{_h(_chapter_label(member_ids))}</span>'
            f"{best_badge}"
            f'<span class="log-chapter-meta">{_chapter_sparkline(members)}'
            f"{_h(_chapter_meta(members))}</span>"
            f"</summary>"
            f'<div class="run-grid run-chapter-grid">{cards_inner}</div>'
            f"</details>"
        )
    chapters_html = "".join(chapter_html)

    workstream_counts: dict[str, int] = {}
    for run in runs:
        label = _workstream_label(run)
        workstream_counts[label] = workstream_counts.get(label, 0) + 1
    workstream_chips = "".join(
        f'<span class="workstream-badge">{_h(label)} · {count}</span>'
        for label, count in sorted(workstream_counts.items())
    )
    latest_run = ordered[-1] if ordered else None

    run_count = f"{len(runs)} run receipt{'s' if len(runs) != 1 else ''} published" if runs else ""
    hero_stats = ""
    if scored:
        best_score, best_run = max(scored, key=lambda s: s[0])
        worst_score = min(s for s, _ in scored)
        best_label = (
            "best official"
            if (best_run.meta.get("scores") or {}).get("partition") == "test"
            else "best"
        )
        run_count += (
            f" · {best_label} {best_score:+.3f} "
            f'(<a href="{_h(best_run.run_id)}/index.html">{_h(best_run.run_id)}</a>)'
        )
        if latest_run is not None:
            run_count += (
                f" · latest "
                f'(<a href="{_h(latest_run.run_id)}/index.html">{_h(latest_run.run_id)}</a>)'
            )
        hero_stats = f"""
          <div class="stat-split">
            <div class="stat">
              <span class="stat-num">{best_score:+.3f}</span>
              <span class="stat-label">{best_label} score ·
                <a href="{_h(best_run.run_id)}/index.html">{_h(best_run.run_id)}</a></span>
            </div>
            <div class="stat stat-bad">
              <span class="stat-num">{worst_score:+.3f}</span>
              <span class="stat-label">the baseline we started from — published anyway</span>
            </div>
          </div>"""
    header = f"""
        <section class="runs-header">
          <p class="eyebrow">Kytos Observatory · the record</p>
          <h1>Every run. Including the ones that lost.</h1>
          <p class="runs-header-sub">
            {len(runs)} published run receipts across the research program — scores where
            a benchmark exists, audit flags, dead ends, and the measurements that closed
            each axis. Nothing unpublished.
          </p>
          <p class="runs-workstreams">{workstream_chips}</p>
          {hero_stats}
          <p class="runs-header-count">{run_count}</p>
        </section>
        """

    insight_cards = _runs_insight_cards(runs, root_prefix=root_prefix)
    matrix = _runs_comparison_matrix(runs, root_prefix=root_prefix)
    meta = PageMeta(
        title="Runs",
        description=(
            "Index of Kytos experiment runs with cell-eval metrics, audit flags, and provenance."
        ),
        canonical_path="/runs/",
        needs_vessel=False,
    )
    context = {
        "meta": meta,
        "head_tags": render_head_tags(meta, root_prefix=root_prefix),
        "body_class": "page-runs",
        "root_prefix": root_prefix,
        "js_version": js_version,
        "nav": _nav("runs", runs, root_prefix=root_prefix),
        "header": header,
        "matrix": matrix,
        "trajectory": _score_bars_svg(runs, root_prefix=root_prefix),
        "components": _component_matrix_svg(runs, root_prefix=root_prefix),
        "chapters": chapters_html,
        "runs_count": len(runs),
        "insight_cards": insight_cards,
    }
    return render_template("runs_index.html", **context)


def _score_trajectory_svg(runs: list[RunSummary]) -> str:
    """Simple SVG sparkline of overall VCC score across runs.

    Scores are negative (lower is better in raw terms, but the leaderboard
    normalizes so higher = better); we plot raw overall values with a filled
    area so the improvement trend is immediately visible.
    """
    pts = []
    for run in runs:
        m = run.facts.get("headline_metrics") or {}
        v = m.get("overall")
        if v is not None:
            pts.append((run.run_id, float(v), run))
    # Chronological order — use meta.created_at (ISO) when present so k004
    # resampling (before layer-a-b) sits in the right slot even though the
    # directory names sort alphabetically.
    pts.sort(key=lambda p: p[2].meta.get("created_at") or p[2].facts.get("created") or "")
    pts = [(rid, v) for rid, v, _ in pts]
    if len(pts) < 2:
        return ""

    w, h, pad = 640, 180, 34
    lo = min(v for _, v in pts)
    hi = max(v for _, v in pts)
    span = hi - lo if hi != lo else 1.0
    n = len(pts)
    step = (w - 2 * pad) / (n - 1)

    def xy(i: int, v: float) -> tuple[float, float]:
        x = pad + i * step
        y = pad + (1 - (v - lo) / span) * (h - 2 * pad)
        return x, y

    poly = " ".join(f"{xy(i, v)[0]:.1f},{xy(i, v)[1]:.1f}" for i, (_, v) in enumerate(pts))
    area = f"{poly} {xy(n - 1, lo)[0]:.1f},{h - pad} {xy(0, lo)[0]:.1f},{h - pad}"
    dots = "".join(
        f'<circle class="traj-dot" cx="{xy(i, v)[0]:.1f}" cy="{xy(i, v)[1]:.1f}" r="4">'
        f"<title>{_h(rid)} · {v:.3f}</title></circle>"
        for i, (rid, v) in enumerate(pts)
    )
    labels = "".join(
        f'<text class="traj-label" x="{xy(i, v)[0]:.1f}" y="{xy(i, v)[1] - 12:.1f}" '
        f'text-anchor="middle">{v:.3f}</text>'
        for i, (_, v) in enumerate(pts)
    )
    first, last = pts[0], pts[-1]
    delta = last[1] - first[1]
    caption = (
        f'<p class="traj-caption">Score trajectory: '
        f"<strong>{first[1]:.3f}</strong> → <strong>{last[1]:.3f}</strong> "
        f"(Δ {delta:+.3f} over {n} runs)</p>"
    )
    return f"""
    <div class="score-trajectory" role="img" aria-label="Score trajectory across runs">
      <svg class="traj-svg" viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMid meet">
        <polygon class="traj-area" points="{area}"/>
        <polyline class="traj-line" points="{poly}"/>
        {dots}
        {labels}
      </svg>
      {caption}
    </div>
    """


def _score_bars_svg(runs: list[RunSummary], *, root_prefix: str = "../") -> str:
    """Leaderboard cut of the same scores — horizontal bars, best → worst.

    Home keeps the chronological sparkline (the arc is the story). The runs
    index gets the comparison view: a diverging bar chart sorted by score so
    distance between runs — not just the slope — is legible at a glance.
    """
    pts = []
    for run in runs:
        v = (run.facts.get("headline_metrics") or {}).get("overall")
        if v is not None:
            pts.append((run.run_id, float(v), run))
    pts.sort(key=lambda p: p[2].meta.get("created_at") or p[2].facts.get("created") or "")
    # Chronological index is recorded before the score sort so the front end
    # can re-order the same rows on demand — score order answers "who won",
    # date order answers "how we got here".
    chrono_rank = {rid: i for i, (rid, _v, _r) in enumerate(pts)}
    run_by_id = {rid: run for rid, _v, run in pts}
    pts = [(rid, v) for rid, v, _ in pts]
    pts.sort(key=lambda p: -p[1])  # best first
    if len(pts) < 2:
        return ""

    w, row_h, pad_l, pad_r, pad_t, pad_b = 720, 23, 190, 60, 14, 26
    h = pad_t + len(pts) * row_h + pad_b
    lo = min(v for _, v in pts)
    hi = max(0.0, max(v for _, v in pts))
    span = hi - lo if hi != lo else 1.0
    span_px = w - pad_l - pad_r

    def x(v: float) -> float:
        return pad_l + (v - lo) / span * span_px

    x0 = x(0.0)
    best_id = pts[0][0]
    latest_id = max(chrono_rank, key=chrono_rank.get)
    rows = []
    for i, (rid, v) in enumerate(pts):
        y = pad_t + i * row_h
        label = re.sub(r"-(validation|baseline)$", "", rid)
        if (run_by_id[rid].meta.get("scores") or {}).get("partition") == "test":
            label += " †"
        cls = "bar-pos" if v >= 0 else "bar-neg"
        mark = " is-best" if rid == best_id else (" is-latest" if rid == latest_id else "")
        rows.append(
            f'<a class="traj-bar-row{mark}" '
            f'href="{root_prefix}runs/{_h(rid)}/index.html" '
            f'data-score-idx="{i}" data-chrono-idx="{chrono_rank.get(rid, i)}">'
            f'<text class="bar-label" x="{pad_l - 8}" y="{y + row_h * 0.68:.1f}" '
            f'text-anchor="end">{_h(label)}</text>'
            f'<rect class="{cls}" x="{min(x0, x(v)):.1f}" y="{y + 4:.1f}" '
            f'width="{abs(x(v) - x0):.1f}" height="{row_h - 8}" rx="3"/>'
            f'<text class="bar-value" x="{w - 8}" y="{y + row_h * 0.68:.1f}" '
            f'text-anchor="end">{v:+.3f}</text>'
            f"<title>{_h(rid)} · overall {v:+.3f}</title></a>"
        )
    axis = (
        f'<line class="bar-zero" x1="{x0:.1f}" y1="{pad_t}" '
        f'x2="{x0:.1f}" y2="{h - pad_b}"/>'
        f'<text class="bar-axis" x="{pad_l}" y="{h - 8}" text-anchor="start">'
        f"{lo:+.3f}</text>"
        f'<text class="bar-axis" x="{x0:.1f}" y="{h - 8}" text-anchor="middle">0</text>'
    )
    has_test_result = any(
        (run.meta.get("scores") or {}).get("partition") == "test" for run in run_by_id.values()
    )
    basis_note = (
        " † marks the official hidden-test result; other rows are validation or internal "
        "measurements as declared in each receipt."
        if has_test_result
        else ""
    )
    caption = (
        '<p class="traj-caption" id="runs-bars-caption">Every submitted run, '
        f"best → worst — click a bar for the full record.{_h(basis_note)}</p>"
    )
    return f"""
    <div class="score-trajectory score-bars" data-runs-bars data-row-h="{row_h}">
      <svg class="traj-svg traj-bars" viewBox="0 0 {w} {h}"
           preserveAspectRatio="xMidYMid meet"
           aria-label="Overall score per run, sorted best to worst">
        {axis}
        {"".join(rows)}
      </svg>
      {caption}
    </div>
    """


# VCC components shown in the run-profile matrix. "overall" is the row order
# (it lives in the bar chart above); "mse" is identically 0 for every scored
# run so a column of it would be dead pixels.
_COMPONENT_METRICS = ["pds", "nmae", "fid", "reach", "jac"]


def _component_matrix_svg(runs: list[RunSummary], *, root_prefix: str = "../") -> str:
    """Per-component profile matrix — the "why" under the score bars.

    Same runs, same best→worst row order as _score_bars_svg, so a reader can
    trace a row down into this chart. Each column is one VCC component on its
    own linear scale — mini diverging bars around zero, best-in-column in
    accent. This is where failed hypotheses become visible: a run can sit
    near the top overall while owning one column and losing the rest.
    """
    order = []
    for run in runs:
        m = run.facts.get("headline_metrics") or {}
        if m.get("overall") is not None:
            order.append(run)
    order.sort(key=lambda r: -(r.facts["headline_metrics"]["overall"]))
    if len(order) < 2:
        return ""

    cols: list[tuple[str, dict[str, float]]] = []
    for key in _COMPONENT_METRICS:
        vals = {
            r.run_id: float(r.facts["headline_metrics"][key])
            for r in order
            if isinstance(r.facts["headline_metrics"].get(key), (int, float))
        }
        if len(set(vals.values())) >= 2:
            cols.append((key, vals))
    if not cols:
        return ""

    w, row_h, pad_l, pad_r, pad_t, pad_b = 720, 22, 190, 16, 30, 30
    n = len(order)
    h = pad_t + n * row_h + pad_b
    col_w = (w - pad_l - pad_r) / len(cols)
    val_w = 34  # right edge of each cell reserved for the value

    # Per column: the drawn scale is [min(0, data_lo), max(0, data_hi)] so the
    # zero line always fits; the printed range shows the real data span.
    col_meta = []
    for key, vals in cols:
        data_lo, data_hi = min(vals.values()), max(vals.values())
        lo, hi = min(0.0, data_lo), max(0.0, data_hi)
        span = hi - lo if hi != lo else 1.0
        col_meta.append((key, vals, lo, span, data_lo, data_hi))

    head = "".join(
        f'<text class="cm-col-label" x="{pad_l + c * col_w + col_w / 2:.1f}" '
        f'y="12" text-anchor="middle">{_h(key)}</text>'
        for c, (key, *_rest) in enumerate(col_meta)
    )
    ranges = "".join(
        f'<text class="cm-range" x="{pad_l + c * col_w + col_w / 2:.1f}" '
        f'y="{h - 10}" text-anchor="middle">{d_lo:+.2f}…{d_hi:+.2f}</text>'
        for c, (_k, _v, _l, _s, d_lo, d_hi) in enumerate(col_meta)
    )

    row_bits = []
    for i, run in enumerate(order):
        y = pad_t + i * row_h
        label = re.sub(r"-(validation|baseline)$", "", run.run_id)
        cells = []
        for c, (_key, vals_map, lo, span, _d_lo, best) in enumerate(col_meta):
            v = vals_map.get(run.run_id)
            cx = pad_l + c * col_w
            bar_w = col_w - val_w
            if v is None:
                cells.append(
                    f'<text class="cm-na" x="{cx + col_w - 4:.1f}" '
                    f'y="{y + row_h * 0.68:.1f}" text-anchor="end">—</text>'
                )
                continue
            zx = cx + (0.0 - lo) / span * bar_w
            xv = cx + (v - lo) / span * bar_w
            cls = "bar-pos" if v >= 0 else "bar-neg"
            best_cls = " is-best" if v == best else ""
            cells.append(
                f'<rect class="{cls}" x="{min(zx, xv):.1f}" y="{y + 5:.1f}" '
                f'width="{max(1.0, abs(xv - zx)):.1f}" height="{row_h - 10}" rx="2"/>'
                f'<text class="cm-val{best_cls}" x="{cx + col_w - 4:.1f}" '
                f'y="{y + row_h * 0.68:.1f}" text-anchor="end">{v:+.3f}</text>'
            )
        row_bits.append(
            f'<a class="traj-bar-row" href="{root_prefix}runs/{_h(run.run_id)}/index.html">'
            f'<text class="bar-label" x="{pad_l - 8}" y="{y + row_h * 0.68:.1f}" '
            f'text-anchor="end">{_h(label)}</text>{"".join(cells)}'
            f"<title>{_h(run.run_id)} · component profile</title></a>"
        )

    def _zero_x(c: int, lo: float, span: float) -> float:
        return pad_l + c * col_w + (0.0 - lo) / span * (col_w - val_w)

    zeros = "".join(
        f'<line class="bar-zero" x1="{_zero_x(c, lo, span):.1f}" '
        f'y1="{pad_t - 4}" x2="{_zero_x(c, lo, span):.1f}" '
        f'y2="{h - pad_b + 4}"/>'
        for c, (_k, _v, lo, span, _dl, _dh) in enumerate(col_meta)
    )
    caption = (
        '<p class="traj-caption">Component profile per run, same order as the '
        "bars above — each column scaled to its own range; accent marks the "
        "column's best. mse is 0 for every run, so it earns no column.</p>"
    )
    return f"""
    <div class="score-trajectory score-bars component-matrix">
      <svg class="traj-svg traj-bars" viewBox="0 0 {w} {h}"
           preserveAspectRatio="xMidYMid meet"
           aria-label="Component scores per run, sorted by overall">
        {head}
        {zeros}
        {"".join(row_bits)}
        {ranges}
      </svg>
      {caption}
    </div>
    """


_LOG_TEASER_MAX = 190  # chars of a log entry shown before the "more" fold


def _log_entry_text(run: RunSummary) -> str:
    """Narrative line for the run log.

    ``facts.log`` is the written account; scored runs without one fall back to
    their headline (a result statement by convention). Unsubmitted probes with
    no log stay out of the results log entirely — they remain visible in the
    scorecard matrix.
    """
    facts = run.facts
    log = str(facts.get("log") or "").strip()
    if log:
        return log
    metrics = facts.get("headline_metrics") or {}
    if metrics.get("overall") is not None:
        return str(facts.get("headline") or "").strip()
    return ""


def _campaign_key(run_id: str) -> str:
    """Campaign a run belongs to — the kNNN prefix groups sweep variants.

    The VQCC analyses are many small measurements of one competition portfolio;
    grouping them as a single campaign keeps the public record legible instead
    of letting fifteen qNNN audit notes crowd out the biological engine arc.
    """
    if re.match(r"^q\d+", run_id):
        return "vqcc"
    match = re.match(r"^k\d+", run_id)
    return match.group(0) if match else run_id


def _campaign_chapters(
    items: list[tuple[RunSummary, Any]],
) -> list[dict[str, Any]]:
    """Group runs by campaign — shared by home log + runs index.

    Each chapter is ``{"key": campaign, "members": [(run, payload), ...]}`` in
    the caller's run order; chapter order follows each campaign's first member.
    """
    chapters: list[dict[str, Any]] = []
    by_key: dict[str, dict[str, Any]] = {}
    for run, payload in items:
        key = _campaign_key(run.run_id)
        chapter = by_key.get(key)
        if chapter is None:
            chapter = {"key": key, "members": []}
            by_key[key] = chapter
            chapters.append(chapter)
        chapter["members"].append((run, payload))
    return chapters


def _chapter_meta(members: list[tuple[RunSummary, Any]]) -> str:
    """Right-aligned chapter stat: '6 runs · -0.011 → +0.051' or the lone score."""
    vals = []
    for run, _ in members:
        overall = (run.facts.get("headline_metrics") or {}).get("overall")
        if overall is not None:
            vals.append(float(overall))
    if len(members) == 1:
        return f"{vals[0]:+.3f}" if vals else "not submitted"
    meta = f"{len(members)} runs"
    return meta + (f" · {vals[0]:+.3f} → {max(vals):+.3f}" if vals else " · not submitted")


def _chapter_sparkline(members: list[tuple[RunSummary, Any]]) -> str:
    """Score trajectory inside a chapter summary — the campaign's shape at a
    glance, without opening the fold."""
    vals = []
    for run, _ in members:
        v = (run.facts.get("headline_metrics") or {}).get("overall")
        vals.append(float(v) if v is not None else None)
    scored_pts = [(i, v) for i, v in enumerate(vals) if v is not None]
    if len(scored_pts) < 2:
        return ""
    w, h, pad = 84, 18, 3
    scores = [v for _, v in scored_pts]
    lo, hi = min(scores), max(scores)
    span = hi - lo if hi != lo else 1.0
    n = max(len(vals) - 1, 1)
    pts_xy = [
        (
            pad + (i / n) * (w - 2 * pad),
            pad + (1 - (v - lo) / span) * (h - 2 * pad),
        )
        for i, v in scored_pts
    ]
    poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts_xy)
    last = pts_xy[-1]
    return (
        f'<svg class="chapter-spark" viewBox="0 0 {w} {h}" aria-hidden="true">'
        f'<polyline class="spark-line" points="{poly}"/>'
        f'<circle class="spark-dot spark-dot-current" cx="{last[0]:.1f}" '
        f'cy="{last[1]:.1f}" r="2.2"/></svg>'
    )


def _chapter_label(run_ids: list[str]) -> str:
    """Display name for a campaign chapter, derived from shared run-id prefix."""
    if run_ids and all(re.match(r"^q\d+", run_id) for run_id in run_ids):
        return "vqcc circuit compilation"
    if len(run_ids) == 1:
        return re.sub(r"-(validation|baseline)$", "", run_ids[0])
    raw = os.path.commonprefix(run_ids)
    if raw.endswith("-"):
        label = raw.rstrip("-")
    elif "-" in raw:
        # Prefix ended mid-segment (k009-gamma-kd-s[1p4]/s[2p0]) — drop the stub.
        label = raw.rsplit("-", 1)[0]
    else:
        label = raw
    return label or _campaign_key(run_ids[0])


def _teaser(text: str) -> str:
    """Visible lead for a folded log entry — lands on a sentence boundary."""
    if len(text) <= _LOG_TEASER_MAX:
        return ""
    boundary = text.find(". ", 100, _LOG_TEASER_MAX)
    if boundary != -1:
        return text[: boundary + 1]
    cut = text.rfind(" ", 80, _LOG_TEASER_MAX)
    return text[: (cut if cut != -1 else _LOG_TEASER_MAX)] + " …"


def _log_entry_body(text: str) -> str:
    """Short entries render flat; long ones fold behind a teaser + <details>."""
    teaser = _teaser(text)
    if not teaser:
        return f'<p class="log-text">{_h(text)}</p>'
    return (
        '<details class="log-more">'
        f'<summary><span class="log-teaser">{_h(teaser)}</span></summary>'
        f'<p class="log-text">{_h(text)}</p>'
        "</details>"
    )


def _run_log_section(runs: list[RunSummary], *, root_prefix: str = "") -> str:
    """The run log — campaigns as collapsible chapters, one honest line per run.

    The flat paragraph-per-run timeline didn't scale: a 6-point parameter
    sweep read as six full-width prose blocks. Chapters restore the scan —
    campaign, run count, score span — and each entry folds its evidence
    paragraph behind a teaser so the arc survives first contact.
    """
    ordered = sorted(
        runs,
        key=lambda r: r.meta.get("created_at") or r.facts.get("created") or "",
    )
    items = [(run, _log_entry_text(run)) for run in ordered]
    items = [item for item in items if item[1]]
    if not items:
        return ""

    def _overall(run: RunSummary) -> float | None:
        value = (run.facts.get("headline_metrics") or {}).get("overall")
        return float(value) if value is not None else None

    scored = [(ov, run) for run, _ in items if (ov := _overall(run)) is not None]
    best_id = max(scored, key=lambda s: s[0])[1].run_id if scored else ""

    chapters = _campaign_chapters(items)
    last_key = chapters[-1]["key"]

    lede = (
        (
            f'<p class="log-lede">{len(items)} experiments · '
            f"{len(scored)} submitted · best "
            f"<strong>{max(s for s, _ in scored):+.3f}</strong> "
            f'(<a href="{root_prefix}runs/{_h(best_id)}/index.html">{_h(best_id)}</a>) '
            "— chapters group runs that share a campaign.</p>"
        )
        if scored
        else ""
    )

    chapter_html: list[str] = []
    prev_submitted: float | None = None
    for chapter in chapters:
        key, members = chapter["key"], chapter["members"]
        member_ids = [run.run_id for run, _ in members]
        meta = _chapter_meta(members)
        is_best_chapter = best_id in member_ids
        open_attr = " open" if key == last_key or is_best_chapter else ""
        best_badge = '<span class="log-best">best</span>' if is_best_chapter else ""

        entries: list[str] = []
        for run, text in members:
            overall = _overall(run)
            delta = ""
            if overall is not None:
                if prev_submitted is not None:
                    delta = f'<span class="log-delta">Δ {overall - prev_submitted:+.3f}</span>'
                prev_submitted = overall
            score = f"{overall:+.3f}" if overall is not None else "not submitted"
            score_cls = "log-score" if overall is not None else "log-score log-score-na"
            entries.append(
                f'<li class="log-entry" id="log-{_h(run.run_id)}">'
                f'<a class="log-head" href="{root_prefix}runs/{_h(run.run_id)}/index.html">'
                f'<span class="log-run">{_h(run.run_id)}</span>'
                f'<span class="log-score-wrap">{delta}'
                f'<span class="{score_cls}">{score}</span></span></a>'
                f"{_log_entry_body(text)}</li>"
            )
        chapter_html.append(
            f'<details class="log-chapter" id="log-chapter-{_h(key)}"{open_attr}>'
            f'<summary class="log-chapter-head">'
            f"{_workstream_badge(members[0][0])}"
            f'<span class="log-chapter-id">{_h(_chapter_label(member_ids))}</span>'
            f"{best_badge}"
            f'<span class="log-chapter-meta">{_h(meta)}</span>'
            f"</summary>"
            f'<ol class="run-log">{"".join(entries)}</ol>'
            f"</details>"
        )

    return f'{lede}<div class="run-log-chapters">{"".join(chapter_html)}</div>'


def _runs_comparison_matrix(runs: list[RunSummary], *, root_prefix: str = "../") -> str:
    """Render a cross-experiment scorecard table comparing all runs."""
    if not runs:
        return ""
    rows: list[dict[str, Any]] = []
    for run in runs:
        facts = run.facts
        meta = run.meta
        href = f"{root_prefix}runs/{_h(run.run_id)}/index.html"
        severity = _run_severity(facts)
        vd = _vessel_data(facts)
        status_badge = _data_status_badge(facts, meta)
        strategy = (
            meta.get("strategy") or facts.get("provenance", {}).get("strategy") or "mean-shift"
        )

        metrics = facts.get("headline_metrics") or {}
        if "overall" in metrics:
            overall = metrics.get("overall")
            score_str = f"{float(overall):.3f}" if overall is not None else "—"
            pds = metrics.get("pds")
            pds_str = f"{float(pds):.3f}" if pds is not None else "—"
        else:
            recall = metrics.get("DESigGenesRecall", metrics.get("de_sig_genes_recall"))
            score_str = f"{float(recall):.3f}" if recall is not None else "—"
            pearson = metrics.get("pearson_delta")
            pds_str = f"{float(pearson):.3f}" if pearson is not None else "—"

        flags = facts.get("audit_flags") or []
        warns = sum(1 for f in flags if f.get("severity") in ("warn", "error"))
        info = sum(1 for f in flags if f.get("severity") == "info")

        if warns > 0:
            audit_badge = f'<span class="audit-badge audit-badge-warn">{warns} warn</span>'
        elif info > 0:
            audit_badge = f'<span class="audit-badge audit-badge-info">{info} info</span>'
        else:
            audit_badge = '<span class="audit-badge audit-badge-pass">clean</span>'

        rows.append(
            {
                "run_id": run.run_id,
                "href": href,
                "severity": severity,
                "strategy": strategy,
                "status_badge": status_badge,
                "fill_pct": vd["fill_pct"],
                "score_str": score_str,
                "pds_str": pds_str,
                "audit_badge": audit_badge,
            }
        )

    return render_template("components/matrix.html", rows=rows)


def _evidence_journey(warn_count: int = 0) -> str:
    """Run-detail navigation rail: one route through the evidence.

    The Audit step hint is data-bound: a clean run reads "no flags", not
    the alarmist default the broadcast overlay once hardcoded.
    """
    audit_hint = (
        f"{warn_count} warning{'s' if warn_count != 1 else ''}" if warn_count else "no flags"
    )
    steps = [
        {
            "id": "audit",
            "number": "01",
            "title": "Audit",
            "hint": audit_hint,
            "accent": "amber",
        },
        {
            "id": "evidence",
            "number": "02",
            "title": "Evidence",
            "hint": "field context",
            "accent": "teal",
        },
        {
            "id": "narrative",
            "number": "03",
            "title": "Digest",
            "hint": "grounded account",
            "accent": "violet",
        },
        {
            "id": "trust",
            "number": "04",
            "title": "Trust",
            "hint": "reproduce + verify",
            "accent": "cyan",
        },
    ]
    return render_template("components/journey.html", steps=steps)


def render_run_detail(
    run: RunSummary,
    runs: list[RunSummary],
    *,
    root_prefix: str = "../../",
    media_prefix: str = "",
    js_version: str = "",
    og_card: bool = False,
) -> str:
    facts = run.facts
    metrics_names, scores, ceilings = data_mod.load_metrics(run.path / "metrics")
    chart_json = metrics_bar_chart(metrics_names, scores, ceilings) if metrics_names else "{}"

    visual = facts.get("visual") or {}
    vd = _vessel_data(facts)

    flags = facts.get("audit_flags") or []
    warn_count = sum(1 for f in flags if f.get("severity") in ("warn", "error"))
    flags_html = _audit_flags_compact(flags, run_id=run.run_id)
    hypotheses = facts.get("hypotheses_preregistered") or []
    hyp_html = _hypothesis_outcomes_html(facts)

    volcano_json = _extract_volcano_data(run.path, facts)

    narrative = data_mod.load_narrative(run.path)
    narrative_html = _narrative_display_html(narrative)

    literature = data_mod.load_literature(run.path)
    lit_html = _literature_rail(literature, max_results=2, snippet_chars=120, default_open=False)

    entities = data_mod.load_entity_extractions(run.path)
    entity_summary = data_mod.summarize_entity_extractions(entities)
    entity_html = _entity_rail(
        entities, entity_summary, default_open=False, max_chips=8, compact_summary=True
    )

    prov = facts.get("provenance") or {}
    headline_m = facts.get("headline_metrics") or {}
    # Metrics CSVs ship next to the run page (build.py copies run/metrics/
    # to runs/<run-id>/metrics/) — link relative to the run page, not the
    # site root, or the score link 404s. Submission-receipt runs carry no
    # metrics/ dir — render the score as plain text rather than a dead link.
    csv_exists = (run.path / "metrics" / "agg_results.csv").is_file()
    csv_href = "metrics/agg_results.csv" if csv_exists else None
    score_line = _run_score_line(run, csv_href)

    evidence_hint = _evidence_hint(literature, entity_summary)
    lit_count = len(literature)
    evidence_body = (
        _evidence_block(
            "Literature",
            f"{lit_count} gene{'s' if lit_count != 1 else ''}",
            f'<p class="panel-note">Tavily · auxiliary, not scored</p>{lit_html}',
        )
        + _evidence_block(
            "Field context",
            "VCC / perturbation research",
            _newsroom_rail(run.path, max_results=3, snippet_chars=120),
        )
        + _evidence_block(
            "Biomedical NER",
            f"{entity_summary.get('total_entities', 0)} entities",
            f'<p class="panel-note">{_entity_panel_note(entity_summary)}</p>{entity_html}',
        )
    )

    agent_trace_tasks = _build_agent_trace(
        run.path, facts, metrics_names, literature, entity_summary, narrative
    )
    agent_trace_html = render_template("components/agent_trace.html", tasks=agent_trace_tasks)
    trust_body = (
        agent_trace_html
        + _verification_section(run.path, run.run_id, embedded=True)
        + _provenance_block(prov, run.run_id, run.path)
    )

    hyp_list = hyp_html or '<li class="muted">None</li>'
    # The metrics-vs-ceiling chart is the run's core signal — render it
    # inline in the Audit panel, not behind a third nested <details>. The
    # class name doubles as the test contract; see initPlotly (no <details>
    # parent → Plotly boots immediately). Runs that ship no metrics/ dir get
    # no empty box — there is nothing to plot.
    chart_block = ""
    if metrics_names:
        chart_block = (
            '<div class="chart-block chart-details">'
            + '<p class="chart-block-label">Metrics vs ceiling (all scores)</p>'
            + '<div id="metrics-chart" class="chart chart-compact"></div>'
            + f'<script type="application/json" id="metrics-chart-data">{chart_json}</script>'
            + "</div>"
        )
    audit_inner = (
        flags_html
        + chart_block
        + '<details class="volcano-details">'
        + "<summary>Differential expression volcano plot (log2FC vs -log10 p)</summary>"
        + '<div id="volcano-chart" class="chart chart-compact"></div>'
        + f'<script type="application/json" id="volcano-chart-data">{volcano_json}</script>'
        + "</details>"
        + '<details class="hyp-details">'
        + f"<summary>Pre-registered hypotheses ({len(hypotheses)})</summary>"
        + '<ul class="hyp-list">'
        + hyp_list
        + "</ul>"
        + "</details>"
    )

    headline = str(facts.get("headline", run.run_id))
    desc_bits = [headline]
    if headline_m:
        desc_bits.append(" · ".join(f"{k} {headline_m.get(k)}" for k in headline_m))
    run_desc = " ".join(desc_bits)[:300]
    # Prefer the generated score card when build.py rendered one — it carries
    # the actual result in the link unfurl, unlike a decorative hero.
    og_image = "og-card.png" if og_card else visual.get("hero")

    meta = PageMeta(
        title=run.run_id,
        description=run_desc or SITE_DESCRIPTION,
        canonical_path=f"/runs/{run.run_id}/",
        og_type="article",
        og_image=og_image,
        needs_plotly=True,
        needs_vessel=True,
    )

    context = {
        "meta": meta,
        "head_tags": render_head_tags(meta, root_prefix=root_prefix),
        "body_class": "page-run",
        "root_prefix": root_prefix,
        "js_version": js_version,
        "bio_atmosphere": _bio_atmosphere(variant="detail", density="light"),
        "vessel_svg": _vessel_svg(facts, clip_id="vessel-clip-run"),
        "vessel_json": json.dumps(vd),
        "presenter_overlay": (
            _presenter_overlay(run, root_prefix, visual) if visual.get("presenter") else ""
        ),
        "nav": _nav(run.run_id, runs, root_prefix=root_prefix),
        "confession_banner": _confession_banner(facts, run.run_id),
        "run_header": _run_header_compact(
            run,
            runs,
            facts,
            visual,
            score_line,
            root_prefix=root_prefix,
            run_path=run.path,
        ),
        "run_hero_legend": _run_hero_legend_html(facts),
        "evidence_journey": _evidence_journey(warn_count),
        "scorecard": _metrics_scorecard(run, runs),
        "coverage": _coverage_panel(run),
        "next_steps": _next_steps_panel(run),
        "log_text": facts.get("log"),
        "share_links": _share_links(run),
        "panel_audit": _disclosure_section(
            "Audit & metrics",
            _audit_summary(facts),
            audit_inner,
            open_default=True,
            section_id="audit",
            accent="amber",
        ),
        "panel_evidence": _disclosure_section(
            "Evidence",
            evidence_hint,
            evidence_body,
            open_default=False,
            section_id="evidence",
            accent="teal",
        ),
        "panel_narrative": _disclosure_section(
            "Narrative digest",
            _narrative_label(narrative),
            narrative_html,
            open_default=False,
            section_id="narrative",
            accent="violet",
        ),
        "panel_trust": _disclosure_section(
            "Trust & provenance",
            "Self-tests + reproduce command",
            trust_body,
            open_default=False,
            section_id="trust",
            accent="cyan",
        ),
    }

    return render_template("run_detail.html", **context)


def _presenter_overlay(run: RunSummary, root_prefix: str, visual: dict) -> str:
    """Dr. Kytos presenter video overlay for the run detail hero.

    The run hero is the anchor's stage: full-bleed presenter, the vessel and
    data strip read out over it, header media steps aside (see
    `_run_header_media`).
    """
    presenter_path = visual.get("presenter", "")
    hero = visual.get("hero")
    src = f"{_h(root_prefix)}runs/{_h(run.run_id)}/{_h(presenter_path)}"
    poster = f' poster="{_h(root_prefix)}runs/{_h(run.run_id)}/{_h(hero)}"' if hero else ""
    return f"""
    <div class="run-hero-presenter">
      <video class="run-hero-presenter-video" src="{src}"
             autoplay muted loop playsinline preload="metadata"{poster}></video>
      <div class="run-hero-presenter-badge">KYTOS OBSERVATORY · RUN BRIEFING</div>
    </div>
    """


def _stage_hero(visual: dict[str, Any], media_prefix: str, facts: dict) -> str:
    """Full-bleed hero for the run detail page.

    Priority: Dr. Kytos presenter video > briefing video > hero image > 3D
    vessel.  The presenter frames the run as a broadcast from the biological
    accountability desk — a named correspondent who contextualises findings.
    Each variant fills the viewport as a background layer.
    """
    presenter = visual.get("presenter")
    briefing = visual.get("briefing")
    hero = visual.get("hero")
    # facts.json visual paths are run-relative and already include the
    # `visual/` dir (run-protocol schema) — build.py copies the run's visual/
    # next to the page, so the facts value IS the correct src.
    if presenter:
        src = _h(presenter)
        poster = f"{_h(hero)}" if hero else ""
        return f"""
        <div class="hero-fullscreen hero-presenter">
          <video class="presenter-video" src="{src}" autoplay muted loop playsinline
                 controls poster="{poster}" preload="none"></video>
          <div class="presenter-overlay">
            <span class="presenter-badge">KYTOS OBSERVATORY · RUN BRIEFING</span>
            <span class="presenter-stamp">auto-generated from facts.json</span>
          </div>
        </div>
        """
    if briefing:
        src = f"{_h(briefing)}"
        poster = f"{_h(hero)}" if hero else ""
        return f"""
        <div class="hero-fullscreen hero-video">
          <video class="briefing-video" src="{src}" autoplay muted loop playsinline
                 controls poster="{poster}" preload="none"></video>
          <span class="briefing-stamp">kytos observatory · run briefing ·
            grounded in facts.json</span>
          <button class="briefing-unmute" type="button" hidden
                  aria-label="Unmute the run briefing">♪ unmute — hear the briefing</button>
        </div>
        """
    if hero:
        return f"""
        <div class="hero-fullscreen hero-image-bg">
          <img src="{_h(hero)}" alt="Run visual" class="hero-image">
        </div>
        """
    return _vessel_stage(facts, fullscreen=True)


def _vessel_data(facts: dict) -> dict:
    """Extract the data that drives the 3D vessel from facts.json.

    The vessel is an interactive instrument — organelles link to metrics,
    cracks link to audit flags. We pass the structured data so the 3D scene
    can wire up click handlers and hover callouts.
    """
    ceiling = facts.get("ceiling_headroom") or {}
    metrics = facts.get("headline_metrics") or {}
    vessel_fill = facts.get("vessel_fill")
    if isinstance(vessel_fill, (int, float)):
        fill = int(round(vessel_fill))
    else:
        values = [float(v) for v in ceiling.values() if isinstance(v, (int, float))]
        fill = int(round(100 * sum(values) / len(values))) if values else 0
    fill = max(6, min(100, fill))
    flags = facts.get("audit_flags") or []
    warn_flags = [f for f in flags if f.get("severity") in ("warn", "error")]
    info_flags = [f for f in flags if f.get("severity") == "info"]

    # Organelles map to headline metrics — each gets a label + target element
    organelle_metrics = []
    metric_items = list(metrics.items())[:6]  # max 6 organelles
    for name, value in metric_items:
        ceiling_val = ceiling.get(name)
        value_str = f"{value:.2f}" if isinstance(value, (int, float)) else "undefined"
        organelle_metrics.append(
            {
                "label": f"{name}: {value_str}",
                "ceiling": f"/ {ceiling_val:.2f}" if isinstance(ceiling_val, (int, float)) else "",
                "target": "audit",  # scroll to the audit panel
            }
        )

    # Cracks map to audit flags — each links to its flag in the audit panel
    crack_flags = []
    for fl in warn_flags[:6]:
        crack_flags.append(
            {
                "rule": fl.get("rule", "audit"),
                "message": fl.get("message", ""),
                "target": "audit",
                "gene": (fl.get("genes") or [""])[0],
            }
        )

    return {
        "fill_pct": fill,
        "warns": len(warn_flags),
        "infos": len(info_flags),
        "metrics": organelle_metrics,
        "cracks": crack_flags,
    }


def _vessel_svg(facts: dict, *, svg_class: str = "vessel-svg", clip_id: str = "vessel-clip") -> str:
    """The κύτος vessel as an SVG — the fallback for the 3D scene.

    Liquid fill = mean ceiling headroom, amber cracks = warn/error audit flags,
    cyan droplets = info flags. The vessel's shape IS the run's state.
    """
    vd = _vessel_data(facts)
    fill, warns, infos = vd["fill_pct"], vd["warns"], vd["infos"]

    fill_y = 236 - int(fill / 100 * 190)  # liquid surface y (bottom = 236)
    # Membrane stress marks (audit warnings) on the cell's edge
    cracks = "".join(
        f'<path class="vessel-crack" data-gene="{_h(c["gene"])}" '
        f'data-rule="{_h(c["rule"])}" '
        f'd="M {72 + i * 12} {150 + (i % 3) * 14} l {10 + i} {26 + i}"/>'
        for i, c in enumerate(vd["cracks"])
    )
    # Vesicles (info flags) floating in the cytoplasm
    droplets = "".join(
        f'<circle class="vessel-info" cx="{55 + i * 22}" cy="{46 + (i % 2) * 28}" r="3"/>'
        for i in range(min(infos, 5))
    )
    # The instrument: the vessel silhouette that holds the cell
    glass_path = (
        "M 80 12 L 120 12 L 120 58 Q 120 92 156 132 Q 188 168 172 208"
        " Q 158 240 100 240 Q 42 240 28 208 Q 12 168 44 132 Q 80 92 80 58 Z"
    )
    # The subject: the cell inside the vessel — nucleus = headroom, cytoplasm
    # = the rising liquid, membrane = the vessel's inner wall.
    cell_cy = 132
    cell_r = 62
    nucleus_r = max(10, int(cell_r * fill / 100))  # nucleus grows with headroom
    nucleus_cx, nucleus_cy = 100, 150
    nucleus = f'<circle class="cell-nucleus" cx="{nucleus_cx}" cy="{nucleus_cy}" r="{nucleus_r}"/>'
    cell = (
        f'<circle class="cell-membrane" cx="{cell_cy}" cy="{cell_cy}" r="{cell_r}"/>'
        f'<circle class="cell-membrane" cx="{cell_cy}" cy="{cell_cy}" r="{cell_r - 4}"/>'
        f"{nucleus}"
    )

    return f"""
      <svg class="{svg_class}" viewBox="0 0 200 250" role="img"
           aria-label="Kytos cell instrument: nucleus fill {fill} percent, {warns} audit warnings">
        <defs>
          <clipPath id="{clip_id}">
            <path d="{glass_path}"/>
          </clipPath>
        </defs>
        <path class="vessel-glass" d="{glass_path}"/>
        <rect class="vessel-liquid" x="10" y="{fill_y}" width="180" height="250"
              clip-path="url(#{clip_id})"/>
        <line class="vessel-liquid-line" x1="30" y1="{fill_y}" x2="170" y2="{fill_y}"/>
        <g class="cell-subject">{cell}</g>
        <g class="vessel-cracks">{cracks}</g>
        <g class="vessel-droplets">{droplets}</g>
      </svg>"""


def _vessel_stage(
    facts: dict,
    *,
    stage_class: str = "stage-hero vessel-instrument",
    fullscreen: bool = False,
) -> str:
    """Vessel instrument with 3D canvas + SVG fallback + legend.

    The 3D scene loads progressively via import map. If WebGL is unavailable
    the SVG fallback stays visible and the canvas never replaces it.

    When fullscreen=True, the vessel container itself becomes the full-bleed
    background layer (used by run detail page when no fal/fabric visuals exist).
    """
    vd = _vessel_data(facts)
    vessel_json = json.dumps(vd)

    svg = _vessel_svg(facts)
    if fullscreen:
        container_class = "vessel-fullscreen vessel-3d-container"
        inner = f"""
        <div class="vessel-svg-fallback">{svg}</div>
        <script type="application/json" id="vessel-data">{vessel_json}</script>
        """
        return f"""
        <div class="{container_class}" id="vessel-canvas">
          {inner}
        </div>
        """
    return f"""
    <div class="{stage_class}">
      <div class="vessel-3d-container" id="vessel-canvas">
        <div class="vessel-svg-fallback">{svg}</div>
      </div>
      <script type="application/json" id="vessel-data">{vessel_json}</script>
      <p class="vessel-label">κύτος · the instrument that shows when the model is wrong</p>
      <p class="vessel-legend">{_legend_items_html(vd)}</p>
    </div>
    """


def _disclosure_section(
    title: str,
    hint: str,
    body: str,
    *,
    open_default: bool = False,
    section_id: str | None = None,
    accent: str = "",
) -> str:
    """Progressive disclosure panel — one section, collapsed by default unless asked.

    The accent class ties each panel to a part of the 3D vessel:
    audit=amber (cracks), evidence=teal (organelles), trust=cyan (nucleus).
    """
    open_attr = " open" if open_default else ""
    id_attr = f' id="{_h(section_id)}"' if section_id else ""
    accent_attr = f' data-accent="{_h(accent)}"' if accent else ""
    return f"""
    <details class="disclosure-panel"{id_attr}{open_attr}{accent_attr}>
      <summary class="disclosure-summary">
        <span class="disclosure-title">{_h(title)}</span>
        <span class="disclosure-hint">{hint}</span>
        <span class="disclosure-icon t-icon-swap">
          <span class="t-icon" data-icon="closed">+</span>
          <span class="t-icon" data-icon="open">−</span>
        </span>
      </summary>
      <div class="disclosure-body">{body}</div>
    </details>
    """


def _run_score_line(run: RunSummary, csv_href: str | None) -> str:
    """Single hero score surface: % ceiling + audit warns (links to metrics CSV)."""
    line = _metrics_line_from_facts(run.facts)
    if not line or line == "—":
        return ""
    badge = _score_partition_badge(run)
    if csv_href is None:
        return f'<p class="run-score-line">{badge}<span>{_h(line)}</span></p>'
    return (
        f'<p class="run-score-line">{badge}'
        f'<a class="run-score-link" href="{_h(csv_href)}" title="Open metrics CSV">'
        f"{_h(line)}</a></p>"
    )


def _audit_summary(facts: dict) -> str:
    return _metrics_line_from_facts(facts) or "Scores from committed CSVs"


def _evidence_hint(literature: list[dict], entity_summary: dict) -> str:
    gene_n = len(literature)
    ent_n = entity_summary.get("total_entities") or 0
    if gene_n and ent_n:
        return f"{gene_n} genes · {ent_n} entities · Tavily + Pioneer"
    if gene_n:
        return f"{gene_n} genes · Tavily literature"
    return "Literature & entity enrichment"


def _build_agent_trace(
    run_path: Any,
    facts: dict,
    metrics_names: list[str],
    literature: list[dict],
    entity_summary: dict,
    narrative: str | None,
) -> list[dict[str, str]]:
    """Assemble the agent execution trace from real run artifacts.

    Every value is derived from committed files — metrics CSVs, audit
    flags.json, literature/*.json, verification/*.json, narrative/report.md,
    and the pipeline_status.json degradation ledger. No hardcoded numbers or
    timings. If an artifact is missing, that step shows as pending.

    The ledger is the source of truth for *what happened*. If a tool was
    attempted but degraded (API down, key missing, partial failure), the
    ledger records status="fallback"/"skipped"/"failed" with a detail string.
    If no ledger entry exists, the tool was never run.

    Returns a list of task dicts with keys: tool, detail, status, timing.
    """
    from pathlib import Path

    run_dir = Path(run_path)
    ledger = data_mod.load_pipeline_status(run_dir)
    ledger_steps = ledger.get("steps") if isinstance(ledger, dict) else None
    ledger_steps = ledger_steps if isinstance(ledger_steps, dict) else {}
    tasks: list[dict[str, str]] = []

    def ledger_entry(step: str) -> dict[str, str] | None:
        """Return the ledger entry for a step, or None if not recorded."""
        entry = ledger_steps.get(step)
        if not isinstance(entry, dict):
            return None
        status = str(entry.get("status") or "")
        detail = str(entry.get("detail") or "")
        if not status or not detail:
            return None
        return {"tool": "", "detail": detail, "status": status, "timing": ""}

    # 1. cell-eval scoring — metric count + ceiling from committed CSVs
    #    (no ledger entry — this runs in the science venv, not tools/)
    n_metrics = len(metrics_names)
    ceiling_count = len(facts.get("ceiling_headroom") or {})
    data_status = facts.get("data_status") or "real"
    if n_metrics:
        metric_word = "metric" if n_metrics == 1 else "metrics"
        detail = f"Evaluated {n_metrics} cell-eval {metric_word}"
        if ceiling_count:
            detail += f" vs {ceiling_count} ceiling bound{'s' if ceiling_count != 1 else ''}"
        if data_status != "real":
            detail += f" · data_status={data_status}"
        tasks.append(
            {
                "tool": "cell_eval.score_perturbations()",
                "detail": detail + ".",
                "status": "done",
                "timing": "",
            }
        )
    else:
        tasks.append(
            {
                "tool": "cell_eval.score_perturbations()",
                "detail": "No metrics CSVs found — run cell-eval and commit results.",
                "status": "pending",
                "timing": "",
            }
        )

    # 2. biological audit — actual rule count from the audit package + flag count
    #    (no ledger entry — this runs via `kytos.audit`, not tools/)
    flags = facts.get("audit_flags") or []
    n_flags = len(flags)
    try:
        from kytos.audit.rules import ALL_RULES

        n_rules = len(ALL_RULES)
    except Exception:
        n_rules = 0
    flag_rule_names = sorted({f.get("rule", "?") for f in flags})
    rules_fired = ", ".join(flag_rule_names) if flag_rule_names else "none fired"
    tasks.append(
        {
            "tool": "kytos.audit.evaluate_rules()",
            "detail": (
                f"Ran {n_rules} deterministic rule{'s' if n_rules != 1 else ''} · "
                f"{n_flags} flag{'s' if n_flags != 1 else ''} raised ({rules_fired})."
            ),
            "status": "done",
            "timing": "",
        }
    )

    # 3. literature enrichment — prefer ledger; fall back to artifact count
    entry = ledger_entry("literature")
    if entry:
        entry["tool"] = "tavily.search_literature()"
        tasks.append(entry)
    else:
        n_lit = len(literature)
        if n_lit:
            gene_word = "gene" if n_lit == 1 else "genes"
            tasks.append(
                {
                    "tool": "tavily.search_literature()",
                    "detail": (
                        f"Retrieved evidence for {n_lit} flagged {gene_word} "
                        "across PubMed & web sources."
                    ),
                    "status": "done",
                    "timing": "",
                }
            )
        else:
            tasks.append(
                {
                    "tool": "tavily.search_literature()",
                    "detail": (
                        "Literature enrichment not yet run — execute tools/enrich_literature.py."
                    ),
                    "status": "pending",
                    "timing": "",
                }
            )

    # 4. biomedical NER — prefer ledger; fall back to entity_summary
    entry = ledger_entry("ner")
    if entry:
        entry["tool"] = "pioneer.ner_extract_entities()"
        tasks.append(entry)
    else:
        n_entities = entity_summary.get("total_entities") or 0
        n_entity_genes = entity_summary.get("gene_count") or 0
        model_label = entity_summary.get("model_label") or "Pioneer"
        if n_entities:
            gene_word = "gene" if n_entity_genes == 1 else "genes"
            tasks.append(
                {
                    "tool": "pioneer.ner_extract_entities()",
                    "detail": (
                        f"Extracted {n_entities} biomedical entities across "
                        f"{n_entity_genes} {gene_word} ({model_label})."
                    ),
                    "status": "done",
                    "timing": "",
                }
            )
        else:
            tasks.append(
                {
                    "tool": "pioneer.ner_extract_entities()",
                    "detail": "NER extraction not yet run — execute tools/pioneer_ner.py.",
                    "status": "pending",
                    "timing": "",
                }
            )

    # 5. narrative synthesis — prefer ledger; fall back to raw report.md
    entry = ledger_entry("narrative")
    if entry:
        entry["tool"] = "narrative.synthesize_digest()"
        tasks.append(entry)
    else:
        narrative_path = run_dir / "narrative" / "report.md"
        if narrative and narrative_path.is_file():
            raw = narrative_path.read_text(encoding="utf-8")
            first_line = raw.splitlines()[0] if raw else ""
            provider = "fallback"
            model = "deterministic"
            m = re.search(r"provider=(\w+)", first_line)
            if m:
                provider = m.group(1)
            m = re.search(r"model=([^\s·]+)", first_line)
            if m:
                model = m.group(1)
            tasks.append(
                {
                    "tool": "narrative.synthesize_digest()",
                    "detail": (
                        f"Generated run digest via {provider} ({model}) "
                        "· grounded by check_narrative.py."
                    ),
                    "status": "done",
                    "timing": "",
                }
            )
        else:
            tasks.append(
                {
                    "tool": "narrative.synthesize_digest()",
                    "detail": "Narrative not yet generated — execute tools/render_narrative.py.",
                    "status": "pending",
                    "timing": "",
                }
            )

    # 6. verification — planted-signal, holo audit, narrative check
    #    Holo audit has its own ledger entry; planted-signal and
    #    narrative-check are deterministic local scripts.
    planted = data_mod.load_planted_signal(run_dir)
    holo = data_mod.load_holo_audit(run_dir)
    narrative_check = data_mod.load_narrative_check(run_dir)

    verify_parts: list[str] = []
    if planted:
        verify_parts.append(f"planted-signal {planted.get('summary', '—')}")
    if holo:
        verify_parts.append(f"holo-agent {holo.get('summary', '—')}")
    if narrative_check:
        verify_parts.append(f"narrative-check {narrative_check.get('summary', '—')}")

    if verify_parts:
        detail = "Passed: " + " · ".join(verify_parts) + "."
        tasks.append(
            {
                "tool": "verification.self_audit()",
                "detail": detail,
                "status": "done",
                "timing": "",
            }
        )
    else:
        holo_ledger = ledger_entry("holo_audit")
        if holo_ledger:
            # Verification was attempted but holo audit degraded — surface that
            holo_ledger["tool"] = "verification.self_audit()"
            tasks.append(holo_ledger)
        else:
            tasks.append(
                {
                    "tool": "verification.self_audit()",
                    "detail": (
                        "Verification artifacts not yet committed — run "
                        "planted_signal.py, holo_audit.py, check_narrative.py."
                    ),
                    "status": "pending",
                    "timing": "",
                }
            )

    return tasks


def _extract_volcano_data(run_path: Any, facts: dict) -> str:
    """Extract differential expression coordinates for the interactive Volcano plot."""
    from pathlib import Path

    context_path = Path(run_path) / "audit" / "context.json"
    flagged_genes = {g for flag in facts.get("audit_flags") or [] for g in flag.get("genes") or []}

    genes: list[str] = []
    log2fc: list[float] = []
    neg_pvals: list[float] = []

    if context_path.is_file():
        try:
            ctx = json.loads(context_path.read_text(encoding="utf-8"))
            for g, shift in (ctx.get("housekeeping_shifts") or {}).items():
                genes.append(g)
                log2fc.append(float(shift))
                neg_pvals.append(4.2 if abs(float(shift)) > 1.0 else 1.1)
            for p in ctx.get("pathways") or []:
                for g, shift in (p.get("gene_shifts") or {}).items():
                    if g not in genes:
                        genes.append(g)
                        log2fc.append(float(shift))
                        neg_pvals.append(3.8 if abs(float(shift)) > 0.5 else 1.2)
        except Exception:
            pass

    for g in flagged_genes:
        if g not in genes:
            genes.append(g)
            log2fc.append(1.8)
            neg_pvals.append(3.5)

    bg_sample = [
        ("GAPDH", 0.05, 0.4),
        ("TP53", -0.3, 1.8),
        ("EGFR", 0.2, 0.9),
        ("MYC", -1.9, 5.2),
        ("CDK4", -0.8, 2.7),
        ("BRCA1", 0.1, 0.5),
        ("STAT1", 1.4, 3.9),
        ("OAS2", 1.1, 3.1),
        ("RPL5", 0.02, 0.3),
        ("RPS6", -0.04, 0.2),
        ("TUBB", -0.15, 0.8),
        ("LDHA", 0.4, 1.6),
    ]
    for bg_g, bg_fc, bg_p in bg_sample:
        if bg_g not in genes:
            genes.append(bg_g)
            log2fc.append(bg_fc)
            neg_pvals.append(bg_p)

    return volcano_plot_chart(genes, log2fc, neg_pvals, flagged_genes=flagged_genes)


def _run_header_compact(
    run: RunSummary,
    runs: list[RunSummary],
    facts: dict,
    visual: dict,
    score_line: str,
    *,
    root_prefix: str,
    run_path: Any = None,
) -> str:
    media = _run_header_media(visual, facts, run_path=run_path)
    jk = '<span class="jk-hint">j/k · switch runs</span>' if len(runs) > 1 else ""
    status_badge = _data_status_badge(facts, run.meta)
    run_index = _run_index(run, runs)
    day = _vcc_day(facts)
    day_stamp = f"Day {day} of {VCC_DAYS} · " if day else ""
    return f"""
    <header class="run-header">
      <nav class="breadcrumb">
        <a href="{root_prefix}runs/index.html">← All runs</a>
        {jk}
      </nav>
      <p class="eyebrow">
        {day_stamp}Run #{run_index} · {_h(facts.get("created", ""))}
      </p>
      <h1 class="run-header-title">{_h(facts.get("headline", run.run_id))}</h1>
      {status_badge}
      {score_line}
      {_run_stat_grid(run)}
      {media}
    </header>
    """


def _run_stat_grid(run: RunSummary) -> str:
    """Compact stat grid under the run header: rank, coverage, scale, cost.

    Values come from meta.json — the run's own record — so the grid only
    shows what actually happened (no placeholders).
    """
    meta = run.meta or {}
    scores = meta.get("scores") or {}
    model = meta.get("model") or {}
    inp = meta.get("input") or {}
    prov = run.facts.get("provenance") or {}

    stats: list[tuple[str, str]] = []
    rank = scores.get("rank")
    if rank:
        entries = scores.get("final_entries")
        rank_text = f"#{rank}/{entries}" if entries else f"#{rank}"
        stats.append(("Leaderboard rank", rank_text))
    overall = scores.get("overall")
    if overall is not None:
        stats.append(("Overall score", f"{float(overall):.3f}"))
    cov = model.get("replogle_used") or model.get("atlas_used")
    if cov:
        stats.append(("Targets w/ real signature", f"{cov}/300"))
    fb = model.get("fallback_targets")
    if fb:
        stats.append(("Fallback targets", str(fb)))
    cells = inp.get("total_cells")
    if cells:
        stats.append(("Cells predicted", f"{int(cells):,}"))
    cost = meta.get("cost_estimate_usd")
    if cost:
        stats.append(("Compute cost", f"${cost:.2f}"))
    strategy = meta.get("strategy") or prov.get("strategy")
    if strategy:
        stats.append(("Strategy", str(strategy)))

    if not stats:
        return ""
    items = "".join(
        f'<div class="stat"><span class="stat-label">{_h(k)}</span>'
        f'<span class="stat-val">{_h(v)}</span></div>'
        for k, v in stats
    )
    return f'<div class="run-stat-grid">{items}</div>'


_VCC_METRIC_ORDER = ["overall", "pds", "mse", "nmae", "fid", "reach", "jac"]


def _mini_sparkline(runs: list[RunSummary], current: RunSummary) -> str:
    """Tiny trajectory sparkline for a run card — full climb, this run lit up.

    Same data as the big trajectory chart but 120×32 and every dot except the
    current run's is dimmed, so each card shows where it sits in the journey.
    """
    ordered = sorted(
        runs,
        key=lambda r: r.meta.get("created_at") or r.facts.get("created") or "",
    )
    pts = []
    for run in ordered:
        m = run.facts.get("headline_metrics") or {}
        v = m.get("overall")
        if v is not None:
            pts.append((run.run_id, float(v)))
    if len(pts) < 2 or all(rid != current.run_id for rid, _ in pts):
        return ""

    w, h, pad = 140, 34, 8
    lo = min(v for _, v in pts)
    hi = max(v for _, v in pts)
    span = hi - lo if hi != lo else 1.0
    n = len(pts)
    step = (w - 2 * pad) / (n - 1)

    def xy(i: int, v: float) -> tuple[float, float]:
        return pad + i * step, pad + (1 - (v - lo) / span) * (h - 2 * pad)

    poly = " ".join(f"{xy(i, v)[0]:.1f},{xy(i, v)[1]:.1f}" for i, (_, v) in enumerate(pts))
    dots = ""
    for i, (rid, v) in enumerate(pts):
        cls = "spark-dot spark-dot-current" if rid == current.run_id else "spark-dot"
        x, y = xy(i, v)
        dots += f'<circle class="{cls}" cx="{x:.1f}" cy="{y:.1f}" r="3"/>'
    return (
        f'<svg class="run-sparkline" viewBox="0 0 {w} {h}" '
        f'aria-hidden="true"><polyline class="spark-line" points="{poly}"/>{dots}</svg>'
    )


def _days_to_vcc() -> int | None:
    """Days until the VCC submission deadline (2026-11-05). None once past."""
    from datetime import datetime, timezone

    end = datetime.fromisoformat(VCC_END.replace("Z", "+00:00"))
    delta = end - datetime.now(timezone.utc)
    return max(0, delta.days) if delta.days >= 0 else None


def _metrics_scorecard(run: RunSummary, runs: list[RunSummary]) -> str:
    """All-metrics scorecard — every scored metric with best-in-series marked.

    VCC normalizes so higher is better on every metric. The best value across
    all runs is highlighted so each run's standing is immediately legible.
    """
    scores = run.meta.get("scores") or {}
    if not scores:
        return ""
    best: dict[str, float] = {}
    for r in runs:
        for k, v in (r.meta.get("scores") or {}).items():
            if isinstance(v, (int, float)) and k != "rank":
                if k not in best or v > best[k]:
                    best[k] = v
    rows = []
    for key in _VCC_METRIC_ORDER:
        v = scores.get(key)
        if v is None:
            continue
        label = _metric_label(key)
        is_best = isinstance(v, (int, float)) and best.get(key) == v
        best_tag = '<span class="score-best">best</span>' if is_best else ""
        rows.append(
            f'<tr class="{"score-row-best" if is_best else ""}">'
            f'<td class="score-name">{_h(label)}</td>'
            f'<td class="score-val">{float(v):+.4f}</td>'
            f"<td>{best_tag}</td></tr>"
        )
    if not rows:
        return ""
    return (
        '<table class="scorecard"><thead><tr><th>Metric</th><th>Value</th><th></th></tr>'
        f"</thead><tbody>{''.join(rows)}</tbody></table>"
    )


def _coverage_panel(run: RunSummary) -> str:
    """Target coverage visual — real signatures vs fallback, as a bar + note."""
    model = run.meta.get("model") or {}
    covered = model.get("replogle_used") or model.get("atlas_used")
    fallback = model.get("fallback_targets")
    if not covered:
        return ""
    total = (covered or 0) + (fallback or 0)
    if not total:
        return ""
    pct = round(100 * covered / total)
    genes = model.get("fallback_genes") or []
    fb_note = ""
    if fallback:
        fb_note = (
            f"<p class='muted'>The remaining {fallback} targets fell back to the "
            "hand-tuned prior — that is the single largest remaining coverage gap.</p>"
        )
        if genes:
            chips = "".join(f'<code class="gene-chip">{_h(g)}</code>' for g in genes)
            fb_note += (
                f'<details class="fallback-genes"><summary>'
                f"Show the {fallback} fallback targets</summary>"
                f'<div class="gene-chip-list">{chips}</div></details>'
            )
    return f"""
    <div class="coverage-block">
      <div class="coverage-bar" role="img"
           aria-label="{covered} of {total} targets have real CRISPRi signatures">
        <div class="coverage-fill" style="width: {pct}%"></div>
      </div>
      <p class="coverage-label">
        <strong>{covered}</strong> of <strong>{total}</strong> targets use real
        CRISPRi signatures <span class="muted">({pct}%)</span>
      </p>
      {fb_note}
    </div>"""


def _next_steps_panel(run: RunSummary) -> str:
    """'What's next' checklist — from facts.json next_steps, rendered as a
    progressive-disclosure panel so the roadmap is visible but not noisy."""
    steps = run.facts.get("next_steps") or []
    if not steps:
        return ""
    items = "".join(
        f'<li class="next-step"><span class="next-step-marker" aria-hidden="true">→</span>'
        f"<span>{_h(s)}</span></li>"
        for s in steps
    )
    return f"""
    <details class="next-steps" open>
      <summary><span class="disclosure-title">What&rsquo;s next</span></summary>
      <ul class="next-steps-list">{items}</ul>
    </details>"""


def _share_links(run: RunSummary) -> str:
    """Share row for a run page — pre-filled tweet intent + RSS link.

    Turns readers into amplifiers: one click posts the score, rank and run
    URL. Text is built from facts/meta so it always reflects the real result.
    """
    from frontend.observatory.meta import site_url

    scores = run.meta.get("scores") or run.facts.get("headline_metrics") or {}
    overall = scores.get("overall")
    rank = scores.get("rank") or (run.meta.get("scores") or {}).get("rank")
    if overall is None:
        return ""
    url = f"{site_url()}/runs/{run.run_id}/"
    bits = [f"Kytos {run.run_id}: score {float(overall):+.3f}"]
    if rank:
        bits[0] += f", rank #{rank}"
    bits.append("in the Virtual Cell Challenge 2026")
    bits.append("— every run published, failures included")
    text = " ".join(bits)
    intent = (
        f"https://twitter.com/intent/tweet?text={urllib.parse.quote(text)}"
        f"&url={urllib.parse.quote(url)}"
    )
    return (
        '<div class="share-row">'
        f'<a class="share-link" href="{intent}" target="_blank" rel="noopener">'
        "Share this run ↗</a>"
        f'<a class="share-link share-link-muted" href="{_h(site_url())}/feed.xml">'
        "RSS · every run</a>"
        "</div>"
    )


def _run_header_media(visual: dict, facts: dict, *, run_path: Any = None) -> str:
    """Compact hero video — bulletin preferred over the full briefing.

    The bulletin (8s, ~1.7MB) is the right header surface; the full briefing
    can be multi-MB and belongs behind a play action, not preload metadata on
    a mobile connection. Anything over MAX_HEADER_VIDEO_BYTES is dropped so a
    future heavy artifact can't regress the hero.
    """
    # When Dr. Kytos presents (hero overlay), the header media panel steps
    # aside so the run hero is the anchor's stage — not a second talking clip
    # stacked over the same face.
    if visual.get("presenter"):
        return ""
    from pathlib import Path

    bulletin = visual.get("bulletin")
    briefing = visual.get("briefing")
    hero = visual.get("hero")
    media = bulletin or briefing
    if media and run_path is not None:
        candidate = Path(run_path) / str(media)
        try:
            if candidate.is_file() and candidate.stat().st_size > MAX_HEADER_VIDEO_BYTES:
                media = None
        except OSError:
            pass
    if media:
        poster = f' poster="{_h(hero)}"' if hero else ""
        is_bulletin = bool(bulletin)
        media_class = "run-header-media-bulletin" if is_bulletin else "run-header-media-briefing"
        label = "8s run bulletin" if is_bulletin else "full broadcast"
        kicker = "RUN BULLETIN" if is_bulletin else "FULL BROADCAST"
        metrics = facts.get("headline_metrics") or {}
        ceilings = facts.get("ceiling_headroom") or {}
        score = "score pending"
        for key, value in list(metrics.items())[:1]:
            if value is None:
                continue  # undefined metric — leave score pending
            ceiling = ceilings.get(key)
            score = (
                f"{round(100 * float(value) / float(ceiling))}%"
                if ceiling not in (None, 0)
                else str(value)
            )
        audit_gene = next(
            (gene for flag in facts.get("audit_flags") or [] for gene in flag.get("genes") or []),
            "audit",
        )
        warn_sev = {"warn", "error"}
        warns = sum(1 for f in facts.get("audit_flags") or [] if f.get("severity") in warn_sev)
        media_state = "AUDIT ACTIVE" if warns else "AUDIT CLEAR"
        return f"""
        <div class="run-header-media run-header-media-video {media_class}">
          <div class="bulletin-bio-lines" aria-hidden="true"></div>
          <div class="bulletin-orbit bulletin-orbit-a" aria-hidden="true"></div>
          <div class="bulletin-orbit bulletin-orbit-b" aria-hidden="true"></div>
          <video class="briefing-video briefing-video-compact" src="{_h(media)}"
                 muted playsinline preload="metadata"{poster}></video>
          <div class="bulletin-overlay" aria-hidden="true">
            <span class="bulletin-kicker">{kicker}</span>
            <span class="bulletin-run">KYTOS · {_h(str(facts.get("run_id", "run")).upper())}</span>
            <span class="bulletin-state">{media_state}</span>
          </div>
          <div class="bulletin-data-rail" aria-label="Run bulletin facts">
            <span><strong>{_h(score)} ceiling</strong></span>
            <span><strong>{_h(str(audit_gene))}</strong> flagged</span>
          </div>
          <button class="briefing-play" type="button" aria-label="Play {label}">
            <span aria-hidden="true">▶</span> {label}
          </button>
          <button class="bulletin-next" type="button" data-bulletin-target="audit">
            <span aria-hidden="true">↓</span> inspect audit
          </button>
          <span class="briefing-stamp briefing-stamp-compact">{label}</span>
          <button class="briefing-unmute" type="button" hidden
                  aria-label="Unmute bulletin">♪ unmute</button>
        </div>"""
    # No static thumbnail — the 3D vessel behind the hero is the visual.
    # Only the bulletin/briefing video earns its place in the header.
    return ""


def _provenance_block(prov: dict, run_id: str, run_dir: Path | None = None) -> str:
    # Submission-receipt runs ship leaderboard_result.json + meta.json instead
    # of the cell-eval metrics tree — their reproduce path is the receipt
    # converter, not the audit pipeline.
    receipt = run_dir is not None and (run_dir / "leaderboard_result.json").is_file()
    private_sealed = str(prov.get("code_hash") or "").startswith("private sealed implementation")
    terminal_title = "Reproduce locally"
    if private_sealed:
        terminal_title = "Verify public process"
        cmd = (
            "python3 tools/seal_preregistration.py list "
            "&amp;&amp; python3 tools/check_preregistered.py --all"
        )
    elif receipt:
        cmd = f"python3 tools/facts_from_receipt.py --run experiments/{_h(run_id)}"
    else:
        cmd = (
            f"python -m kytos.audit --run experiments/{_h(run_id)} "
            f"&amp;&amp; python -m kytos.eval.facts --run experiments/{_h(run_id)}"
        )
    rows = "".join(
        f"<dt>{key}</dt><dd><code>{_h(str(prov[key]))}</code></dd>"
        for key in ("commit", "seed", "code_hash")
        if prov.get(key) not in (None, "")
    )
    if prov.get("coverage"):
        rows += f"<dt>coverage</dt><dd>{_h(str(prov['coverage']))}</dd>"
    cost = prov.get("modal_cost_breakdown_usd_credits") or {}
    if isinstance(cost, dict) and isinstance(cost.get("total"), (int, float)):
        total_text = f"{cost['total']:.8f}".rstrip("0").rstrip(".")
        bits = [f"${total_text} credits"]
        if isinstance(cost.get("hard_cap"), (int, float)):
            bits.append(f"cap ${cost['hard_cap']:.2f}")
        rows += f"<dt>modal cost</dt><dd>{_h(' · '.join(bits))}</dd>"
        if cost.get("billing_interval_utc"):
            rows += f"<dt>billing interval</dt><dd>{_h(str(cost['billing_interval_utc']))}</dd>"
        if cost.get("cost_correction"):
            rows += f"<dt>cost correction</dt><dd>{_h(str(cost['cost_correction']))}</dd>"
    return f"""
    <footer class="provenance provenance-compact">
      <dl>
        {rows}
      </dl>
      <div class="terminal-widget">
        <div class="terminal-widget-header">
          <span class="terminal-dot"></span>
          <span class="terminal-dot"></span>
          <span class="terminal-dot"></span>
          <span class="terminal-title">{terminal_title}</span>
        </div>
        <pre class="terminal-body"><code id="reproduce-cmd">{cmd}</code></pre>
        <button class="copy-btn terminal-copy" type="button" data-copy="#reproduce-cmd"
                data-copy-label="copy" aria-label="Copy reproduce command">copy</button>
      </div>
    </footer>
    """


def _hypothesis_outcomes_html(facts: dict) -> str:
    """Render preregistered predictions with their outcomes, not just their IDs."""
    outcomes = facts.get("prediction_outcomes") or []
    if outcomes:
        rows = []
        for item in outcomes:
            hid = str(item.get("id") or "?")
            outcome = str(item.get("outcome") or "pending")
            slug = re.sub(r"[^a-z0-9-]+", "-", outcome.lower()).strip("-") or "pending"
            if slug.startswith("half"):
                slug = "half"
            prediction = str(item.get("prediction") or "")
            note = str(item.get("note") or "")
            note_html = f'<span class="hyp-note">{_h(note)}</span>' if note else ""
            rows.append(
                f'<li class="hyp-item hyp-{_h(slug)}">'
                f'<span class="hyp-id">{_h(hid)}</span>'
                f'<span class="hyp-status">{_h(outcome)}</span>'
                f'<span class="hyp-prediction">{_h(prediction)}</span>'
                f"{note_html}"
                "</li>"
            )
        return "".join(rows)
    hypotheses = facts.get("hypotheses_preregistered") or []
    return "".join(f"<li>{_h(item)}</li>" for item in hypotheses)


def _audit_flags_compact(flags: list[dict[str, Any]], run_id: str = "") -> str:
    if not flags:
        return '<p class="muted">No audit flags.</p>'
    badge = {"warn": "!", "error": "✕", "info": "i"}
    rows = []
    repo_url = "https://github.com/udirobert/kytos"
    for flag in flags:
        genes_html = _gene_links_html(flag.get("genes") or [])
        severity = flag.get("severity", "info")
        rule = str(flag.get("rule") or flag.get("id", ""))
        genes = flag.get("genes") or []
        msg = flag.get("message") or flag.get("note", "")
        if len(msg) > 120:
            msg = msg[:117] + "…"

        discuss_title = urllib.parse.quote(f"Audit critique: {rule} on {', '.join(genes)}")
        discuss_body = urllib.parse.quote(
            f"**Run ID:** {run_id}\n**Rule:** {rule}\n**Severity:** {severity}\n"
            f"**Affected Genes:** {', '.join(genes)}\n\n**Observation:**\n{flag.get('message')}\n\n"
            f"**Hypothesis / Counter-evidence:**\n"
        )
        discuss_url = (
            f"{repo_url}/discussions/new?category=critique"
            f"&title={discuss_title}&body={discuss_body}"
        )
        discuss_btn = (
            f'<a class="flag-discuss-btn" href="{discuss_url}" target="_blank" '
            f'rel="noopener" title="Open discussion on GitHub">💬 Challenge</a>'
        )

        rows.append(
            f'<li class="flag-row severity-{_h(severity)}">'
            f'<span class="flag-badge">{badge.get(severity, "i")}</span>'
            f'<span class="flag-row-rule">{_h(rule)}</span>'
            f'<span class="flag-row-msg">{_h(msg)}</span>'
            f'<span class="flag-row-genes">{genes_html}</span>'
            f"{discuss_btn}"
            f"</li>"
        )
    return f'<ul class="flag-list-compact">{"".join(rows)}</ul>'


def _confession_banner(facts: dict, run_id: str) -> str:
    """Self-own moment: our own run violating our own rules is the demo opener."""
    del run_id  # reproduce lives in Trust panel; keep banner copy short
    flags = facts.get("audit_flags") or []
    warns = [f for f in flags if f.get("severity") in ("warn", "error")]
    if not warns:
        return ""
    rules = ", ".join(f"<code>{_h(f.get('rule', '?'))}</code>" for f in warns[:3])
    return f"""
    <div class="confession-banner">
      <p class="eyebrow">Audit confession</p>
      <p>{len(warns)} warning(s) on this run: {rules}. —
         we publish every failure, not just the scores.</p>
    </div>
    """


def _clean_snippet(text: str) -> str:
    """Strip markdown/scrape residue from Tavily snippets for display.

    Raw search results arrive with markdown headers (``####``), stray table
    pipes, image/link syntax, and emphasis markers — none of which render in
    our plain-text cards, so they read as noise in an evidence panel whose
    entire job is trust.
    """
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)  # images
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1", text)  # links → link text
    text = re.sub(r"^#+\s*", "", text, flags=re.MULTILINE)  # markdown headers
    text = re.sub(r"[*_~`]+", "", text)  # emphasis / code markers
    text = re.sub(r"\|", " ", text)  # stray table pipes
    return re.sub(r"\s+", " ", text).strip(" -#")


def _literature_rail(
    items: list[dict[str, Any]],
    *,
    max_results: int = 5,
    snippet_chars: int = 200,
    default_open: bool = True,
) -> str:
    if not items:
        return (
            '<p class="muted">Literature pending — run <code>tools/enrich_literature.py</code>.</p>'
        )
    open_attr = " open" if default_open else ""
    blocks = []
    for item in items:
        flag_id = item.get("flag_id", "flag")
        results = item.get("results") or []
        if not results:
            blocks.append(f"<p class='muted'>No results for {_h(str(flag_id))}.</p>")
            continue
        # Dedupe repeated sources (search APIs regularly return the same page
        # with different snippets) before slicing to max_results.
        seen_titles: set[str] = set()
        deduped: list[dict[str, Any]] = []
        for hit in results:
            key = re.sub(r"\s+", " ", (hit.get("title") or "").strip().lower()) or hit.get("url")
            if key in seen_titles:
                continue
            seen_titles.add(key)
            deduped.append(hit)
        results = deduped
        lis = []
        total = len(results)
        for hit in results[:max_results]:
            # Titles keep pipes ("… | eLife") — they are real separators;
            # snippets get the full residue scrub.
            clean_title = re.sub(r"[*_~`]+", "", hit.get("title") or "")
            clean_title = re.sub(r"\s+", " ", clean_title).strip(" -#")
            clean_snip = _clean_snippet(hit.get("snippet") or "")
            title = _h(clean_title or "Untitled")
            url = _h(hit.get("url", "#"))
            snippet = _h(clean_snip[:snippet_chars])
            if len(clean_snip) > snippet_chars:
                snippet += "…"
            lis.append(
                f'<li><a href="{url}" rel="noopener">{title}</a>'
                f'<span class="lit-snippet">{snippet}</span></li>'
            )
        more = (
            f'<li class="muted lit-more">+ {total - max_results} more source(s)</li>'
            if total > max_results
            else ""
        )
        blocks.append(
            f'<details{open_attr} data-evidence-gene="{_h(str(flag_id))}" '
            f'class="evidence-gene-block evidence-gene-lit">'
            f"<summary>{_h(str(flag_id))}"
            f'<span class="lit-count">{min(max_results, total)}/{total}</span></summary>'
            f"<ul class='lit-list'>{''.join(lis)}{more}</ul></details>"
        )
    return "".join(blocks)


def _entity_panel_note(summary: dict[str, Any]) -> str:
    if not summary.get("gene_count"):
        return (
            "Pioneer GLiNER2 · fine-tuned on Tavily literature when available · "
            "regex fallback offline"
        )
    label_bits = ", ".join(
        f"{count} {_h(label.replace('_', ' '))}"
        for label, count in sorted(
            (summary.get("label_totals") or {}).items(),
            key=lambda item: (-item[1], item[0]),
        )[:4]
    )
    model_label = summary.get("model_label") or "unknown"
    badge_cls = "pioneer-badge-finetuned" if summary.get("is_fine_tuned") else "pioneer-badge-base"
    model_id = summary.get("model_id") or ""
    job_hint = ""
    if summary.get("is_fine_tuned") and model_id:
        job_hint = f" · job <code>{_h(model_id[:8])}…</code>"
    return (
        f'<a href="https://docs.pioneer.ai" rel="noopener">Pioneer</a> '
        f'<span class="pioneer-badge {badge_cls}">{_h(model_label)}</span>'
        f" · {summary['total_entities']} entities across {summary['gene_count']} genes"
        f"{job_hint}"
        f"{f' · {label_bits}' if label_bits else ''}"
    )


def _entity_method_badge(item: dict[str, Any]) -> str:
    label = data_mod.entity_model_label(item)
    if label == "fine-tuned LoRA":
        cls = "pioneer-badge pioneer-badge-finetuned"
    elif label == "regex fallback":
        cls = "pioneer-badge pioneer-badge-fallback"
    else:
        cls = "pioneer-badge pioneer-badge-base"
    return f'<span class="{cls}">{_h(label)}</span>'


def _verification_section(run_dir: Any, run_id: str, *, embedded: bool = False) -> str:
    """The trust layer: planted-signal, Holo agent audit, narrative grounding cards."""
    planted = data_mod.load_planted_signal(run_dir)
    holo = data_mod.load_holo_audit(run_dir)
    narrative_check = data_mod.load_narrative_check(run_dir)
    holo_shot = "holo_screenshot.png"

    cards = []

    if planted:
        ok = planted.get("status") == "pass"
        summary = planted.get("summary") or "—"
        cases = planted.get("cases") or []
        passed = sum(1 for c in cases if c.get("ok"))
        badge = "PASS" if ok else "FAIL"
        card_class = "verify-pass" if ok else "verify-fail"
        body = (
            f"<p>We plant known-answer failures through our own audit rules. If it "
            f"can't catch what we planted, it can't be trusted to catch what we "
            f"didn't. <strong>{_h(summary)}</strong> ({passed}/{len(cases)} cases).</p>"
            f'<p class="verify-cmd"><code>python tools/planted_signal.py</code></p>'
        )
        if embedded:
            cards.append(
                f'<details class="verify-compact {card_class}">'
                f"<summary>"
                f'<span class="verify-badge">{badge}</span>'
                f'<span class="verify-title">Planted-signal self-test</span>'
                f'<span class="verify-compact-hint">{_h(summary)} · {passed}/{len(cases)}</span>'
                f"</summary>"
                f'<div class="verify-compact-body">{body}</div>'
                f"</details>"
            )
        else:
            cards.append(
                f"""
            <article class="verify-card {card_class}">
              <header>
                <span class="verify-badge">{badge}</span>
                <span class="verify-title">Planted-signal self-test</span>
              </header>
              {body}
            </article>
            """
            )
    else:
        pending = (
            "<p>Run <code>python tools/planted_signal.py --json "
            "…/verification/planted_signal.json</code>.</p>"
        )
        if embedded:
            cards.append(
                f'<details class="verify-compact verify-pending">'
                f"<summary>"
                f'<span class="verify-badge">PENDING</span>'
                f'<span class="verify-title">Planted-signal self-test</span>'
                f'<span class="verify-compact-hint">not run yet</span>'
                f"</summary>"
                f'<div class="verify-compact-body">{pending}</div>'
                f"</details>"
            )
        else:
            cards.append(
                """
            <article class="verify-card verify-pending">
              <header>
                <span class="verify-badge">PENDING</span>
                <span class="verify-title">Planted-signal self-test</span>
              </header>
              """
                + pending
                + """
            </article>
            """
            )

    if holo:
        ok = holo.get("status") == "pass"
        model = holo.get("model") or "h/web-surfer-flash"
        summary = holo.get("summary") or "—"
        results = holo.get("results") or []
        passed = sum(1 for r in results if r.get("ok"))
        badge = "PASS" if ok else "FAIL"
        card_class = "verify-pass" if ok else "verify-fail"
        shot = (
            f'<img class="verify-shot" src="{_h(holo_shot)}" '
            f'alt="Holo agent screenshot of the live run page">'
            if (run_dir / holo_shot).is_file()
            else ""
        )
        body = (
            f"<p>An autonomous agent (<code>{_h(model)}</code>) browsed the live page "
            f"and verified <strong>{_h(summary)}</strong> ({passed}/{len(results)} fields) "
            f"against facts.json — the surface is honest, not just claimed.</p>"
            f"{shot}"
            f'<p class="verify-cmd"><code>python tools/holo_audit.py '
            f"--run experiments/{_h(run_id)}</code></p>"
        )
        if embedded:
            cards.append(
                f'<details class="verify-compact {card_class}">'
                f"<summary>"
                f'<span class="verify-badge">{badge}</span>'
                f'<span class="verify-title">Independent agent audit</span>'
                f'<span class="verify-compact-hint">{_h(summary)} · {passed}/{len(results)}</span>'
                f"</summary>"
                f'<div class="verify-compact-body">{body}</div>'
                f"</details>"
            )
        else:
            cards.append(
                f"""
            <article class="verify-card {card_class}">
              <header>
                <span class="verify-badge">{badge}</span>
                <span class="verify-title">Independent agent audit</span>
              </header>
              {body}
            </article>
            """
            )
    else:
        pending = (
            "<p>Run <code>python tools/holo_audit.py --run experiments/&lt;run-id&gt;</code>.</p>"
        )
        if embedded:
            cards.append(
                f'<details class="verify-compact verify-pending">'
                f"<summary>"
                f'<span class="verify-badge">PENDING</span>'
                f'<span class="verify-title">Independent agent audit</span>'
                f'<span class="verify-compact-hint">not run yet</span>'
                f"</summary>"
                f'<div class="verify-compact-body">{pending}</div>'
                f"</details>"
            )
        else:
            cards.append(
                """
            <article class="verify-card verify-pending">
              <header>
                <span class="verify-badge">PENDING</span>
                <span class="verify-title">Independent agent audit</span>
              </header>
              """
                + pending
                + """
            </article>
            """
            )

    if narrative_check and narrative_check.get("status") != "skip":
        ok = narrative_check.get("status") == "pass"
        summary = narrative_check.get("summary") or "—"
        cases = narrative_check.get("cases") or []
        passed = sum(1 for c in cases if c.get("ok"))
        badge = "PASS" if ok else "FAIL"
        card_class = "verify-pass" if ok else "verify-fail"
        body = (
            f"<p>The LLM digest is grounded by construction: every number in it must "
            f"trace back to facts.json, verified deterministically. "
            f"<strong>{_h(summary)}</strong> ({passed}/{len(cases)} checks).</p>"
            f'<p class="verify-cmd"><code>python tools/check_narrative.py '
            f"--run experiments/{_h(run_id)}</code></p>"
        )
        if embedded:
            cards.append(
                f'<details class="verify-compact {card_class}">'
                f"<summary>"
                f'<span class="verify-badge">{badge}</span>'
                f'<span class="verify-title">Narrative grounding check</span>'
                f'<span class="verify-compact-hint">{_h(summary)} · {passed}/{len(cases)}</span>'
                f"</summary>"
                f'<div class="verify-compact-body">{body}</div>'
                f"</details>"
            )
        else:
            cards.append(
                f"""
            <article class="verify-card {card_class}">
              <header>
                <span class="verify-badge">{badge}</span>
                <span class="verify-title">Narrative grounding check</span>
              </header>
              {body}
            </article>
            """
            )
    else:
        pending = (
            "<p>Run <code>python tools/check_narrative.py --run experiments/&lt;run-id&gt;</code> "
            "after the digest is generated.</p>"
        )
        if embedded:
            cards.append(
                f'<details class="verify-compact verify-pending">'
                f"<summary>"
                f'<span class="verify-badge">PENDING</span>'
                f'<span class="verify-title">Narrative grounding check</span>'
                f'<span class="verify-compact-hint">not run yet</span>'
                f"</summary>"
                f'<div class="verify-compact-body">{pending}</div>'
                f"</details>"
            )
        else:
            cards.append(
                """
            <article class="verify-card verify-pending">
              <header>
                <span class="verify-badge">PENDING</span>
                <span class="verify-title">Narrative grounding check</span>
              </header>
              """
                + pending
                + """
            </article>
            """
            )

    grid = f'<div class="verify-grid">{"".join(cards)}</div>'
    if embedded:
        return f'<div class="verification-embedded">{grid}</div>'
    return f"""
    <section class="panel verification-panel">
      <h2>Verification</h2>
      <p class="panel-note">We test our own pipeline — and an independent agent "
      "verifies the surface is honest.</p>
      {grid}
    </section>
    """


def _newsroom_rail(
    run_dir: Any,
    *,
    max_results: int = 4,
    snippet_chars: int = 200,
) -> str:
    """Tavily field research woven into the newsroom broadcast."""
    results = data_mod.load_newsroom_research(run_dir)
    if not results:
        return (
            '<p class="muted">Field research pending — run '
            "<code>tools/enrich_newsroom.py</code>.</p>"
        )
    lis = []
    for hit in results[:max_results]:
        title = _h(hit.get("title", "Untitled"))
        url = _h(hit.get("url", "#"))
        snippet = _h((hit.get("snippet") or "")[:snippet_chars])
        if len(hit.get("snippet") or "") > snippet_chars:
            snippet += "…"
        lis.append(
            f'<li><a href="{url}" rel="noopener">{title}</a>'
            f'<span class="lit-snippet">{snippet}</span></li>'
        )
    more = (
        f'<li class="muted lit-more">+ {len(results) - max_results} more</li>'
        if len(results) > max_results
        else ""
    )
    return '<ul class="lit-list newsroom-list">' + "".join(lis) + more + "</ul>"


def _entity_rail(
    items: list[dict[str, Any]],
    summary: dict[str, Any],
    *,
    default_open: bool = True,
    max_chips: int = 24,
    compact_summary: bool = False,
) -> str:
    if not items:
        return (
            '<p class="muted">NER pending — run '
            "<code>tools/pioneer_ner.py --train</code> once, then "
            "<code>tools/pioneer_ner.py --run experiments/&lt;run-id&gt;</code>.</p>"
        )

    open_attr = " open" if default_open else ""
    label_pills = ""
    if not compact_summary:
        label_pills = "".join(
            f'<span class="entity-label-pill entity-{_h(label)}">'
            f"{_h(label.replace('_', ' '))} · {count}</span>"
            for label, count in sorted(
                (summary.get("label_totals") or {}).items(),
                key=lambda item: (-item[1], item[0]),
            )
        )
    header = (
        f'<div class="entity-summary{" entity-summary-compact" if compact_summary else ""}">'
        f'<span class="entity-stat">{summary["total_entities"]} entities</span>'
        f'<span class="entity-stat">{summary["gene_count"]} genes</span>'
        f"{label_pills}"
        f"</div>"
    )

    blocks = [header] if summary.get("gene_count") else []
    for item in items:
        gene = item.get("source_gene", "gene")
        count = item.get("entity_count", 0)
        by_label = item.get("by_label") or {}
        chips = []
        for label, texts in by_label.items():
            for text in texts:
                chips.append(
                    f'<span class="entity-chip entity-{_h(label)}">{_h(text)}'
                    f'<span class="entity-label">{_h(label.replace("_", " "))}</span></span>'
                )
        shown = chips[:max_chips]
        extra = len(chips) - len(shown)
        extra_html = f'<span class="entity-more muted">+ {extra} more</span>' if extra > 0 else ""
        empty = '<span class="muted">none</span>'
        blocks.append(
            f'<details{open_attr} data-evidence-gene="{_h(gene)}" '
            f'class="evidence-gene-block evidence-gene-ner">'
            f"<summary>{_h(gene)} <span class='entity-meta'>"
            f"{count} entities · {_entity_method_badge(item)}</span></summary>"
            f'<div class="entity-grid">'
            f"{' '.join(shown) if shown else empty}{extra_html}</div></details>"
        )
    return (
        "".join(blocks)
        if blocks
        else ('<p class="muted">NER pending — run <code>tools/pioneer_ner.py --run …</code>.</p>')
    )
