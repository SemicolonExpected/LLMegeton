"""Split a Claude system prompt into ordered sections.

A section is a top-level XML-style element (<name> ... </name>), or a run of
untagged text, split at Markdown H1 headings. The wrapper elements in EXPAND
are opened up so their children become sections. Every line of the file lands
in exactly one section, in order, so joining the sections gives the file back.
"""
import re

EXPAND = {"claude_behavior", "agentic_behavior"}
OPEN_START = re.compile(r"^<([a-z][a-z0-9_]*)>")
OPEN_END = re.compile(r"<([a-z][a-z0-9_]*)>\s*$")


def _find_close(lines, i, end, name):
    """Index of the line that closes <name> opened on line i, or None."""
    close = f"</{name}>"
    if close in lines[i] and lines[i].rstrip().endswith(close):
        return i
    depth = 1
    for j in range(i + 1, end):
        s = lines[j]
        if s.startswith(f"<{name}>"):
            depth += 1
        if s.rstrip().endswith(close):
            depth -= 1
            if depth == 0:
                return j
    return None


def _open_tag(lines, i, end):
    """(name, close_index) if line i opens a top-level element here."""
    s = lines[i]
    m = OPEN_START.match(s) or OPEN_END.search(s)
    if not m:
        return None
    name = m.group(1)
    j = _find_close(lines, i, end, name)
    if j is None:
        return None
    return name, j


def _split_untagged(lines, a, b):
    """Split lines[a:b] at H1 headings outside code fences."""
    out, cur_start, fence = [], a, False
    for k in range(a, b):
        s = lines[k]
        if s.startswith("```"):
            fence = not fence
        if not fence and s.startswith("# ") and k != cur_start:
            out.append((cur_start, k))
            cur_start = k
    out.append((cur_start, b))
    return out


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


def parse(lines, start=0, end=None):
    """List of dicts: {title, tag, a, b} with a/b line indexes [a, b)."""
    end = len(lines) if end is None else end
    secs, i, text_start = [], start, start

    def flush(upto):
        if upto <= text_start:
            return
        if all(not lines[k].strip() for k in range(text_start, upto)):
            if secs:
                secs[-1]["b"] = upto  # blank run joins the section before it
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
        if name in EXPAND and j > i:
            inner = parse(lines, i + 1, j)
            if inner:
                inner[0]["a"] = i  # the wrapper's opening line rides with its first child
                if inner[0]["tag"] is None:
                    inner[0]["title"] = f"<{name}>"
                else:
                    inner[0]["title"] = f"<{name}>: {inner[0]['title']}"
                inner[-1]["b"] = j + 1  # and its closing line with the last
                secs.extend(inner)
            else:
                secs.append({"title": f"<{name}>", "tag": name, "a": i, "b": j + 1})
        else:
            secs.append({"title": f"<{name}>", "tag": name, "a": i, "b": j + 1})
        i = j + 1
        text_start = i
    flush(end)
    # A section that is only blank lines joins the one before it.
    merged = []
    for sec in secs:
        if merged and all(not lines[k].strip() for k in range(sec["a"], sec["b"])):
            merged[-1]["b"] = sec["b"]
        else:
            merged.append(sec)
    secs = merged
    # Leading blank lines before the first section join it.
    if secs and secs[0]["a"] > start:
        secs[0]["a"] = start
    return secs


def split_text(text):
    lines = text.split("\n")
    secs = parse(lines)
    pieces = ["\n".join(lines[s["a"]:s["b"]]) for s in secs]
    assert "\n".join(pieces) == text, "sections do not rebuild the file"
    return [(s["title"], p) for s, p in zip(secs, pieces)]


if __name__ == "__main__":
    import sys
    for path in sys.argv[1:]:
        text = open(path, encoding="utf-8").read()
        print("==", path)
        for n, (t, p) in enumerate(split_text(text)):
            print(f"  {n:02d}. {t}  [{len(p.encode())} B]")
