#!/usr/bin/env python3
"""Render the Mysa Mail status docs to a static HTML site for GitHub Pages.

Reads a small allow-list of public-safe markdown files at the repo root and
emits a tiny navigable static site under ``_site/``. Intentionally minimal —
no JS, no tracking, no external assets except a single CSS file.

Allow-listing (vs. globbing) is deliberate: it makes it impossible to
accidentally publish a doc containing secrets just by adding a new ``.md``
file at the root.

Usage::

    python scripts/build_status_site.py
"""

from __future__ import annotations

import html
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

try:
    import markdown
except ImportError:
    print(
        "ERROR: 'markdown' package is not installed. Run: pip install markdown",
        file=sys.stderr,
    )
    sys.exit(1)


# ── Configuration ───────────────────────────────────────────────────────


REPO_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = REPO_ROOT / "_site"

# Explicit allow-list. Order = nav order.
PAGES: tuple[tuple[str, str, str], ...] = (
    # (slug, source file, nav label)
    ("index",           "PROJECT_STATUS.md",              "Project Status"),
    ("goals",           "BUILD_GOALS.md",                 "Build Goals (Wiggum Loop)"),
    ("gate",            "GATE_CRITERIA.md",               "Gate Criteria (Adversarial)"),
    ("verdict",         "GATE_VERDICT.md",                 "Gate Verdict (P1/P2/P7) — R2"),
    ("verdict-r3",      "GATE_VERDICT_R3.md",              "Gate Verdict — R3 close-out"),
    ("phases",          "HONKER_ARCHITECTURE_IMPL.md",    "Phase Tracker (IMPL)"),
    ("adr",             "HONKER_ARCHITECTURE_ADR.md",     "Honker ADR (002)"),
    ("adr-003",         "HONKER_ARCHITECTURE_ADR_003_APPLESCRIPT_BRIDGE.md", "ADR-003 AppleScript Bridge (Draft)"),
    ("security",        "SECURITY_BASELINE.md",            "Security Baseline"),
    ("multi-mailbox",   "MYSA_MULTI_MAILBOX_UX_ADR.md",   "Multi-Mailbox UX ADR"),
    ("triage",          "UNCOMMITTED_WORK_TRIAGE.md",     "Uncommitted Work Triage"),
    ("requirements",    "requirements.md",                "Requirements"),
    ("readme",          "README.md",                      "README"),
    ("changelog",       "CHANGELOG.md",                   "Changelog"),
)

MARKDOWN_EXTENSIONS = [
    "extra",         # tables, fenced code, etc.
    "toc",           # table-of-contents anchors
    "sane_lists",    # well-behaved list parsing
    "codehilite",    # syntax highlighting hooks
    "admonition",
]


# ── Templating ──────────────────────────────────────────────────────────


PAGE_CSS = """
:root {
  --bg: #fafaf7;
  --bg-card: #ffffff;
  --fg: #1a1a1a;
  --fg-muted: #6a6a6a;
  --accent: #2d6a4f;
  --accent-light: #b7e4c7;
  --border: #e5e5e0;
  --code-bg: #f4f4ee;
  --link: #1d4d40;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #1a1a1a;
    --bg-card: #242424;
    --fg: #f0f0e8;
    --fg-muted: #a0a0a0;
    --accent: #74c69d;
    --accent-light: #2d6a4f;
    --border: #3a3a3a;
    --code-bg: #2a2a2a;
    --link: #95d5b2;
  }
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  background: var(--bg);
  color: var(--fg);
  line-height: 1.6;
}
header {
  background: var(--bg-card);
  border-bottom: 1px solid var(--border);
  padding: 1rem 2rem;
  position: sticky;
  top: 0;
  z-index: 10;
}
header h1 {
  margin: 0 0 .5rem 0;
  font-size: 1.2rem;
  color: var(--accent);
}
nav { display: flex; flex-wrap: wrap; gap: .5rem 1rem; font-size: .9rem; }
nav a {
  color: var(--link);
  text-decoration: none;
  padding: .25rem .5rem;
  border-radius: .25rem;
}
nav a:hover, nav a[aria-current="page"] {
  background: var(--accent-light);
}
main {
  max-width: 960px;
  margin: 2rem auto;
  padding: 0 1.5rem 4rem;
}
article { background: var(--bg-card); padding: 2rem 2.5rem; border-radius: .5rem; border: 1px solid var(--border); }
article h1, article h2, article h3 { color: var(--accent); }
article h1 { border-bottom: 2px solid var(--accent-light); padding-bottom: .5rem; }
article h2 { margin-top: 2rem; }
article a { color: var(--link); }
article table { width: 100%; border-collapse: collapse; margin: 1rem 0; }
article th, article td {
  border: 1px solid var(--border);
  padding: .5rem .75rem;
  text-align: left;
  vertical-align: top;
}
article th { background: var(--bg); }
article code {
  background: var(--code-bg);
  padding: .1rem .35rem;
  border-radius: .25rem;
  font-size: .9em;
}
article pre {
  background: var(--code-bg);
  padding: 1rem;
  border-radius: .5rem;
  overflow-x: auto;
}
article pre code { padding: 0; background: transparent; }
article blockquote {
  border-left: 4px solid var(--accent);
  padding-left: 1rem;
  margin-left: 0;
  color: var(--fg-muted);
}
footer {
  text-align: center;
  color: var(--fg-muted);
  font-size: .85rem;
  padding: 2rem 1rem;
  border-top: 1px solid var(--border);
}
.banner {
  background: var(--accent-light);
  color: var(--accent);
  padding: .75rem 1rem;
  border-radius: .25rem;
  margin-bottom: 1rem;
  font-size: .9rem;
}
"""


