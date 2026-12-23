"""Build hook for the prompt pages.

docs/assets/prompts/prompts.json lists every snapshot. Each one names its raw
files (with a sha256 each) and files every section of them under model
instructions, harness instructions (one group per harness, so stacked
harnesses such as claude.ai plus a Project stay apart), memory instructions
or user instructions. A section points into the files by line ranges:

    {"name": "<user_memory>", "ranges": [{"file": "system", "lines": [451, 868]}]}

Lines are 1-based and inclusive. A section may have several ranges, in one
file or across files, when its pieces are scattered. At build time this hook
fills these placeholders:

    <!-- PROMPTS agent="Claude" -->   that agent's snapshots, grouped by model
                                     (##) and version (###), one closed block
                                     per date, one closed block per section
    <!-- PROMPTS-MANIFEST -->         every file in the manifest

It warns when a file's checksum no longer matches (so line ranges may be
off), and when a line is covered by no range or by two. Standard library only.
"""

import collections
import datetime
import hashlib
import json
import logging
import os
import re

log = logging.getLogger("mkdocs.hooks.prompt_hooks")

PROMPTS_DIR = os.path.join("assets", "prompts")
MANIFEST = "prompts.json"
AGENT_RE = re.compile(r'<!--\s*PROMPTS agent="([^"]+)"\s*-->')
MANIFEST_RE = re.compile(r"<!--\s*PROMPTS-MANIFEST\s*-->")
ROLE_WORD = {"system": "System prompt", "append": "Append file", "env": "Environment append",
             "original": "Original extract"}
GAP = "⋯"  # shown between the scattered pieces of one section

_cache = {}


def _load(config):
    if "data" not in _cache:
        path = os.path.join(config["docs_dir"], PROMPTS_DIR, MANIFEST)
        with open(path, encoding="utf-8") as f:
            _cache["data"] = json.load(f)
        _check(config, _cache["data"])
    return _cache["data"]


def on_config(config):
    _cache.clear()  # reload on every build, including serve rebuilds
    return config


def _read(config, rel, binary=False):
    path = os.path.join(config["docs_dir"], PROMPTS_DIR, rel)
    with open(path, "rb" if binary else "r", **({} if binary else {"encoding": "utf-8"})) as f:
        return f.read()


def _all_sections(entry):
    groups = [("Model", entry["model_instructions"]["sections"])]
    for h in entry.get("harness_instructions", []):
        groups.append((f"Harness · {h['name']}", h["sections"]))
    groups.append(("Memory", entry.get("memory_instructions", {}).get("sections", [])))
    groups.append(("User", entry.get("user_instructions", {}).get("sections", [])))
    return groups


def _check(config, data):
    for e in data["snapshots"]:
        for role, rel in e["files"].items():
            raw = _read(config, rel, binary=True)
            if hashlib.sha256(raw).hexdigest() != e["sha256"].get(role):
                log.warning("prompts.json: %s %s changed since its line ranges were set (sha256 differs)", e["id"], rel)
        used = {}
        for _, secs in _all_sections(e):
            for s in secs:
                for r in s["ranges"]:
                    a, b = r["lines"]
                    used.setdefault(r["file"], []).extend(range(a, b + 1))
        for role, rel in e["files"].items():
            if role == "original":
                continue
            n = len(_read(config, rel).split("\n"))
            got = used.get(role, [])
            missing = sorted(set(range(1, n + 1)) - set(got))
            twice = sorted(x for x, c in collections.Counter(got).items() if c > 1)
            if missing:
                log.warning("prompts.json: %s %s lines not in any section: %s", e["id"], role, _spans(missing))
            if twice:
                log.warning("prompts.json: %s %s lines in two sections: %s", e["id"], role, _spans(twice))


def _spans(nums):
    out, start, prev = [], None, None
    for x in nums:
        if start is None:
            start = prev = x
        elif x == prev + 1:
            prev = x
        else:
            out.append(f"{start}-{prev}")
            start = prev = x
    if start is not None:
        out.append(f"{start}-{prev}")
    return ", ".join(out)


# ---------- rendering ----------

def _esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _esc_title(t):
    return re.sub(r"([\\`*_\[\]])", r"\\\1", _esc(t).replace('"', "&quot;"))


def _indent(text, n):
    pad = " " * n
    return "\n".join(pad + ln if ln.strip() else "" for ln in text.split("\n"))


def _section_text(config, entry, sec, cache):
    parts = []
    for r in sec["ranges"]:
        role = r["file"]
        if role not in cache:
            cache[role] = _read(config, entry["files"][role]).split("\n")
        a, b = r["lines"]
        parts.append("\n".join(cache[role][a - 1:b]))
    return f"\n{GAP}\n".join(parts)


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


def _link(rel, page_dir):
    return os.path.relpath(os.path.join(PROMPTS_DIR, rel), page_dir).replace(os.sep, "/")


def _file_line(config, role, rel, page_dir):
    raw = _read(config, rel, binary=True)
    word = ROLE_WORD.get(role, role)
    return (f"- **{word}:** [{os.path.basename(rel)}]({_link(rel, page_dir)}), {len(raw)} bytes, "
            f"sha256 `{hashlib.sha256(raw).hexdigest()}`")


def render_agent(agent, config, page_dir):
    entries = [e for e in _load(config)["snapshots"] if e["agent"] == agent]
    models = []
    for e in entries:
        if e["model"] not in models:
            models.append(e["model"])
    out = []
    for model in models:
        out.append(f"## {model}\n")
        mine = [e for e in entries if e["model"] == model]
        for version in sorted({e["version"] for e in mine}, key=_version_key, reverse=True):
            if version:
                out.append(f"### {version}\n")
            for e in sorted((x for x in mine if x["version"] == version), key=lambda x: x["date"], reverse=True):
                out.append(_render_snapshot(e, config, page_dir))
    return "\n".join(out)


def _render_snapshot(e, config, page_dir):
    meta = []
    if e.get("taken"):
        meta.append(f"- **Taken:** {_esc(e['taken'])}")
    if e.get("context"):
        meta.append(f"- **Context:** {_esc(e['context'])}")
    harnesses = [h["name"] for h in e.get("harness_instructions", [])]
    if harnesses:
        meta.append("- **Harness:** " + ", ".join(harnesses))
    meta += [_file_line(config, role, rel, page_dir) for role, rel in e["files"].items()]
    out = [f'??? info "{_esc_title(_label(e))}"\n', _indent("\n".join(meta), 4) + "\n"]
    cache = {}
    for group, secs in _all_sections(e):
        width = max(2, len(str(len(secs) - 1)))
        for i, s in enumerate(secs):
            body = _section_text(config, e, s, cache)
            out.append(_block(f"{group} {i:0{width}d}. {s['name']}", body, e.get("format", "text")))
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
                line = _file_line(config, "reference", r["file"], page_dir).replace("**reference:**", "**Reference:**")
                out.append(line + f" ({_esc(r.get('taken', ''))}). {_esc(r.get('context', ''))}")
    return "\n".join(out) + "\n"


def on_page_markdown(markdown, page, config, files):
    if "PROMPTS" not in markdown:
        return markdown
    page_dir = os.path.dirname(page.file.src_path)
    markdown = AGENT_RE.sub(lambda m: render_agent(m.group(1), config, page_dir), markdown)
    return MANIFEST_RE.sub(lambda m: render_manifest(config, page_dir), markdown)
