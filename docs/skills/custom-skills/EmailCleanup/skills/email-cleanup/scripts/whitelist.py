#!/usr/bin/env python3
"""Privacy-preserving sender whitelist.

Stores SHA-256 hashes of normalized (lowercased, stripped) email addresses
instead of the addresses themselves, so the file is opaque at a glance.
Domain wildcards (*@domain.com) are stored as plaintext `domain:<dom>` lines —
a bare domain is not sensitive. Delete scripts check via is_important().

Usage:
  whitelist.py add <addr> [...]   hash and add addresses; *@domain adds a wildcard
  whitelist.py remove <addr>      remove an address or wildcard
  whitelist.py count              how many entries
  whitelist.py check <addr>       test membership (for scripts: use is_important)
"""
import hashlib
import os
import sys

LIST = os.environ.get("EMAIL_CLEANUP_WHITELIST") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "whitelist.txt")


def norm(addr):
    return addr.strip().lower()


def digest(addr):
    return "sha256:" + hashlib.sha256(norm(addr).encode()).hexdigest()


def entry_for(arg):
    a = norm(arg)
    if a.startswith("*@"):
        return "domain:" + a[2:]
    return digest(a)


def load():
    try:
        return {l.strip() for l in open(LIST)
                if l.strip() and not l.strip().startswith("#")}
    except FileNotFoundError:
        save(set())  # create an empty whitelist on first use
        return set()


def save(entries):
    header = ("# Whitelist — NEVER delete their mail\n"
              "#\n"
              "# Privacy: addresses are stored as SHA-256 hashes of the lowercased\n"
              "# address, not plaintext. Domain wildcards are `domain:<dom>` lines.\n"
              "# Manage with whitelist.py:\n"
              "#   whitelist.py add <addr> [...] | remove <addr> | count\n"
              "# Delete scripts check membership via whitelist.is_important().\n"
              "#\n")
    with open(LIST, "w") as f:
        f.write(header)
        for e in sorted(entries):
            f.write(e + "\n")


def is_important(addr):
    a = norm(addr)
    entries = load()
    if digest(a) in entries:
        return True
    dom = a.partition("@")[2]
    if not dom:
        return False
    # domain: entries match the domain and all of its subdomains
    for e in entries:
        if e.startswith("domain:"):
            d = e[7:]
            if dom == d or dom.endswith("." + d):
                return True
    return False


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "count"
    entries = load()
    if cmd == "add":
        for a in sys.argv[2:]:
            entries.add(entry_for(a))
        save(entries)
        print(f"added {len(sys.argv[2:])}, total {len(entries)}")
    elif cmd == "remove":
        for a in sys.argv[2:]:
            entries.discard(entry_for(a))
        save(entries)
        print(f"total {len(entries)}")
    elif cmd == "count":
        print(len(entries))
    elif cmd == "check":
        print(is_important(sys.argv[2]))
    else:
        sys.exit(f"unknown command: {cmd}")


if __name__ == "__main__":
    main()
