#!/usr/bin/env python3
"""Check docs/assets/prompts/prompts.json against the raw prompt files.

Fails (exit 1) when a listed file is missing, a file's sha256 differs from
the manifest, a range points outside its file or at a file the entry does not
list, a line is in no section or in two, or a section's stored hash no longer
matches its text. Shape (required fields, harness names, date format) is
checked separately by schemas/prompts.schema.json.

    python3 scripts/check_prompts.py                  check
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


def main(argv):
    data = pm.load(DOCS)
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
        path = os.path.join(DOCS, pm.PROMPTS_DIR, pm.MANIFEST)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1, ensure_ascii=False)
            f.write("\n")
        print("Section hashes updated.")
    found = pm.problems(DOCS, data)
    for p in found:
        print(p)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
