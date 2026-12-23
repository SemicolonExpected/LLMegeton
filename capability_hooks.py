"""Build hook for the capabilities timeline.

docs/capabilities/timeline.json lists which company let ordinary users do
what, and when, with a source for every date. This hook replaces
<!-- CAPABILITY-TIMELINE --> with the chart (drawn in the browser by
docs/javascripts/capability-timeline.js from the same data) and a plain list
grouped by capability, so the page still reads without scripts.
"""
import datetime
import html
import json
import os
import re

PLACEHOLDER = re.compile(r"<!--\s*CAPABILITY-TIMELINE\s*-->")


def _day(iso):
    return datetime.date.fromisoformat(iso).strftime("%-d %b %Y")


def render(docs_dir):
    with open(os.path.join(docs_dir, "capabilities", "timeline.json"), encoding="utf-8") as f:
        data = json.load(f)
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    out = ['<div class="cap-timeline" aria-hidden="true"></div>', "",
           f'<script type="application/json" class="cap-timeline-data">{blob}</script>', ""]
    for lane in data["lanes"]:
        events = sorted((e for e in data["events"] if e["lane"] == lane), key=lambda e: e["date"])
        out.append(f"**{lane}**\n")
        for e in events:
            out.append(f"- {_day(e['date'])} · {e['company']}: {html.escape(e['detail'], quote=False)} "
                       f"([{e['source_name']}]({e['source']}))")
        out.append("")
    return "\n".join(out)


def on_page_markdown(markdown, page, config, files):
    if not PLACEHOLDER.search(markdown):
        return markdown
    return PLACEHOLDER.sub(lambda m: render(config["docs_dir"]), markdown)
