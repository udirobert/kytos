"""Observatory static site build smoke tests."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FRONTEND = ROOT / "frontend"


def test_build_produces_run_page(tmp_path: Path) -> None:
    dist = tmp_path / "dist"
    # NOTE: builds the production experiments/ tree — several assertions pin
    # k001's enriched artifacts (narrative, briefing video). Adding runs must
    # not break this contract; only k001-specific contents are asserted.
    result = subprocess.run(
        [sys.executable, str(FRONTEND / "build.py"), "--out", str(dist)],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
        env={**__import__("os").environ, "KYTOS_SITE_URL": "https://kytos.example"},
    )
    if result.returncode != 0:
        # Surface stderr so CI failures are debuggable instead of a bare
        # CalledProcessError with captured-but-unprinted output.
        raise AssertionError(
            f"build.py exited {result.returncode}\n"
            f"--- stdout ---\n{result.stdout}\n"
            f"--- stderr ---\n{result.stderr}"
        )
    assert "Built" in result.stdout

    home = dist / "index.html"
    about = dist / "about" / "index.html"
    run_page = dist / "runs" / "k001-mean-shift-baseline" / "index.html"
    assert home.is_file()
    assert about.is_file()
    assert run_page.is_file()

    home_html = home.read_text(encoding="utf-8")
    about_html = about.read_text(encoding="utf-8")
    html = run_page.read_text(encoding="utf-8")
    runs_html = (dist / "runs" / "index.html").read_text(encoding="utf-8")

    assert 'rel="icon"' in home_html
    assert 'property="og:image"' in home_html
    assert 'name="twitter:card"' in home_html
    assert "https://kytos.example/" in home_html
    assert "Inspect latest publication" in home_html
    assert "Compare every run" in home_html
    assert "home-scroll-hint" not in home_html
    assert "home-data-strip" not in home_html
    assert "hero-copy" in home_html
    assert "home-vessel-legend" in home_html
    # (run-strip presence depends on run count — the strip renders when ≥2
    # runs exist; do not pin it either way here)
    assert "Latest publication" in home_html
    assert "Scorecard" in home_html
    assert "log-chapter" in home_html
    # Home uses the chronological sparkline; /runs/ uses a score-sorted
    # bar chart — same data, different questions.
    assert "traj-line" in home_html
    assert "traj-bars" not in home_html

    assert "VEED Summer Lock-In" in about_html
    assert "vessel-about-panel" in about_html
    assert "Today · London" not in about_html
    assert "vcc-stats" in about_html
    assert "Opt-in closed" in about_html
    assert "Why the Observatory" in about_html
    assert "substantiation-panel" in about_html
    assert "evidence-strip" in about_html

    assert "k001-mean-shift-baseline" in html
    assert "DE gene recall" in html
    assert "disclosure-panel" in html
    assert "Audit &amp; metrics" in html
    assert "gene-evidence-link" in html
    assert "evidence-block" in html
    assert "run-score-line" in html
    assert "narrative-more" in html
    # k001 ships the Dr. Kytos presenter (visual.presenter) — the anchor owns
    # the run hero, so the header media panel steps aside (single video per
    # surface). The bulletin stays committed; the 16MB full briefing does not
    # (over the media commit cap — the deployed site only ships clips that
    # git+Netlify can host).
    media_dir = dist / "runs" / "k001-mean-shift-baseline" / "visual"
    assert (media_dir / "presenter.mp4").is_file()
    assert (media_dir / "bulletin.mp4").is_file()
    assert not (media_dir / "briefing.mp4").exists()
    assert 'data-copy-label="copy"' in html
    assert "chart-details" in html
    assert "run-header" in html
    assert "vessel3d.js" in html
    # Lateral nav: the full pill strip folds behind a switcher; k001 is the
    # first run so the prev slot is an empty spacer (no link back).
    assert "run-switcher" in html
    assert "switcher-next" in html
    assert "% ceiling" in html
    assert "metrics-chart-data" in html
    assert "vessel3d.js" not in runs_html
    assert "runs-header" in runs_html
    assert "runs-matrix-table" in runs_html
    assert "Cross-experiment matrix" in runs_html
    assert "run-card" in runs_html
    assert "Score by run" in runs_html
    assert "traj-bars" in runs_html
    assert "traj-line" not in runs_html
    assert "traj-bar-row" in runs_html
    # Component matrix: per-metric diverging bars under the overall chart.
    assert "component-matrix" in runs_html
    assert "cm-col-label" in runs_html
    assert "component-matrix" not in home_html
    # Bar rows link into run pages relative to /runs/ — pin the best row.
    assert 'class="traj-bar-row is-best" href="../runs/k043-final-sagr-dm/index.html"' in runs_html
    assert "k043-final-sagr-dm †" in runs_html
    assert "official hidden-test result" in runs_html

    final_html = (dist / "runs" / "k043-final-sagr-dm" / "index.html").read_text(encoding="utf-8")
    assert "official final · hidden test panel" in final_html
    assert "#312/805" in final_html
    assert "Overall score 0.138" in final_html

    migration_html = (dist / "runs" / "k224-anchor-contract-migration" / "index.html").read_text(
        encoding="utf-8"
    )
    assert "metric-contract audit overturned" in migration_html
    assert "wrong-expression-member" in migration_html
    assert "invalid-zero-clipped-average" in migration_html
    assert "s=2 is the best corrected amplitude reading" in migration_html

    gate_b_html = (dist / "runs" / "k225-sign-head-gate-b" / "index.html").read_text(
        encoding="utf-8"
    )
    assert "worst reach loss span 0.269" in gate_b_html
    assert "primary shk300 improves both anchored" in gate_b_html
    assert 'hyp-status">falsified' in gate_b_html
    assert 'hyp-status">held' in gate_b_html
    assert "modal cost" in gate_b_html
    assert "$0.75685092 credits" in gate_b_html
    assert "cap $10.00" in gate_b_html
    assert "Verify public process" in gate_b_html
    assert "python3 tools/seal_preregistration.py list" in gate_b_html
    assert "python -m kytos.audit --run experiments/k225-sign-head-gate-b" not in gate_b_html

    # Quantum workstream page — c008 QPU tomography showcase.
    quantum = dist / "quantum" / "index.html"
    assert quantum.is_file()
    quantum_html = quantum.read_text(encoding="utf-8")
    assert "KRAS was called undruggable" in quantum_html
    assert "q-graph-data" in quantum_html  # interactive widget data baked
    assert "data-qwidget" in quantum_html
    assert "ibm_fez" in quantum_html
    assert "db1crfrid5ic73eqvk1g" in quantum_html  # KRAS IBM job receipt
    assert "random control" in quantum_html
    assert "c008-moth-qpu-tomography" in quantum_html
    assert "c001-ctrw-full-vs-coarse" in quantum_html  # full c-arc present
    assert (dist / "quantum" / "figs" / "fig1_coupling_graphs.png").is_file()
    # Qollab chapter: separate, dated, data-driven from qollab/observed-run.json.
    assert 'id="qollab"' in quantum_html
    assert "data-qlwidget" in quantum_html
    assert "0.39551" in quantum_html  # altered-graph measured readout
    assert "0.57341" in quantum_html  # frozen reference sweep, altered t=3.0
    assert '"times":[0.5,1.0,1.5,2.0,3.0]' in quantum_html.replace(" ", "")
    assert "planned · blind panel test" in quantum_html
    assert 'href="#c008"' in quantum_html
    assert 'href="https://qollab.xyz/u/papa/kytos"' in quantum_html
    render_src = (FRONTEND / "observatory" / "render.py").read_text()
    assert "_expm" not in render_src
    assert "_qollab_walk_probs" not in render_src
    assert "reference_sweep" in render_src
    sitemap = (dist / "sitemap.xml").read_text(encoding="utf-8")
    assert "/quantum/" in sitemap
    assert "hk-stability" in html or "housekeeping_shift" in html
    # Holo screenshot ships compressed when Pillow is present (raw ~410KB;
    # the Trust panel shows it as a small thumbnail) — never a 400KB asset.
    if importlib.util.find_spec("PIL") is not None:
        holo_out = dist / "runs" / "k001-mean-shift-baseline" / "holo_screenshot.png"
        assert holo_out.is_file()
        assert holo_out.stat().st_size < 250_000

    assert (dist / "static" / "style.css").is_file()
    assert (dist / "static" / "favicon.svg").is_file()
    assert (dist / "static" / "og-image.png").is_file()
    assert (dist / "robots.txt").is_file()
    assert (dist / "sitemap.xml").is_file()
    assert "Sitemap: https://kytos.example/sitemap.xml" in (dist / "robots.txt").read_text()
    assert "/about/" in (dist / "sitemap.xml").read_text()
    assert "/runs/k001-mean-shift-baseline/" in (dist / "sitemap.xml").read_text()
