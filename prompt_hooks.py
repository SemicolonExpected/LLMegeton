"""Build hook for the prompt pages.

docs/assets/prompts/prompts.csv lists every raw prompt file, one row per
file (agent, model, version, date, note, role, file, format, taken, context).
Adding a snapshot means adding its files under docs/assets/prompts/ and a
row per file to the CSV. At build time this hook fills these placeholders:

    <!-- PROMPTS agent="Claude" -->   every snapshot of that agent, grouped by
                                     model (##) and version (###), one closed
                                     block per date, one closed block per
                                     prompt section inside it
    <!-- PROMPTS-MANIFEST -->         a list of every file in the CSV

Roles: system and append are split into sections; env is shown as its own
block (and its text is left out of the system sections); original is linked
only; reference is listed in the manifest only. Format text shows sections as
code, markdown renders them. Standard library only.
"""

import csv
import datetime
import hashlib
import os
import re

PROMPTS_DIR = os.path.join("assets", "prompts")
CSV_NAME = "prompts.csv"
AGENT_RE = re.compile(r'<!--\s*PROMPTS agent="([^"]+)"\s*-->')
MANIFEST_RE = re.compile(r"<!--\s*PROMPTS-MANIFEST\s*-->")
EXPAND = {"claude_behavior", "agentic_behavior"}
ROLE_WORD = {"system": "System prompt", "append": "Append file",
             "env": "Environment block", "original": "Original extract",
             "reference": "Reference file"}


# ---------- splitting ----------

def _find_close(lines, i, end, name):
    close = f"</{name}>"
    if lines[i].rstrip().endswith(close):
        return i
    depth = 1
    for j in range(i + 1, end):
        if lines[j].startswith(f"<{name}>"):
            depth += 1
        if lines[j].rstrip().endswith(close):
            depth -= 1
            if depth == 0:
                return j
    return None


def _open_tag(lines, i, end):
    m = re.match(r"^<([a-z][a-z0-9_]*)>", lines[i]) or re.search(r"<([a-z][a-z0-9_]*)>\s*$", lines[i])
    if not m:
        return None
    j = _find_close(lines, i, end, m.group(1))
    return None if j is None else (m.group(1), j)


def _title_untagged(lines, a, b):
    for k in range(a, b):
        s = lines[k].strip()
        if s.startswith("#"):
            return s
        if s:
            words = s.split()
            short = " ".join(words[:7])
            if len(words) > 7 or len(short) > 60:
                short = short[:60].rstrip() + "…"
            return f"(no tag) {short}"
    return "(blank)"


def _split_untagged(lines, a, b):
    out, start, fence = [], a, False
    for k in range(a, b):
        if lines[k].startswith("```"):
            fence = not fence
        if not fence and lines[k].startswith("# ") and k != start:
            out.append((start, k))
            start = k
    out.append((start, b))
    return out


def _parse(lines, start, end):
    secs, i, text_start = [], start, start

    def flush(upto):
        if upto <= text_start:
            return
        if all(not lines[k].strip() for k in range(text_start, upto)) and secs:
            secs[-1]["b"] = upto
            return
        for a, b in _split_untagged(lines, text_start, upto):
            secs.append({"title": _title_untagged(lines, a, b), "tag": None, "a": a, "b": b})

    while i < end:
        hit = _open_tag(lines, i, end)
        if not hit:
            i += 1
            continue
        name, j = hit
        flush(i)
        inner = _parse(lines, i + 1, j) if name in EXPAND and j > i else []
        if inner:
            inner[0]["a"] = i
            inner[0]["title"] = f"<{name}>" if inner[0]["tag"] is None else f"<{name}>: {inner[0]['title']}"
            inner[-1]["b"] = j + 1
            secs.extend(inner)
        else:
            secs.append({"title": f"<{name}>", "tag": name, "a": i, "b": j + 1})
        i = j + 1
        text_start = i
    flush(end)
    merged = []
    for s in secs:
        if merged and all(not lines[k].strip() for k in range(s["a"], s["b"])):
            merged[-1]["b"] = s["b"]
        else:
            merged.append(s)
    if merged and merged[0]["a"] > start:
        merged[0]["a"] = start
    return merged


def split_text(text):
    """[(title, body)] by top-level tag; joined in order they give the text back."""
    lines = text.split("\n")
    return [(s["title"], "\n".join(lines[s["a"]:s["b"]])) for s in _parse(lines, 0, len(lines))]


