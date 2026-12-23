"""Build hook for the prompt pages.

docs/assets/prompts/prompts.json lists every snapshot. Each one names its raw
files (with a sha256 each) and files every section of them under model
instructions, harness instructions (one group per harness, so stacked
harnesses such as claude.ai plus a Project stay apart), memory instructions
or user instructions. A section points into the files by line ranges:

    {"name": "<user_memory>", "hash": "...",
     "ranges": [{"file": "system", "lines": [451, 868]}]}

Lines are 1-based and inclusive. A section may have several ranges, in one
file or across files, when its pieces are scattered. At build time this hook
fills these placeholders:

    <!-- PROMPTS agent="Claude" -->   that agent's snapshots, grouped by model
                                     (##) and version (###), one closed block
                                     per date, one closed block per section
    <!-- PROMPTS-MANIFEST -->         every file in the manifest

Sections are compared by the sha256 of their text (see prompt_manifest.py).
Within an agent, a section whose hash first appeared in an earlier-dated
snapshot is shown in full there and as "same as <snapshot>" everywhere else.
The build also writes assets/prompts/sections.json to the site: every
section's key, group, harness, ranges, hash and canonical snapshot, for the
diff page. The key is the section name alone, so sections pair across
harnesses and dates: every snapshot's environment section is named "env".

It warns about anything scripts/check_prompts.py would reject (checksums,
gaps, overlaps, missing files, stale section hashes). Standard library only.
"""

import datetime
import hashlib
import json
import logging
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prompt_manifest as pm  # noqa: E402

log = logging.getLogger("mkdocs.hooks.prompt_hooks")

PROMPTS_DIR = pm.PROMPTS_DIR
AGENT_RE = re.compile(r'<!--\s*PROMPTS agent="([^"]+)"\s*-->')
MANIFEST_RE = re.compile(r"<!--\s*PROMPTS-MANIFEST\s*-->")
ROLE_WORD = {"system": "System prompt", "append": "Append file", "env": "Environment append",
             "original": "Original extract", "reference": "Reference"}
GAP = "⋯"  # shown between the scattered pieces of one section

_cache = {}


def on_config(config):
    _cache.clear()  # reload on every build, including serve rebuilds
    return config


def _load(config):
    if "data" not in _cache:
        data = pm.load(config["docs_dir"])
        for msg in pm.problems(config["docs_dir"], data):
            log.warning("prompts.json: %s", msg)
        _cache["data"] = data
        _cache["by_id"] = {e["id"]: e for e in data["snapshots"]}
        _cache["canon"], _cache["index"] = _canonical(config, data)
    return _cache["data"]


def _canonical(config, data):
    """(agent, hash) -> earliest snapshot id; plus a flat index of every section."""
    canon, index = {}, []
    order = sorted(enumerate(data["snapshots"]), key=lambda t: (t[1]["date"], t[0]))
    for _, e in order:
        lines = pm.Lines(config["docs_dir"], e)
        for label, harness, secs in pm.groups(e):
            for s in secs:
                h = s.get("hash") or pm.section_hash(lines, s)
                key = (e["agent"], h)
                canon.setdefault(key, e["id"])
                # "key" pairs sections across snapshots for comparison; it is the section
                # name alone, so env from any harness pairs with env from any other
                index.append({"snapshot": e["id"], "agent": e["agent"], "key": s["name"],
                              "group": label.split(" ·")[0].lower(),
                              "harness": harness, "name": s["name"], "ranges": s["ranges"], "hash": h,
                              "canonical": canon[key]})
    return canon, index


def on_post_build(config):
    _load(config)
    out = os.path.join(config["site_dir"], PROMPTS_DIR, "sections.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        snaps = [{"id": e["id"], "agent": e["agent"], "model": e["model"], "version": e["version"],
                  "date": e["date"], "label": " ".join(x for x in (e["model"], e["version"]) if x) + " · " + _label(e),
                  "harness": pm.harness_label(_main_harness(e)) if _main_harness(e) else None,
                  "files": e["files"]} for e in _cache["data"]["snapshots"]]
        json.dump({"snapshots": snaps, "sections": _cache["index"]}, f, ensure_ascii=False, indent=1)


# ---------- rendering ----------

def _esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _esc_title(t):
    return re.sub(r"([\\`*_\[\]])", r"\\\1", _esc(t).replace('"', "&quot;"))


def _indent(text, n):
    pad = " " * n
    return "\n".join(pad + ln if ln.strip() else "" for ln in text.split("\n"))


def _block(title, body, fmt, n=4):
    head = f'{" " * n}??? info "{_esc_title(title)}"\n'
    if fmt == "markdown":
        lines = body.split("\n")
        if lines and lines[0].startswith("## "):
            lines = lines[1:]  # the heading is the block's title
        shifted = "\n".join("#" + ln if ln.startswith("#") else ln for ln in lines)
        return head + "\n" + _indent(shifted.strip("\n"), n + 4) + "\n"
    runs = [len(m) for m in re.findall(r"`+", body)]
    fence = "`" * max(3, max(runs) + 1 if runs else 3)
    return head + "\n" + _indent(f"{fence}text\n{body}\n{fence}", n + 4) + "\n"


