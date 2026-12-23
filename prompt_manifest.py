"""Shared reading and checking of docs/assets/prompts/prompts.json.

Used by the build hook (prompt_hooks.py) and the commit-time check
(scripts/check_prompts.py). Standard library only.

A section's text is its ranges joined in order, one "\\n" between ranges,
with blank lines trimmed from both ends. Its hash is the sha256 of that
text, so two snapshots that carry the same section share one hash even when
the section sits at other line numbers or in another file.
"""

import collections
import hashlib
import json
import os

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
        out.append((f"Harness · {h['name']}", h["name"], h["sections"]))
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
    out = []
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
