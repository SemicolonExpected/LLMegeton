"""Build hook for the capabilities timelines.

docs/capabilities/timeline.json lists which company let users of its
consumer app use each feature with its agent, and when, with a source for
every date. In a page:

    <!-- CAPABILITY-KEY -->                 the company colour key, and the data
    <!-- CAPABILITY lane="Memory" -->       that capability's timeline row, drawn
                                            in the browser by
                                            docs/javascripts/capability-timeline.js,
                                            then its dated list, folded

The page itself holds each capability's heading and any notes under it.
"""
import datetime
import html
import json
import os
import re

KEY = re.compile(r"<!--\s*CAPABILITY-KEY\s*-->")
LANE = re.compile(r'<!--\s*CAPABILITY lane="([^"]+)"\s*-->')


def _day(iso):
    return datetime.date.fromisoformat(iso).strftime("%-d %b %Y")


def _load(docs_dir):
    with open(os.path.join(docs_dir, "capabilities", "timeline.json"), encoding="utf-8") as f:
        return json.load(f)


def _lane(data, lane):
    events = sorted((e for e in data["events"] if e["lane"] == lane), key=lambda e: e["date"])
    if not events:
        raise ValueError(f"timeline.json has no events for lane {lane!r}")
    out = [f'<div class="cap-timeline" data-lane="{html.escape(lane)}" aria-hidden="true"></div>', "",
           '??? info "Dates"', ""]
    for e in events:
        out.append(f"    - {_day(e['date'])} · {e['company']}: {html.escape(e['detail'], quote=False)} "
                   f"([{e['source_name']}]({e['source']}))")
    return "\n".join(out) + "\n"


def on_page_markdown(markdown, page, config, files):
    if not (KEY.search(markdown) or LANE.search(markdown)):
        return markdown
    data = _load(config["docs_dir"])
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    markdown = KEY.sub(lambda m: '<div class="cap-key"></div>\n\n'
                       f'<script type="application/json" class="cap-timeline-data">{blob}</script>\n', markdown)
    return LANE.sub(lambda m: _lane(data, m.group(1)), markdown)