def _label(e):
    try:
        d = datetime.date.fromisoformat(e["date"]).strftime("%d %b %Y")
    except (ValueError, KeyError):
        d = e.get("date") or "Undated"
    return f'{d} ({e["note"]})' if e.get("note") else d


def _version_key(v):
    return tuple(int(p) if p.isdigit() else 0 for p in v.split(".")) if v else (0,)


def _read_bytes(config, rel):
    with open(pm.file_path(config["docs_dir"], rel), "rb") as f:
        return f.read()


def _file_line(config, role, rel, page_dir):
    raw = _read_bytes(config, rel)
    link = os.path.relpath(os.path.join(PROMPTS_DIR, rel), page_dir).replace(os.sep, "/")
    return (f"- **{ROLE_WORD.get(role, role)}:** [{os.path.basename(rel)}]({link}), {len(raw)} bytes, "
            f"sha256 `{hashlib.sha256(raw).hexdigest()}`")


def _main_harness(e):
    """The most specific harness of a snapshot: the last harness group it has."""
    names = [h["name"] for h in e.get("harness_instructions", [])]
    return names[-1] if names else None


def render_agent(agent, config, page_dir):
    """One list per agent. Where snapshots name a harness, one tab per harness
    (claude.ai chat, claude.ai Project, Claude Code on the web), since every
    model gets the same base prompt and the harness is what differs."""
    entries = [e for e in _load(config)["snapshots"] if e["agent"] == agent]
    newest = lambda es: sorted(es, key=lambda x: (x["date"], _version_key(x["version"])), reverse=True)
    harnesses = [h for h in pm.HARNESSES if any(_main_harness(e) == h for e in entries)]
    loose = [e for e in entries if _main_harness(e) is None]
    if not harnesses:
        return "\n".join(_render_snapshot(e, config, page_dir, with_model=True) for e in newest(entries))
    out = []
    for h in harnesses:
        mine = newest(e for e in entries if _main_harness(e) == h)
        body = "\n".join(_render_snapshot(e, config, page_dir, with_model=True) for e in mine)
        out.append(f'=== "{pm.harness_label(h)}"\n\n' + _indent(body, 4) + "\n")
    if loose:
        body = "\n".join(_render_snapshot(e, config, page_dir, with_model=True) for e in newest(loose))
        out.append('=== "No harness named"\n\n' + _indent(body, 4) + "\n")
    return "\n".join(out)


def _render_snapshot(e, config, page_dir, with_model=False):
    meta = []
    if e.get("taken"):
        meta.append(f"- **Taken:** {_esc(e['taken'])}")
    if e.get("context"):
        meta.append(f"- **Context:** {_esc(e['context'])}")
    harnesses = [pm.harness_label(h["name"]) for h in e.get("harness_instructions", [])]
    if harnesses:
        meta.append("- **Harness:** " + ", ".join(harnesses))
    meta += [_file_line(config, role, rel, page_dir) for role, rel in e["files"].items()]
    title = _label(e)
    if with_model:
        title = " ".join(x for x in (e["model"], e["version"]) if x) + " · " + title
    out = [f'??? info "{_esc_title(title)}"\n', _indent("\n".join(meta), 4) + "\n"]
    lines = pm.Lines(config["docs_dir"], e)
    for group, _, secs in pm.groups(e):
        width = max(2, len(str(len(secs) - 1)))
        for i, s in enumerate(secs):
            h = s.get("hash") or pm.section_hash(lines, s)
            first = _cache["canon"].get((e["agent"], h), e["id"])
            title = f"{group} {i:0{width}d}. {s['name']}"
            if first != e["id"]:
                c = _cache["by_id"][first]
                where = f"{c['model']} {c['version']}".strip() + f", {_label(c)}"
                note = f"Same text as in {_esc(where)}, where it is shown in full. Section sha256 `{h}`."
                out.append(f'    ??? info "{_esc_title(title + " · same as " + where)}"\n\n' + _indent(note, 8) + "\n")
            else:
                body = f"\n{GAP}\n".join(pm.section_parts(lines, s))
                out.append(_block(title, body, e.get("format", "text")))
    return "\n".join(out)


def render_manifest(config, page_dir):
    data = _load(config)
    out, last = [], None
    for e in sorted(data["snapshots"], key=lambda x: (x["agent"], x["model"], x["version"])):
        group = " ".join(x for x in (e["agent"], e["model"], e["version"]) if x)
        if group != last:
            out.append(f"\n## {group}\n")
            last = group
        for role, rel in e["files"].items():
            out.append(_file_line(config, role, rel, page_dir) + f" ({_label(e)})")
    refs = data.get("references", [])
    for name in dict.fromkeys(f"{r['agent']} {r['name']}" for r in refs):
        out.append(f"\n## {name}\n")
        for r in refs:
            if f"{r['agent']} {r['name']}" == name:
                out.append(_file_line(config, "reference", r["file"], page_dir)
                           + f" ({_esc(r.get('taken', ''))}). {_esc(r.get('context', ''))}")
    return "\n".join(out) + "\n"


def on_page_markdown(markdown, page, config, files):
    if "PROMPTS" not in markdown:
        return markdown
    page_dir = os.path.dirname(page.file.src_path)
    markdown = AGENT_RE.sub(lambda m: render_agent(m.group(1), config, page_dir), markdown)
    return MANIFEST_RE.sub(lambda m: render_manifest(config, page_dir), markdown)
