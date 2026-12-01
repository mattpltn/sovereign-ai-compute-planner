"""Guards for the documentation site (docs/build_site.py). The full freshness check, which runs the engine for the
assumptions register, is `python docs/build_site.py --check` (CI). These tests are the quick ones."""
import importlib.util
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def _site():
    spec = importlib.util.spec_from_file_location("build_site", ROOT / "docs" / "build_site.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_every_default_is_assigned_to_exactly_one_step():
    m = _site()
    d = m.load_defaults()
    keys = [k for k, _ in m.flat_defaults(d)]
    steps = yaml.safe_load((ROOT / "docs" / "steps.yaml").read_text())["steps"]
    assigned = [k for st in steps for k in st["defaults"]]
    assert sorted(assigned) == sorted(set(assigned)), "a default is listed in two steps"
    assert not set(keys) - set(assigned), f"defaults without a step: {sorted(set(keys) - set(assigned))}"
    assert not set(assigned) - set(keys), f"steps name defaults that do not exist: {sorted(set(assigned) - set(keys))}"


def test_step_code_and_test_references_exist():
    assert _site().check_references() == []


def test_every_methodology_section_reaches_a_page():
    m = _site()
    sec = m.split_sections()
    steps = yaml.safe_load((ROOT / "docs" / "steps.yaml").read_text())["steps"]
    used = {s for st in steps for s in st["sections"]} | {"pre", "summary", "1", "2", "9", "13", "14", "15", "16", "17", "annex-a", "annex-b"}
    assert not set(sec) - used, f"method sections that no page carries: {sorted(set(sec) - used)}"


def test_worked_tables_render_with_numbers():
    m = _site()
    x = m.context()
    for name, fn in m.WORKED.items():
        text = fn(x)
        assert len(text) > 100, name
        assert not re.search(r"\bnan\b|\binf\b", text, re.I), f"{name} shows nan or inf"
    # The frozen example must reproduce a sane ranking: four options, all positive.
    pv = x["tot"]["pv"]
    assert set(pv) == set(m.OPTIONS) and all(v > 0 for v in pv.values())


def test_decisions_state_their_status_and_evidence():
    for f in sorted((ROOT / "docs" / "decisions").glob("*.md")):
        t = f.read_text()
        assert re.search(r"\*\*Status:\*\*", t), f.name
        assert "## Decision" in t or "**Status:** open" in t, f.name


def test_footer_link_leaves_the_app_iframe():
    """The exported app runs at /app_<id>/ and its service worker answers every path below it with the app. A link
    to docs/ resolved there and showed 'An internal server error occurred' (v0.11.2); ../docs/ reaches /docs/."""
    src = (ROOT / "app.py").read_text()
    assert 'href="../docs/"' in src
    assert 'href="docs/"' not in src


def test_offline_copy_builds_and_needs_no_network(tmp_path):
    import subprocess
    import sys
    import zipfile

    import pytest
    pytest.importorskip("material")
    subprocess.run([sys.executable, str(ROOT / "docs" / "build_offline.py"), str(tmp_path)], check=True, cwd=ROOT)
    z = zipfile.ZipFile(tmp_path / "sovereign-ai-compute-planner-docs.zip")
    names = z.namelist()
    root = "sovereign-ai-compute-planner-docs/"
    assert root + "index.html" in names and root + "READ-ME.txt" in names
    assert root + "assets/javascripts/iframe-worker-shim.js" in names
    for n in names:
        if n.endswith(".html"):
            html = z.read(n).decode()
            assert "unpkg.com" not in html and "fonts.googleapis" not in html, n


def test_footer_offers_the_offline_download():
    src = (ROOT / "app.py").read_text()
    assert "../docs/sovereign-ai-compute-planner-docs.zip" in src


def test_scenario_file_labels_its_schema_v0115():
    """The saved file said "version": "0.9" while the app was v0.11.x. It now names the file layout and the app apart."""
    src = (ROOT / "app.py").read_text()
    assert '"schema_version": SCENARIO_SCHEMA' in src and '"app_version": APP_VERSION' in src
    assert '"version": "0.9"' not in src
    assert 'f"v{APP_VERSION} draft' in src


def test_compute_gain_table_has_a_40_percent_row_v0117():
    """Epoch's ML-GPU price-performance trend is about 40% a year, above the 25% default: the table shows it."""
    from engine import load_catalogue, load_defaults
    src = (ROOT / "engine" / "options.py").read_text()
    assert "0.40" in src and "compute_gain" in src
    import yaml
    ids = {s["id"] for s in yaml.safe_load((ROOT / "data" / "catalogue" / "sources.yaml").read_text())} \
        if not isinstance(yaml.safe_load((ROOT / "data" / "catalogue" / "sources.yaml").read_text()), dict) else \
        {s["id"] for s in yaml.safe_load((ROOT / "data" / "catalogue" / "sources.yaml").read_text())["sources"]}
    assert {"S133", "S134", "S135", "S136", "S137", "S138"} <= ids
