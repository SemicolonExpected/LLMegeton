#!/usr/bin/env python3
"""Sender census via temp-label memoization.

For each account: take an unlabeled inbox message, read its sender (one
metadata get), list ALL of that sender's unlabeled inbox mail via a from:
search (cheap ID pages), and stamp them with a hidden temp label so they
are never scanned again. At the end the temp label is deleted, which
strips it from every message in one call, leaving the mailbox untouched.

Speedups (see "Why it's shaped this way" in SKILL.md):
- Stamps are batched across senders: senders counted but not yet stamped
  are held out of the seed query with -from:, and one batchModify stamps
  up to 1000 IDs at once.
- Cleanup is one labels.delete, not an unstamp of every message.
- Accounts run at the same time (quota is per user).
- --workers N runs N workers per account; a pacer keeps each account
  under its per-minute quota instead of a fixed sleep.

Progress is saved to a fresh state file
sender_census_YYYY-MM-DD_HHMM_<accounts>.json (working directory, or
$EMAIL_CLEANUP_STATE_DIR) so a rerun can never double-count.

Usage:
    sender_census.py [--workers N] <email> [<email> ...]

If a run is interrupted, the temp-counting label may be left behind:
list labels and delete it. Do not re-run a full census just to clean up.
"""
import json
import os
import re
import sys
import threading
import time
from datetime import datetime

from gmail_client import Gmail, RateLimited

TEMP = "temp-counting"
SCOPE = "in:inbox -has:userlabels"
FLUSH_IDS = 1000       # one batchModify holds up to 1000 IDs
FLUSH_SENDERS = 20     # keeps the -from: exclusion list short
UNITS_PER_MIN = 5500   # Gmail allows 6,000/min per user; keep headroom
COST = {"list": 5, "get": 20, "modify": 50, "label": 5}


def parse_args(argv):
    workers, accounts, i = 1, [], 0
    while i < len(argv):
        if argv[i] == "--workers":
            workers = max(1, int(argv[i + 1]))
            i += 2
        else:
            accounts.append(argv[i])
            i += 1
    return workers, accounts


WORKERS, ACCOUNTS = parse_args(sys.argv[1:])
STATE_DIR = os.environ.get("EMAIL_CLEANUP_STATE_DIR", os.getcwd())
STATE = os.path.join(
    STATE_DIR,
    "sender_census_%s_%s.json" % (
        datetime.now().strftime("%Y-%m-%d_%H%M"),
        re.sub(r"[^A-Za-z0-9._-]", "_", "+".join(ACCOUNTS) or "none")))


def sender_of(frm):
    frm = frm or ""
    m = re.search(r"<([^>]+)>", frm)
    email = (m.group(1) if m else frm).strip().lower()
    return email or "(unknown)"


class Pacer:
    """Spends quota units no faster than UNITS_PER_MIN for one account."""

    def __init__(self, per_min):
        self.rate = per_min / 60.0
        self.tokens = per_min / 60.0 * 5  # a few seconds of burst
        self.cap = self.tokens
        self.t = time.monotonic()
        self.lock = threading.Lock()

    def spend(self, units):
        while True:
            with self.lock:
                now = time.monotonic()
                self.tokens = min(self.cap,
                                  self.tokens + (now - self.t) * self.rate)
                self.t = now
                if self.tokens >= units:
                    self.tokens -= units
                    return
                wait = (units - self.tokens) / self.rate
            time.sleep(wait)


class Account:
    """Shared state for one account's census; workers share it under a lock."""

    def __init__(self, name, make_client):
        self.name = name
        self.make_client = make_client
        self.pacer = Pacer(UNITS_PER_MIN)
        self.lock = threading.Lock()
        self.senders = {}        # address -> count
        self.pending = {}        # address -> IDs counted, not yet stamped
        self.listing = set()     # senders a worker is paging right now
        self.temp_id = None
        self.done = False
        self.error = None

    def pending_ids(self):
        return [i for ids in self.pending.values() for i in ids]


def flush(acc, g, force=False):
    """Stamp pending senders. Caller holds acc.lock."""
    ids = acc.pending_ids()
    if not ids:
        return
    if not force and len(ids) < FLUSH_IDS and len(acc.pending) < FLUSH_SENDERS:
        return
    for i in range(0, len(ids), 1000):
        acc.pacer.spend(COST["modify"])
        g.batch_modify(ids[i:i + 1000], add=[acc.temp_id])
    acc.pending = {}


def seed_query(acc):
    held = (set(acc.pending) | acc.listing) - {"(unknown)"}
    excl = " ".join("-from:%s" % x for x in sorted(held))
    return ("%s %s" % (SCOPE, excl)).strip()


