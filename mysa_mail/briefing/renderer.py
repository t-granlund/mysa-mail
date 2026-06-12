"""Static HTML renderer for typed briefings.

This is intentionally dependency-free. The Svelte `/today` PWA can be fancy;
this renderer's job is boring, durable HTML for iCloud/local export.
"""

from datetime import datetime
from html import escape

from mysa_mail.briefing.models import (
    Briefing,
    BriefingItem,
    BriefingPriority,
    BriefingSection,
)


class BriefingHtmlRenderer:
    """Render a ``Briefing`` as a standalone HTML document."""

    def render(self, briefing: Briefing) -> str:
        """Render a briefing to static HTML."""
        title = escape(briefing.title)
        generated = briefing.generated_at.strftime("%A, %B %-d, %Y at %-I:%M %p")
        sections = "\n".join(_render_section(section) for section in briefing.sections)
        warnings = _render_warnings(briefing)
        empty = _render_empty_state() if not briefing.sections else ""
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="color-scheme" content="light dark">
  <title>{title}</title>
  <style>{_css()}</style>
</head>
<body>
  <main class="shell">
    <header class="hero">
      <div class="slot">{escape(briefing.slot.value)}</div>
      <h1>{title}</h1>
      <p class="muted">Generated {escape(generated)} · {briefing.item_count} items</p>
    </header>
    {warnings}
    {empty}
    {sections}
    <footer>
      <p>Mysa Mail briefing · schema v{briefing.schema_version} · {escape(briefing.idempotency_key)}</p>
    </footer>
  </main>
</body>
</html>
"""


def render_briefing_html(briefing: Briefing) -> str:
    """Convenience wrapper for callers that do not need renderer state."""
    return BriefingHtmlRenderer().render(briefing)


def _render_section(section: BriefingSection) -> str:
    open_attr = "" if section.collapsed_by_default else " open"
    items = "\n".join(_render_item(item) for item in section.items)
    description = (
        f'<p class="section-description">{escape(section.description)}</p>'
        if section.description
        else ""
    )
    return f"""<section class="section priority-{_priority_class(section.highest_priority)}">
  <details{open_attr}>
    <summary>
      <span class="section-title">{escape(section.icon)} {escape(section.title)}</span>
      <span class="count">{section.count}</span>
    </summary>
    {description}
    <div class="items">
      {items or '<p class="muted">Nothing to report.</p>'}
    </div>
  </details>
</section>"""


def _render_item(item: BriefingItem) -> str:
    why = _paragraph("why", "Why it matters", item.why_it_matters)
    action = _paragraph("action", "Recommended action", item.recommended_action)
    source = _render_source(item)
    new_badge = '<span class="badge new">New</span>' if item.is_new else ""
    return f"""<article class="item priority-{item.priority.value}">
  <div class="item-heading">
    <span class="badge {item.priority.value}">{escape(item.priority.value)}</span>{new_badge}
    <h3>{escape(item.headline)}</h3>
  </div>
  {_paragraph('summary', None, item.summary)}
  {why}
  {action}
  {source}
</article>"""


def _paragraph(css_class: str, label: str | None, value: str | None) -> str:
    if not value:
        return ""
    prefix = f"<strong>{escape(label)}:</strong> " if label else ""
    return f'<p class="{css_class}">{prefix}{escape(value)}</p>'


def _render_source(item: BriefingItem) -> str:
    if item.source is None:
        return ""
    parts = [escape(item.source.name)]
    if item.source.published_at:
        parts.append(escape(_format_source_time(item.source.published_at)))
    label = " · ".join(parts)
    if item.source.url:
        return f'<p class="source"><a href="{escape(str(item.source.url))}">{label}</a></p>'
    return f'<p class="source">{label}</p>'


def _format_source_time(value: datetime) -> str:
    return value.strftime("%b %-d, %-I:%M %p")


def _render_warnings(briefing: Briefing) -> str:
    if not briefing.warnings:
        return ""
    items = "".join(
        f"<li><strong>{escape(w.source)}:</strong> {escape(w.message)}</li>"
        for w in briefing.warnings
    )
    return f"""<aside class="warnings" role="status">
  <h2>⚠️ Partial briefing</h2>
  <ul>{items}</ul>
