"""Build the offline copy of the documentation and zip it: site/docs/sovereign-ai-compute-planner-docs.zip.

    python docs/build_offline.py [output_dir]      # default: site/docs (the online site must be built there first)

The copy uses mkdocs-offline.yml (file-friendly links, search index embedded), so index.html opens straight from a
folder or a USB stick. The zip holds one folder with the site and a short README stating the version and date.
"""
from __future__ import annotations

import datetime
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "sovereign-ai-compute-planner-docs"


def version() -> str:
    m = re.search(r"(?m)^## \[(\d+\.\d+\.\d+)\]", (ROOT / "CHANGELOG.md").read_text())
    return m.group(1) if m else "unknown"


def main() -> int:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "site" / "docs"
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        site = Path(tmp) / NAME
        env = dict(os.environ, NO_MKDOCS_2_WARNING="1")
        subprocess.run([sys.executable, "-m", "mkdocs", "build", "-q", "-f", str(ROOT / "mkdocs-offline.yml"), "-d", str(site)],
                       check=True, cwd=ROOT, env=env)
        # Search on file:// pages needs the iframe-worker shim, which Material loads from unpkg.com. Use the vendored copy.
        shim = site / "assets" / "javascripts" / "iframe-worker-shim.js"
        shutil.copy(ROOT / "docs" / "vendor" / "iframe-worker-shim.js", shim)
        for page in site.rglob("*.html"):
            rel = os.path.relpath(shim, page.parent).replace(os.sep, "/")
            text = page.read_text()
            page.write_text(text.replace("https://unpkg.com/iframe-worker/shim", rel))
        leftovers = [p.name for p in site.rglob("*.html") if "unpkg.com" in p.read_text() or "fonts.googleapis" in p.read_text()]
        if leftovers:
            raise SystemExit(f"offline copy still reaches the network from: {leftovers[:5]}")
        (site / "READ-ME.txt").write_text(
            f"Sovereign AI Compute Planner, documentation (offline copy)\n"
            f"Version {version()} draft, built {datetime.date.today().isoformat()}.\n\n"
            "Open index.html in a web browser. Nothing needs to be installed or connected.\n"
            "The online version, which may be newer, is at the /docs/ page next to the app.\n"
            "assumptions.csv is the assumptions register as a spreadsheet.\n"
            "Planning-grade estimates: not an engineering design or a procurement specification.\n")
        target = out / f"{NAME}.zip"
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(site.rglob("*")):
                if f.is_file():
                    z.write(f, f.relative_to(site.parent).as_posix())
    print(f"wrote {target} ({target.stat().st_size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