def worker(acc, stop):
    g = acc.make_client(acc.name)  # one client per thread
    while not stop.is_set():
        with acc.lock:
            if acc.done:
                return
            # Claim a seed under the lock so two workers never take
            # the same sender.
            acc.pacer.spend(COST["list"])
            seeds, _ = g.list_ids(seed_query(acc), max_results=5)
            if not seeds:
                if acc.listing:
                    wait = True          # others still paging; look again
                elif acc.pending:
                    flush(acc, g, force=True)
                    continue
                else:
                    acc.done = True
                    return
            else:
                wait = False
                email, checked = "(unknown)", []
                for mid in seeds:
                    acc.pacer.spend(COST["get"])
                    checked.append(mid)
                    cand = sender_of(
                        g.headers(mid, ("From",)).get("From", ""))
                    if cand != "(unknown)":
                        email = cand
                        break
                # Only the seed that named this sender belongs to it. The
                # other seeds are other senders' mail and stay unstamped.
                seeds = checked[-1:] if email != "(unknown)" else checked
                if email == "(unknown)" or email in acc.pending \
                        or email in acc.listing:
                    # Unparseable, or the -from: exclusion missed it: stamp
                    # these seeds now so the loop always makes progress.
                    acc.pending.setdefault(email, []).extend(seeds)
                    if email not in acc.listing:
                        acc.senders[email] = (
                            acc.senders.get(email, 0) + len(seeds))
                    if email not in acc.listing:
                        flush(acc, g, force=True)
                    continue
                acc.listing.add(email)  # claimed
        if wait:
            time.sleep(0.5)
            continue
        # The heavy part (paging this sender's IDs) runs outside the lock.
        ids, tok = [], None
        while True:
            acc.pacer.spend(COST["list"])
            page, tok = g.list_ids("from:%s %s" % (email, SCOPE), 500, tok)
            ids += page
            if not tok:
                break
        have = set(ids)
        ids += [i for i in seeds if i not in have]
        with acc.lock:
            have = set(ids)
            ids += [i for i in acc.pending.get(email, []) if i not in have]
            acc.pending[email] = ids
            acc.listing.discard(email)
            acc.senders[email] = acc.senders.get(email, 0) + len(ids)
            n = len(acc.senders)
            flush(acc, g)
        if n % 25 == 0:
            print("%s: %d senders so far" % (acc.name, n), flush=True)


def run_account(acc, stop):
    try:
        g = acc.make_client(acc.name)
        for label in g.list_labels():
            if label.get("name") == TEMP:
                acc.temp_id = label["id"]
        if not acc.temp_id:
            acc.temp_id = g.create_label(TEMP, hidden=True)["id"]
        threads = [threading.Thread(target=_guard, args=(acc, stop))
                   for _ in range(WORKERS)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        with acc.lock:
            if acc.pending and not stop.is_set():
                flush(acc, g, force=True)
    finally:
        # Deleting the label strips it from every message in one call.
        if acc.temp_id:
            try:
                acc.make_client(acc.name).delete_label(acc.temp_id)
                print("cleaned", acc.name, flush=True)
            except Exception as e:
                print("cleanup issue on %s: %s" % (acc.name, str(e)[:120]),
                      flush=True)


def _guard(acc, stop):
    try:
        worker(acc, stop)
    except RateLimited as e:
        acc.error = "rate limited: %s" % e
        stop.set()
    except Exception as e:  # report, don't hang the other workers
        acc.error = str(e)[:200]
        stop.set()


def save(accs, done):
    os.makedirs(STATE_DIR, exist_ok=True)
    with open(STATE, "w") as f:
        json.dump({"done": done, "state_file": STATE, "accounts": {
            a.name: {"senders": a.senders, "error": a.error,
                     "finished": a.done} for a in accs}}, f)


def main(make_client=Gmail):
    if not ACCOUNTS:
        sys.exit("usage: sender_census.py [--workers N] <email> [<email> ...]")
    print("state file: %s" % STATE, flush=True)
    stop = threading.Event()
    accs = [Account(a, make_client) for a in ACCOUNTS]
    threads = [threading.Thread(target=run_account, args=(a, stop))
               for a in accs]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    save(accs, done=not stop.is_set())
    for a in accs:
        ranked = sorted(a.senders.items(), key=lambda kv: -kv[1])
        status = "STOPPED (%s)" % a.error if a.error else (
            "DONE" if a.done else "INCOMPLETE")
        print("=== %s: %s, %d senders, %d emails ==="
              % (a.name, status, len(ranked), sum(a.senders.values())))
        for s, c in ranked[:60]:
            print("%6d  %s" % (c, s))
    if stop.is_set():
        sys.exit(2)


if __name__ == "__main__":
    main()
