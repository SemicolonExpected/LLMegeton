#!/usr/bin/env python3
"""Draft the sections of one snapshot in docs/assets/prompts/prompts.json.

Give it the id of an entry that already has its metadata and files (see
docs/assets/prompts/SCHEMA.md). It splits each file into sections (tags, or
## headings for markdown), splits a few known mixed chunks at marker lines,
files each section under model, harness, memory or user instructions, and
writes the line ranges, file sha256s and section hashes into that entry.
Every line of every file lands in exactly one section; the script checks
that. The filing rules come from the claude.ai and Claude Code captures we
have, so a person reviews the result before it is committed.

    python3 scripts/draft_manifest.py <snapshot id> [--env-harness NAME] [--redraft]

--env-harness names the harness whose environment block the capture holds
(any spelling SCHEMA.md lists). It is needed for a Claude text capture,
unless --redraft can take it from the entry's existing env section.
--redraft replaces sections that are already there.
"""
import hashlib
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prompt_manifest as pm  # noqa: E402
from prompt_sections import parse  # noqa: E402

DOCS = os.path.join(ROOT, "docs")

MEMORY = {"<user_memory>", "<memory_filesystem>"}
CHAT = {"<citation_instructions>", "<end_conversation_tool_info>", "<mcp_app_suggestions>", "<past_chats_tools>",
        "<preferences_info>", "<request_evaluation_checklist>", "<when_to_use_visualizer_for_inline_visuals>",
        "<visualizer_examples>", "<search_instructions>", "<using_image_search_tool>"}
ENV_STARTS = ("Preferred browser:", "Where this session has tools whose names begin with mcp__claude-artifacts__")
REMOTE = ("# Your current remote execution environment", "# Model identity")


def md_sections(lines):
    out, start = [], 0
    for i, ln in enumerate(lines):
        if ln.startswith("## ") and i != start:
            out.append((start, i))
            start = i
    out.append((start, len(lines)))
    secs = []
    for a, b in out:
        head = lines[a].strip()
        secs.append({"title": head if head.startswith("## ") else "(before the first heading)", "a": a, "b": b})
    return secs


def title_of(lines, a, b):
    for k in range(a, b):
        s = lines[k].strip()
        if s:
            if s.startswith("#"):
                return s
            w = s.split()
            short = " ".join(w[:7])
            return f"(no tag) {short[:60]}…" if len(w) > 7 or len(short) > 60 else f"(no tag) {short}"
    return "(blank)"


def first_text(lines, a, b):
    return next((lines[i] for i in range(a, b) if lines[i].strip()), "")


def split_at(sec, k, new_title):
    return [dict(sec, b=k), {"title": new_title, "a": k, "b": sec["b"]}]


def classify(fmt, env_harness, role, lines, secs, wrapper):
    out = []
    for s in secs:
        pieces = [s]
        # cited-claim test and time-estimate line share one untagged chunk
        if s["title"].startswith("(no tag) A further test"):
            k = next((i for i in range(s["a"], s["b"]) if lines[i].startswith("For time estimates only")), None)
            if k:
                pieces = split_at(s, k, title_of(lines, k, s["b"]))
        # env lines tucked at the end of another chunk
        new = []
        for p in pieces:
            f0 = next((i for i in range(p["a"], p["b"]) if lines[i].strip()), p["a"])
            k = next((i for i in range(f0 + 1, p["b"]) if lines[i].startswith(ENV_STARTS)), None)
            new += split_at(p, k, "env") if k else [p]
        pieces = new
        # SDK identity line alone on its own line (not sharing a line with <claude_behavior>)
        new = []
        for p in pieces:
            k = next((i for i in range(p["a"], p["b"]) if lines[i].startswith("You are Claude Code")
                      and "<claude_behavior>" not in lines[i]), None)
            if k is None:
                new.append(p)
                continue
            if k > p["a"]:
                new.append(dict(p, b=k))
            new.append({"title": "(no tag) SDK line: You are Claude Code…", "a": k, "b": k + 1})
            if k + 1 < p["b"]:
                new.append({"title": p["title"] if k == p["a"] else title_of(lines, k + 1, p["b"]), "a": k + 1, "b": p["b"]})
        out += new
    groups = []
    for p in out:
        t, a = p["title"], p["a"]
        if fmt == "markdown":
            g = ("model", None)
        elif first_text(lines, a, p["b"]).startswith(ENV_STARTS) or t == "env" or t.startswith("(no tag) __SYSTEM_PROMPT_DYNAMIC_BOUNDARY__"):
            p["title"] = "env"
            g = ("harness", env_harness)
        elif role == "env":
            p["title"] = "env"
            g = ("harness", env_harness)
        elif t.startswith(REMOTE[0]):
            p["title"] = "env"  # the remote environment text is this harness's env
            g = ("harness", "claude-code-remote")
        elif t.startswith(REMOTE):
            g = ("harness", "claude-code-remote")
        elif t in MEMORY or t.startswith("(no tag) Memory files are size-capped"):
            g = ("memory", None)
        elif t == "<user_preferences>":
            g = ("user", None)
        elif t in CHAT or t.startswith("(no tag) A further test"):
            g = ("harness", "claude-ai-chat")
        elif t.startswith("(no tag) SDK line"):
            g = ("harness", "claude-ai")
        elif wrapper[0] <= a <= wrapper[1] or t.startswith("(no tag) For time estimates") or t == "<thinking_behavior>":
            g = ("model", None)
        else:
            g = ("harness", "claude-ai")
        groups.append((g, p))
    return groups