def render_html(*, title: str, body_html: str, nav_html: str, build_meta: str) -> str:
    """Wrap the rendered markdown in our minimal HTML shell."""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)} — Mysa Mail</title>
  <meta name="robots" content="noindex,nofollow">
  <style>{PAGE_CSS}</style>
</head>
<body>
  <header>
    <h1>🌿 Mysa Mail — Status Dashboard</h1>
    <nav>{nav_html}</nav>
  </header>
  <main>
    <div class="banner">
      📌 <strong>Build status:</strong> generated from <code>main</code> branch · {html.escape(build_meta)}
    </div>
    <article>{body_html}</article>
  </main>
  <footer>
    Auto-generated by <code>scripts/build_status_site.py</code> via GitHub Actions.
    Source: <a href="https://github.com/t-granlund/mysa-mail">t-granlund/mysa-mail</a> (private).
  </footer>
</body>
</html>
"""


def build_nav(current_slug: str) -> str:
    """Build the navigation HTML with the current page marked."""
    parts = []
    for slug, source, label in PAGES:
        if not (REPO_ROOT / source).is_file():
            continue
        current = ' aria-current="page"' if slug == current_slug else ""
        href = "index.html" if slug == "index" else f"{slug}.html"
        parts.append(
            f'<a href="{href}"{current}>{html.escape(label)}</a>'
        )
    return "".join(parts)


def render_page(slug: str, source: str, label: str, build_meta: str) -> None:
    """Render a single markdown page → HTML in OUTPUT_DIR."""
    src_path = REPO_ROOT / source
    if not src_path.is_file():
        print(f"  ⊘ skip (missing): {source}")
        return

    md_text = src_path.read_text(encoding="utf-8")
    body_html = markdown.markdown(md_text, extensions=MARKDOWN_EXTENSIONS)

    nav_html = build_nav(current_slug=slug)
    page_html = render_html(
        title=label,
        body_html=body_html,
        nav_html=nav_html,
        build_meta=build_meta,
    )

    out_name = "index.html" if slug == "index" else f"{slug}.html"
    out_path = OUTPUT_DIR / out_name
    out_path.write_text(page_html, encoding="utf-8")
    print(f"  ✓ {source}  →  {out_name}  ({len(page_html):,} bytes)")


def main() -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # The build-meta line shows on every page. Useful for "is this stale?"
    sha = os.environ.get("GITHUB_SHA", "local")[:7]
    when = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    build_meta = f"commit {sha} · built {when}"

    print(f"Building status site → {OUTPUT_DIR}")
    rendered = 0
    for slug, source, label in PAGES:
        if (REPO_ROOT / source).is_file():
            render_page(slug, source, label, build_meta)
            rendered += 1
        else:
            print(f"  ⊘ skip (missing): {source}")

    # Ship a .nojekyll so GitHub Pages doesn't try to Jekyll-process us
    (OUTPUT_DIR / ".nojekyll").write_text("", encoding="utf-8")

    if rendered == 0:
        print("ERROR: No allow-listed pages were found. Refusing to publish empty site.")
        return 1

    print(f"\n✅ Rendered {rendered} page(s) to {OUTPUT_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