def split_markdown(text):
    """[(title, body)] at ## headings; the heading line becomes the title."""
    out, title, buf, fence = [], None, [], False
    for ln in text.split("\n"):
        if ln.startswith("```"):
            fence = not fence
        if not fence and ln.startswith("## "):
            if title is not None or any(x.strip() for x in buf):
                out.append((title or "(before the first heading)", "\n".join(buf)))
            title, buf = ln.strip(), []
        else:
            buf.append(ln)
    out.append((title or "(no heading)", "\n".join(buf)))
    return out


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
        shifted = "\n".join("#" + ln if ln.startswith("#") else ln for ln in body.split("\n"))
        return head + "\n" + _indent(shifted.strip("\n"), n + 4) + "\n"
    runs = [len(m) for m in re.findall(r"`+", body)]
    fence = "`" * max(3, max(runs) + 1 if runs else 3)
    return head + "\n" + _indent(f"{fence}text\n{body}\n{fence}", n + 4) + "\n"


def _label(row):
    try:
        d = datetime.date.fromisoformat(row["date"]).strftime("%d %B %Y")
    except ValueError:
        d = row["date"] or "Undated"
    return f'{d} ({row["note"]})' if row["note"] else d


def _version_key(v):
    return tuple(int(p) if p.isdigit() else 0 for p in v.split(".")) if v else (0,)


def _rows(config):
    path = os.path.join(config["docs_dir"], PROMPTS_DIR, CSV_NAME)
    with open(path, encoding="utf-8", newline="") as f:
        return [{k: (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]


def _file_line(row, config, page_dir):
    abs_path = os.path.join(config["docs_dir"], PROMPTS_DIR, row["file"])
    raw = open(abs_path, "rb").read()
    link = os.path.relpath(os.path.join(PROMPTS_DIR, row["file"]), page_dir).replace(os.sep, "/")
    name = os.path.basename(row["file"])
    word = ROLE_WORD.get(row["role"], row["role"])
    return f"- **{word}:** [{name}]({link}), {len(raw)} bytes, sha256 `{hashlib.sha256(raw).hexdigest()}`"


def render_agent(agent, config, page_dir):
    rows = [r for r in _rows(config) if r["agent"] == agent and r["role"] != "reference"]
    models, snaps = [], {}
    for r in rows:
        if r["model"] not in models:
            models.append(r["model"])
        snaps.setdefault((r["model"], r["version"], r["date"], r["note"]), []).append(r)
    out = []
    for model in models:
        out.append(f"## {model}\n")
        versions = sorted({k[1] for k in snaps if k[0] == model}, key=_version_key, reverse=True)
        for version in versions:
            if version:
                out.append(f"### {version}\n")
            keys = sorted((k for k in snaps if k[0] == model and k[1] == version),
                          key=lambda k: k[2], reverse=True)
            for key in keys:
                out.append(_render_snapshot(snaps[key], config, page_dir))
    return "\n".join(out)


def _render_snapshot(files, config, page_dir):
    first = files[0]
    meta = []
    if first["taken"]:
        meta.append(f"- **Taken:** {_esc(first['taken'])}")
    if first["context"]:
        meta.append(f"- **Context:** {_esc(first['context'])}")
    meta += [_file_line(r, config, page_dir) for r in files]
    out = [f'??? info "{_esc_title(_label(first))}"\n', _indent("\n".join(meta), 4) + "\n"]
    read = lambda r: open(os.path.join(config["docs_dir"], PROMPTS_DIR, r["file"]), encoding="utf-8").read()
    envs = [(r, read(r)) for r in files if r["role"] == "env"]
    for r in files:
        if r["role"] not in ("system", "append"):
            continue
        text = read(r)
        for _, env in envs:
            e = env.rstrip("\n")
            if e and e in text:
                text = text.replace(e + "\n\n", "", 1) if e + "\n\n" in text else text.replace(e, "", 1)
        secs = split_markdown(text) if r["format"] == "markdown" else split_text(text)
        prefix = "A" if r["role"] == "append" else ""
        width = max(2, len(str(len(secs) - 1)))
        for i, (title, body) in enumerate(secs):
            out.append(_block(f"{prefix}{i:0{width}d}. {title}", body, r["format"]))
    for r, env in envs:
        out.append(_block("ENV. Environment block", env.rstrip("\n"), r["format"]))
    return "\n".join(out)


def render_manifest(config, page_dir):
    out, last = [], None
    for r in _rows(config):
        group = " ".join(x for x in (r["agent"], r["model"], r["version"]) if x)
        if group != last:
            out.append(f"\n## {group}\n")
            last = group
        line = _file_line(r, config, page_dir)
        when = _label(r) if r["date"] else ""
        extra = "; ".join(x for x in (when, _esc(r["taken"]) if r["role"] == "reference" else "") if x)
        out.append(line + (f" ({extra})" if extra else ""))
    return "\n".join(out) + "\n"


def on_page_markdown(markdown, page, config, files):
    if "PROMPTS" not in markdown:
        return markdown
    page_dir = os.path.dirname(page.file.src_path)
    markdown = AGENT_RE.sub(lambda m: render_agent(m.group(1), config, page_dir), markdown)
    return MANIFEST_RE.sub(lambda m: render_manifest(config, page_dir), markdown)