</aside>"""


def _render_empty_state() -> str:
    return """<section class="empty">
  <h2>Nothing to report</h2>
  <p>Your briefing sources returned no sections. Either everything is quiet, or a collector has not been configured yet.</p>
</section>"""


def _priority_class(priority: BriefingPriority | None) -> str:
    return priority.value if priority else "none"


def _css() -> str:
    return """
:root {
  --paper: #f7f5ef;
  --card: #ffffff;
  --ink: #17201d;
  --muted: #66756f;
  --border: #d9ded7;
  --spruce: #1a3a32;
  --sage: #8fa89b;
  --red: #dc2626;
  --orange: #ea580c;
  --yellow: #ca8a04;
}
@media (prefers-color-scheme: dark) {
  :root {
    --paper: #0f1714;
    --card: #17201d;
    --ink: #f7f5ef;
    --muted: #aab7b1;
    --border: #2e4039;
  }
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  background: var(--paper);
  color: var(--ink);
  line-height: 1.55;
}
a { color: inherit; }
.shell { width: min(900px, calc(100% - 32px)); margin: 0 auto; padding: 32px 0 48px; }
.hero { text-align: center; padding: 28px 0; border-bottom: 1px solid var(--border); margin-bottom: 24px; }
.slot { display: inline-block; border-radius: 999px; background: var(--spruce); color: #fff; padding: 4px 12px; text-transform: uppercase; font-size: 0.78rem; font-weight: 800; letter-spacing: 0.08em; }
h1 { margin: 12px 0 4px; font-size: clamp(2rem, 6vw, 3.5rem); }
h2, h3, p { margin-top: 0; }
.muted, footer, .source { color: var(--muted); }
.section, .warnings, .empty { background: var(--card); border: 1px solid var(--border); border-radius: 18px; margin: 18px 0; overflow: hidden; }
summary { cursor: pointer; padding: 18px 20px; display: flex; justify-content: space-between; align-items: center; font-weight: 800; font-size: 1.1rem; }
summary::-webkit-details-marker { display: none; }
.count { color: var(--muted); border: 1px solid var(--border); border-radius: 999px; padding: 2px 9px; font-size: 0.85rem; }
.section-description { padding: 0 20px; color: var(--muted); }
.items { padding: 0 20px 20px; }
.item { border: 1px solid var(--border); border-left-width: 5px; border-radius: 14px; padding: 16px; margin-top: 12px; }
.item.priority-critical, .item.priority-high { border-left-color: var(--red); }
.item.priority-medium { border-left-color: var(--orange); }
.item.priority-low { border-left-color: var(--sage); }
.item-heading { display: flex; gap: 8px; align-items: baseline; flex-wrap: wrap; }
.item-heading h3 { margin: 0 0 8px; flex: 1 1 240px; }
.badge { display: inline-block; border-radius: 999px; padding: 2px 9px; font-size: 0.72rem; font-weight: 800; text-transform: uppercase; color: #fff; }
.badge.critical, .badge.high { background: var(--red); }
.badge.medium { background: var(--orange); }
.badge.low { background: var(--yellow); }
.badge.new { background: var(--spruce); }
.why, .action { background: color-mix(in srgb, var(--sage) 18%, transparent); border-radius: 10px; padding: 10px 12px; }
.source { font-size: 0.86rem; margin-bottom: 0; }
.warnings { padding: 18px 20px; border-left: 5px solid var(--orange); }
.empty { padding: 24px; text-align: center; }
footer { text-align: center; font-size: 0.82rem; margin-top: 28px; }
@media (max-width: 640px) { .shell { width: min(100% - 20px, 900px); padding-top: 16px; } summary { padding: 16px; } .items { padding: 0 14px 16px; } }
""".strip()
