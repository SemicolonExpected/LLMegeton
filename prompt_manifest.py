"""Shared reading and checking of docs/assets/prompts/prompts.json.

Used by the build hook (prompt_hooks.py) and the commit-time check
(scripts/check_prompts.py). Standard library only.

A section's text is its ranges joined in order, one "\\n" between ranges,
with blank lines trimmed from both ends. Its hash is the sha256 of that
text, so two snapshots that carry the same section share one hash even when
the section sits at other line numbers or in another file.
"""

import collections
import datetime
import hashlib
import json
import os
import re

PROMPTS_DIR = os.path.join("assets", "prompts")
MANIFEST = "prompts.json"


def load(docs_dir):
    with open(os.path.join(docs_dir, PROMPTS_DIR, MANIFEST), encoding="utf-8") as f:
        return json.load(f)


def file_path(docs_dir, rel):
    return os.path.join(docs_dir, PROMPTS_DIR, rel)


def groups(entry):
    """[(group label, harness name or None, sections)] in display order."""
    out = [("Model", None, entry["model_instructions"]["sections"])]
    for h in entry.get("harness_instructions", []):
        out.append((f"Harness · {harness_label(h['name'])}", h["name"], h["sections"]))
    out.append(("Memory", None, entry.get("memory_instructions", {}).get("sections", [])))
    out.append(("User", None, entry.get("user_instructions", {}).get("sections", [])))
    return out


class Lines:
    """Per-entry cache of each file's lines."""

    def __init__(self, docs_dir, entry):
        self.docs_dir, self.entry, self._c = docs_dir, entry, {}

    def get(self, role):
        if role not in self._c:
            with open(file_path(self.docs_dir, self.entry["files"][role]), encoding="utf-8") as f:
                self._c[role] = f.read().split("\n")
        return self._c[role]


def section_parts(lines, sec):
    return ["\n".join(lines.get(r["file"])[r["lines"][0] - 1:r["lines"][1]]) for r in sec["ranges"]]


def section_text(lines, sec):
    return "\n".join(section_parts(lines, sec)).strip("\n")


def section_hash(lines, sec):
    return hashlib.sha256(section_text(lines, sec).encode("utf-8")).hexdigest()


def problems(docs_dir, data):
    """Every problem found, as readable strings. An empty list means all is well."""
    out = naming_problems(data)
    for e in data.get("snapshots", []):
        sid = e.get("id", "?")
        files = e.get("files", {})
        ok_files = set()
        for role, rel in files.items():
            path = file_path(docs_dir, rel)
            if not os.path.isfile(path):
                out.append(f"{sid}: file {role} ({rel}) does not exist")
                continue
            with open(path, "rb") as f:
                digest = hashlib.sha256(f.read()).hexdigest()
            if digest != e.get("sha256", {}).get(role):
                out.append(f"{sid}: {rel} sha256 is {digest}, manifest has {e.get('sha256', {}).get(role)}; "
                           "check its line ranges, then update the manifest")
            else:
                ok_files.add(role)
        lines = Lines(docs_dir, e)
        names = [s["name"] for _, _, secs in groups(e) for s in secs]
        harness_names = [s["name"] for _, h, secs in groups(e) if h for s in secs]
        envs = [n for n in harness_names if n.lower().startswith("env") or "environment" in n.lower()]
        if any(n != "env" for n in envs):
            out.append(f"{sid}: environment sections must be named exactly 'env' so they compare across harnesses: {envs}")
        if names.count("env") > 1:
            out.append(f"{sid}: more than one 'env' section; use several ranges in one section instead")
        used = collections.defaultdict(list)
        for label, _, secs in groups(e):
            for s in secs:
                bad = False
                for r in s["ranges"]:
                    role, (a, b) = r["file"], r["lines"]
                    if role not in files:
                        out.append(f"{sid}: {label} '{s['name']}' points at file '{role}', which the entry does not list")
                        bad = True
                        continue
                    if role not in ok_files:
                        bad = True
                        continue
                    n = len(lines.get(role))
                    if not (1 <= a <= b <= n):
                        out.append(f"{sid}: {label} '{s['name']}' range {a}-{b} is outside {role} (1-{n})")
                        bad = True
                        continue
                    used[role].extend(range(a, b + 1))
                if not bad and s.get("hash") and section_hash(lines, s) != s["hash"]:
                    out.append(f"{sid}: {label} '{s['name']}' text no longer matches its hash")
        for role in ok_files:
            if role == "original":
                continue
            n = len(lines.get(role))
            counts = collections.Counter(used.get(role, []))
            gaps = [x for x in range(1, n + 1) if x not in counts]
            twice = sorted(x for x, c in counts.items() if c > 1)
            if gaps:
                out.append(f"{sid}: {role} lines in no section: {spans(gaps)}")
            if twice:
                out.append(f"{sid}: {role} lines in two sections: {spans(twice)}")
    return out


def spans(nums):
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


# ---------- names: agents, harnesses, dates ----------

AGENTS = ["Claude", "Muse", "ChatGPT"]

