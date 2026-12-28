#!/usr/bin/env python3
"""Refresh sender counts by polling from an existing sender list.

Instead of a full temp-label census, this reads the "N — sender" lines
from an existing rankings doc, re-queries each sender's current
unlabeled-inbox count via a from: search, and updates the doc in place.
Much cheaper than a full re-census when you just need fresh numbers
after cleanup actions.

Usage:
    refresh_counts.py <email> <doc-path>

Senders whose count drops to 0 are struck through and moved to the
"## Dealt with" section at the bottom (created if missing).
"""
import re
import sys
from datetime import datetime

from gmail_client import Gmail, RateLimited


def sender_count(g, sender):
    """Exact unlabeled-inbox count for one sender via paged from: query."""
    return len(g.list_all_ids("in:inbox -has:userlabels from:(%s)" % sender))


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: refresh_counts.py <email> <doc-path>")
    acct, doc_path = sys.argv[1], sys.argv[2]
    g = Gmail(acct)

    with open(doc_path) as f:
        lines = f.read().splitlines()
    # Split off any existing "## Dealt with" section (we rebuild it)
    body, dealt_tail = [], []
    in_dealt = False
    for line in lines:
        if line.strip() == "## Dealt with":
            in_dealt = True
            continue
        (dealt_tail if in_dealt else body).append(line)

    sender_re = re.compile(r"^(\d+) — (.+)$")
    updated_body, zeroed = [], []
    total_senders, total_emails = 0, 0
    for line in body:
        m = sender_re.match(line)
        if not m:
            updated_body.append(line)
            continue
        old_count, sender = int(m.group(1)), m.group(2)
        new_count = sender_count(g, sender)
        if new_count == 0:
            zeroed.append("~~%d — %s~~ — cleared" % (old_count, sender))
        else:
            updated_body.append("%d — %s" % (new_count, sender))
            total_senders += 1
            total_emails += new_count
        print("%s: %d -> %d" % (sender, old_count, new_count), flush=True)

    # Update the totals line (first line matching "N senders, M emails")
    totals_re = re.compile(r"^~?\d+ senders, ~?\d+ emails.*$")
    fresh = []
    for line in updated_body:
        if totals_re.match(line):
            line = "%d senders, %d emails (refreshed %s)" % (
                total_senders, total_emails,
                datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z"))
        fresh.append(line)

    # Rebuild dealt-with section
    dealt = ["", "## Dealt with", "",
             "Senders fully cleared from the inbox (count reached 0 on refresh).",
             ""]
    for z in zeroed:
        dealt.append("- " + z)
    # Preserve any previously-dealt entries from the old tail
    for line in dealt_tail:
        if line.startswith("- ~~") and line not in dealt:
            dealt.append(line)

    with open(doc_path, "w") as f:
        f.write("\n".join(fresh + dealt) + "\n")
    print("DONE: %d senders, %d emails; %d newly cleared"
          % (total_senders, total_emails, len(zeroed)))


if __name__ == "__main__":
    try:
        main()
    except RateLimited as e:
        print("STOPPED: %s" % e, flush=True)
        sys.exit(2)