def draft(e, env_harness):
    fmt = e.get("format", "text")
    e["sha256"] = {}
    model, harness, memory, user = [], {}, [], []
    for role, rel in e["files"].items():
        with open(pm.file_path(DOCS, rel), "rb") as f:
            raw = f.read()
        e["sha256"][role] = hashlib.sha256(raw).hexdigest()
        if role == "original":
            continue
        lines = raw.decode("utf-8").split("\n")
        if fmt == "markdown":
            secs = md_sections(lines)
        elif role == "env":
            secs = [{"title": "env", "a": 0, "b": len(lines)}]
        else:
            secs = parse(lines)
        starts = [i for i, ln in enumerate(lines) if "<claude_behavior>" in ln]
        ends = [i for i, ln in enumerate(lines) if ln.startswith("</agentic_behavior>")]
        wrapper = (starts[0], ends[0]) if starts and ends else (-1, -1)
        covered = []
        for (grp, hname), p in classify(fmt, env_harness, role, lines, secs, wrapper):
            if grp == "harness" and not hname:
                sys.exit(f"{e['id']}: found an env block; say whose it is with --env-harness")
            sec = {"name": p["title"], "ranges": [{"file": role, "lines": [p["a"] + 1, p["b"]]}]}
            covered.append((p["a"], p["b"]))
            target = harness.setdefault(hname, []) if grp == "harness" else {"model": model, "memory": memory, "user": user}[grp]
            # scattered env pieces become ranges of one section
            if target and target[-1]["name"] == sec["name"] == "env":
                last, r = target[-1]["ranges"][-1], sec["ranges"][0]
                if last["file"] == r["file"] and last["lines"][1] + 1 == r["lines"][0]:
                    last["lines"][1] = r["lines"][1]
                else:
                    target[-1]["ranges"] += sec["ranges"]
            else:
                target.append(sec)
        covered.sort()
        pos = 0
        for a, b in covered:
            assert a == pos, (e["id"], role, a, pos)
            pos = b
        assert pos == len(lines), (e["id"], role, pos, len(lines))
    e["model_instructions"] = {"sections": model}
    order = list(pm.HARNESSES)
    e["harness_instructions"] = [{"name": h, "sections": harness[h]} for h in sorted(harness, key=order.index)]
    e["memory_instructions"] = {"sections": memory}
    e["user_instructions"] = {"sections": user}
    lines = pm.Lines(DOCS, e)
    for _, _, secs in pm.groups(e):
        for s in secs:
            s["hash"] = pm.section_hash(lines, s)


def main(argv):
    argv = list(argv)
    env_harness = None
    if "--env-harness" in argv:
        i = argv.index("--env-harness")
        env_harness = pm.harness_id(argv[i + 1]) if i + 1 < len(argv) else None
        if not env_harness:
            sys.exit("unknown --env-harness; see the harness list in docs/assets/prompts/SCHEMA.md")
        del argv[i:i + 2]
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 1 or "--help" in argv:
        print(__doc__)
        return 2
    data = pm.load(DOCS)
    for note in pm.normalize(data):
        print("normalized:", note)
    e = next((x for x in data["snapshots"] if x.get("id") == args[0]), None)
    if e is None:
        sys.exit(f"no snapshot with id {args[0]} in prompts.json")
    if e.get("model_instructions") and "--redraft" not in argv:
        sys.exit(f"{args[0]} already has sections; pass --redraft to replace them")
    if not env_harness:
        env_harness = next((h["name"] for h in e.get("harness_instructions", [])
                            if any(s["name"] == "env" for s in h["sections"])), None)
    draft(e, env_harness)
    pm.save(DOCS, data)
    for label, _, secs in pm.groups(e):
        for s in secs:
            spans = ", ".join(f"{r['file']} {r['lines'][0]}-{r['lines'][1]}" for r in s["ranges"])
            print(f"{label:28} {s['name'][:60]:60} {spans}")
    found = pm.problems(DOCS, data)
    print("\n".join(found) if found else "No problems found. Review the sections above, then commit.")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