# Canonical harness ids. Each: (display label, what it is, extra spellings).
# Case, dots, spaces and underscores never matter: "Claude.Ai", "claude ai"
# and "claude_ai" all become "claude-ai" before the lookup.
HARNESSES = {
    "claude-ai": ("Claude.ai", "Parts of Claude's chat app (claude.ai) that chats and Projects share", []),
    "claude-ai-chat": ("Claude.ai chat", "A claude.ai conversation outside any Project",
                       ["claude.ai no project", "claude.ai noproject", "claude.ai chat no project"]),
    "claude-ai-project": ("Claude.ai Project", "A conversation inside a claude.ai Project",
                          ["claude.ai projects", "claude.ai project chat"]),
    "claude-code": ("Claude Code", "Claude Code on your own machine: terminal, IDE or desktop app",
                    ["claude code cli", "claude code local"]),
    "claude-code-remote": ("Claude Code on the web", "Claude Code sessions in Anthropic's cloud containers",
                           ["claude code on the web", "claude code web", "ccr"]),
    "claude-duet": ("Claude Duet", "Chats, threads and scheduled runs in the Claude Duet app", ["duet"]),
    "cowork": ("Cowork", "Cowork tasks", ["claude cowork"]),
    "claude-in-chrome": ("Claude in Chrome", "The Claude in Chrome browser extension", ["claude for chrome"]),
    "claude-agent-sdk": ("Claude Agent SDK", "An app built on the Claude Agent SDK", ["agent sdk"]),
    "muse-app": ("Muse", "Meta's Muse apps and web", ["muse", "muse.ai", "meta muse"]),
    "chatgpt-app": ("ChatGPT", "OpenAI's ChatGPT apps and web", ["chatgpt", "chatgpt.com"]),
    "codex": ("Codex", "OpenAI's Codex coding agent", ["openai codex"]),
}


def _key(s):
    return "-".join(re.findall(r"[a-z0-9]+", s.lower()))


HARNESS_ALIASES = {}
for _id, (_label, _what, _extra) in HARNESSES.items():
    for _s in [_id, _label] + _extra:
        HARNESS_ALIASES[_key(_s)] = _id


def harness_id(name):
    """Canonical id for any spelling of a known harness, or None."""
    return HARNESS_ALIASES.get(_key(name))


def harness_label(name):
    return HARNESSES.get(name, (name,))[0]


DATE_FORMATS = ["%Y-%m-%d", "%Y/%m/%d", "%d %b %Y", "%d %B %Y", "%b %d %Y", "%B %d %Y"]


def iso_date(s):
    """ISO date (YYYY-MM-DD) for any accepted spelling, or None."""
    t = re.sub(r"[,.]", " ", s.strip())
    t = re.sub(r"\b(\d{1,2})(st|nd|rd|th)\b", r"\1", t)
    t = re.sub(r"\bSept\b", "Sep", " ".join(t.split()), flags=re.I)
    for fmt in DATE_FORMATS:
        try:
            return datetime.datetime.strptime(t, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def normalize(data):
    """Rewrite agent, model, date and harness spellings to canonical form.

    Returns readable notes of what changed. Anything it can't resolve is left
    as it was, for the schema and problems() to report.
    """
    notes = []
    agents = {a.lower(): a for a in AGENTS}

    def fix(obj, field, value, where):
        if value is not None and value != obj.get(field):
            notes.append(f"{where}: {field} {obj.get(field)!r} -> {value!r}")
            obj[field] = value

    for e in data.get("snapshots", []) + data.get("references", []):
        where = e.get("id") or e.get("file", "?")
        fix(e, "agent", agents.get(str(e.get("agent", "")).strip().lower()), where)
        if "model" in e:
            m = str(e["model"]).strip()
            agent = e.get("agent", "")
            if agent and m.lower().startswith(agent.lower()) and len(m) > len(agent):
                m = m[len(agent):].lstrip(" -_")  # "Muse Spark" / "Muse-Spark" -> "Spark"
            if m == m.lower():
                m = m.capitalize()
            fix(e, "model", m, where)
        if "date" in e:
            fix(e, "date", iso_date(str(e["date"])), where)
        for h in e.get("harness_instructions", []):
            fix(h, "name", harness_id(str(h.get("name", ""))), where)
    for e in data.get("snapshots", []):
        if not e.get("id") and e.get("model") and e.get("date"):
            v = f"-{e['version']}" if e.get("version") else ""
            fix(e, "id", f"{_key(e['model'])}{v}@{e['date']}", "new snapshot")
    return notes


def naming_problems(data):
    out = []
    ids = [e.get("id") for e in data.get("snapshots", [])]
    for d in sorted({i for i in ids if ids.count(i) > 1}):
        out.append(f"{d}: id used by more than one snapshot; add a short suffix to one, e.g. -project")
    for e in data.get("snapshots", []) + data.get("references", []):
        where = e.get("id") or e.get("file", "?")
        if e.get("agent") not in AGENTS:
            out.append(f"{where}: unknown agent {e.get('agent')!r}; known: {', '.join(AGENTS)}")
        m, a = str(e.get("model", "")), str(e.get("agent", ""))
        if a and a.lower() in m.lower():
            out.append(f"{where}: model {m!r} repeats the agent name; write the family alone, e.g. 'Spark'")
        if e.get("id") and e.get("date") and not e["id"].endswith("@" + e["date"]):
            out.append(f"{where}: id does not end with @{e['date']}")
        for h in e.get("harness_instructions", []):
            if h.get("name") not in HARNESSES:
                out.append(f"{where}: unknown harness {h.get('name')!r}; known: {', '.join(HARNESSES)}")
    return out


def save(docs_dir, data):
    with open(os.path.join(docs_dir, PROMPTS_DIR, MANIFEST), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write("\n")
