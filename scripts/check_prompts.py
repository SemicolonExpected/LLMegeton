#!/usr/bin/env python3
"""Check docs/assets/prompts/prompts.json against the raw prompt files.

Fails (exit 1) when a listed file is missing, a file's sha256 differs from
the manifest, a range points outside its file or at a file the entry does not
list, a line is in no section or in two, a section's stored hash no longer
matches its text, or an agent, model, id or harness name breaks the naming
rules in docs/assets/prompts/SCHEMA.md. Shape (required fields, date format)
is checked separately by schemas/prompts.schema.json.

    python3 scripts/check_prompts.py                  check
    python3 scripts/check_prompts.py --normalize      rewrite dates, agent,
                                                      model and harness
                                                      spellings to canonical
                                                      form, then check; exits 1
                                                      if it changed anything,
                                                      so a commit stops for a
                                                      re-stage
    python3 scripts/check_prompts.py --update-hashes  rewrite section hashes
                                                      (only when every file's
                                                      sha256 already matches)
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import prompt_manifest as pm  # noqa: E402

DOCS = os.path.join(ROOT, "docs")
SCHEMA = os.path.join(ROOT, "schemas", "prompts.schema.json")


def schema_problems():
    """The schema's harness and agent lists must match prompt_manifest.py."""
    with open(SCHEMA, encoding="utf-8") as f:
        defs = json.load(f)["$defs"]
    out = []
    if defs["harness"]["enum"] != list(pm.HARNESSES):
        out.append("schemas/prompts.schema.json harness list differs from HARNESSES in prompt_manifest.py")
    if defs["agent"]["enum"] != pm.AGENTS:
        out.append("schemas/prompts.schema.json agent list differs from AGENTS in prompt_manifest.py")
    return out


def main(argv):
    data = pm.load(DOCS)
    changed = False
    if "--normalize" in argv:
        notes = pm.normalize(data)
        if notes:
            pm.save(DOCS, data)
            print("\n".join(notes))
            print("prompts.json normalized; review and stage it again.")
            changed = True
    if "--update-hashes" in argv:
        stale = [p for p in pm.problems(DOCS, data) if "sha256 is" in p or "does not exist" in p]
        if stale:
            print("\n".join(stale))
            print("Fix the files or their line ranges first; section hashes were not changed.")
            return 1
        for e in data["snapshots"]:
            lines = pm.Lines(DOCS, e)
            for _, _, secs in pm.groups(e):
                for s in secs:
                    s["hash"] = pm.section_hash(lines, s)
        pm.save(DOCS, data)
        print("Section hashes updated.")
    found = schema_problems() + pm.problems(DOCS, data)
    for p in found:
        print(p)
    return 1 if found or changed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
