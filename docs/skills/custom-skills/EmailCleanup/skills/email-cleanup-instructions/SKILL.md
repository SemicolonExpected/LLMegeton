---
name: email-cleanup-instructions
description: Bulk Gmail inbox cleanup — census unlabeled-inbox senders, classify them as promo / order-account / correspondence, then trash, label, or archive in bulk under standing guardrails (never starred, never labeled, never whitelisted, never order/account mail, never gift-card mail). Includes category/age sweeps in bounded passes. Use for "clean up my email", "delete emails from X", inbox organizing, and sender-census requests, when you can't run custom scripts or your Gmail access is a connector. If you can run Python against the Gmail API, the email-cleanup build with scripts is faster.
---

# Email Cleanup (instructions only)

This version contains no scripts. Where a script would help, the script is described in prose precisely enough to write it yourself (in whatever language and Gmail access method your environment provides) or to carry out the same steps directly with Gmail search/list/label/trash operations. Gmail search syntax is written out in plain text because it is query language, not code.

The logic is built around Gmail: its search operators, its bulk label calls and its per-user quota. With another mail provider or connector, check "Why it's shaped this way" against what yours can do before assuming any of it saves time.

## Purpose

Bulk Gmail inbox cleanup across one or more accounts: count emails per sender, classify senders as promo / order-account / correspondence, and trash, label, or archive in bulk while respecting the standing delete scope and whitelist below.

## Access

You need Gmail access that can: search/list messages by query, read message metadata (at minimum the From and Subject headers), add/remove labels in bulk, create/list/delete labels, and move messages to trash. The Gmail API with the gmail.modify OAuth scope covers all of this (read + label + trash, not permanent delete). A connector, MCP server, or CLI wrapper exposing the same operations is equally fine. Never print tokens or credentials.

## Parallelism

If you can run work concurrently (spawn at least one subagent, task or thread, or run several processes), read `parallelism.md` before a census or cleanup. For more than one inbox, run one census per account at the same time; Gmail's quota is per user, so the accounts don't compete.

## Standing guardrails (apply to every bulk action)

1. Default delete scope: unstarred, in inbox, no user labels, not order/account related, not whitelisted. In Gmail search terms, every scope query includes: in:inbox -has:userlabels -is:starred — plus the task's own sender/subject/category criteria. NEVER delete a starred email under any criteria. (Star colors are distinguishable as YELLOW_STAR, RED_STAR, etc., but every starred message also carries STARRED, so excluding starred covers them all.)
2. Trash, never permanent delete — trashed mail stays recoverable for 30 days.
3. Order/account mail is always excluded: receipts, order confirmations, shipping/tracking, billing/payments, bank/financial alerts, security alerts, and account notices (password, verification, terms, membership). Senders whose address begins receipts@, orders@, bookings@, billing@, payments@, security@, or alerts@ (at any domain) are always treated as order/account related.
4. Whitelisted senders are never deleted (see the whitelist description below). Check every candidate sender against the whitelist before trashing.
5. NEVER touch Amazon gift card emails in any way — no trashing, no filing, no labeling, no moving, ever. They represent money received. Only touch them if the user explicitly says to, naming gift cards directly. In practice this means excluding any message whose subject contains "gift card" (case-insensitive) from bulk sweeps unless the user explicitly asked to include gift-card mail.
6. When the account is ambiguous (user didn't say which inbox), ask — don't guess.
7. Always list existing labels before creating one, and reuse an existing label; never create duplicates. Nested labels use a slash in the name (for example Receipts/2026/10).

## Workflow

1. Census (only if sender counts are unknown or stale): count unlabeled inbox mail per sender using the census procedure described below. If cleanup actions have already been taken against a known sender list, do not re-census — subtract the moved/trashed counts from the existing document, or refresh counts per sender (described below).
2. Classify before deleting: sample roughly 10–15 subjects per sender; split order/account (keep) from promo/newsletter (deletable). If classifications will be reused across sessions, keep them in a sender-classification note.
3. Apply the guardrails to every bulk delete: whitelist check, starred and labeled exclusion in the query, order/account sender exclusion, gift-card subject exclusion, trash only.
4. Report: counts trashed/labeled/archived per sender, per account, plus kept counts by reason, deduplicated as described under bounded passes.

## Bulk category cleanup (bounded passes)

For a category/age sweep (for example promotions older than a week: category:promotions older_than:7d, combined with the default scope) across one or more accounts:

- Do not list every matching message ID first and then fetch metadata message by message to check senders. That burns the Gmail request budget before anything is trashed, and a rate limit then aborts the whole attempt with zero progress.
- Work in bounded passes per account instead. Each pass lists one batch (up to 500 message IDs) for the scope query, fetches sender/subject metadata for just that batch, filters it (whitelist, order/account sender prefixes, gift-card subjects), and trashes the survivors in chunks of at most 100. Trashed mail leaves the scope query, so the next pass surfaces the next batch.
- Stop an account when a pass trashes 0. The remainder is kept-only mail (whitelisted, gift-card, or otherwise excluded) that will reappear in every further pass. Do not run extra confirmation passes over it; they only re-read the same kept set and waste quota.
- Count kept mail by distinct message ID across passes, or report it from the final zero-trash pass only. Never sum the per-pass skipped counts, because the same kept messages recur in later passes and summing double- or triple-counts them. Trashed sender counts may be summed across passes, since trashed batches are disjoint.
- On a Gmail rate-limit error, stop the attempt and report partial progress per account (trashed so far, kept, accounts not started). Do not sleep-and-retry in a loop. When the user asks for a later retry, resume the same pass loop; the scope query naturally excludes mail already trashed.

## Why it's shaped this way

Read this if your Gmail access isn't the Gmail API with these scripts (another connector, an MCP server, a different mail provider). The steps are tuned to Gmail's quota, not to anything magic, so rebuild them from the reasons:

- **Quota is the real budget.** Gmail allows 6,000 quota units per minute per user. messages.list costs 5, messages.get 20, batchModify 50, labels.delete 5. A census that reads every message's headers costs 20 units a message; one that reads one header per sender costs 20 units a sender. Inboxes have far fewer senders than messages, so count by sender.
- **Memoize with a label, then exclude instead of re-labeling.** Stamping a sender's mail with a hidden label takes it out of the next "-has:userlabels" search, so no sender is scanned twice. batchModify is the most expensive call, and most senders have a handful of emails, so hold counted-but-unstamped senders out of the next seed search with -from: and stamp up to 1,000 IDs in one call.
- **Only the seed that named the sender belongs to that sender.** The other seeds in the same list are other people's mail; stamping them under this sender hides those senders from the census.
- **Delete the label to clean up.** Deleting a label removes it from every message in one call. Unstamping every message one batch at a time is wasted quota.
- **Quota is per user.** Separate accounts never compete, so run them at the same time. Workers inside one account share one quota, so pace them against the per-minute limit instead of a fixed sleep.

If your connector has different costs, no bulk label call, or no search operators, redo this math before assuming any of it saves time. A connector that can only fetch messages one by one may make a plain per-message pass the cheaper option.

## Receipt filing method

For filing order-related emails into a Receipts hierarchy (only when asked):

1. Label check: if no Receipts label (or similar) exists on the account, ask the user if they'd like to create one before proceeding.
2. Sort in a temporary document first: group emails by order, identify receipt vs updates. Discard the temp doc after the task is complete.
3. What to keep per order: the order receipt and the last update, plus any intermediary update with interesting information (shipped in two parts, a delay/issue, a partial refund). Trash routine tracking-step noise. If unsure whether a step is important, ask the user.
4. File each order's kept emails under Receipts/<Year>/<Month>, using the year/month the last update for that order was received. For single-email orders, that email's own year/month is the file location.

## Scripts to write (described, not included)

If your environment lets you write and run scripts, these three are worth having. Each is small; the descriptions below are complete enough to implement from scratch.

### 1. Whitelist checker

Purpose: a privacy-preserving list of senders whose mail is never deleted.

- Storage: a plain text file, one entry per line, lines beginning with # are comments. An individual address is stored as the SHA-256 hex digest of the lowercased, whitespace-stripped address, prefixed with "sha256:" — so the file never contains plaintext addresses. A domain wildcard is stored as a line "domain:<domain>" (a bare domain is not sensitive).
- Membership test for an address: lowercase and strip it; it is whitelisted if its sha256: digest line is in the file, OR if any domain: entry equals the address's domain or is a parent domain of it (so domain:example.com also covers mail.example.com).
- Commands to support: add one or more addresses (an argument of the form *@domain adds a domain wildcard instead), remove an address or wildcard, count entries, and check a single address (print true/false). Adding/removing rewrites the file with a short explanatory comment header and entries sorted.
- If the whitelist file does not exist, create an empty one (with the comment header) and carry on; an empty whitelist protects no one.

### 2. Sender census (temp-label memoization)

Purpose: count unlabeled inbox mail per sender with roughly one metadata read per sender instead of one per message.

- For each account, first ensure a hidden label named temp-counting exists (list labels; create it with label list visibility and message list visibility both hidden if absent) and remember its ID. Run accounts at the same time if you can; quota is per user.
- Keep three things per account: the counts per sender, a "pending" set of senders already counted but not yet stamped (with their IDs), and the senders being paged right now.
- Repeat until done: list up to 5 messages matching "in:inbox -has:userlabels", plus "-from:<address>" for every pending or in-progress sender. If none come back, stamp anything pending; if nothing is pending either, the census for this account is finished. Otherwise read the From header of those seeds one at a time (metadata only) until one yields a parseable address (the part inside angle brackets if present, else the whole header, lowercased). Only that one seed belongs to this sender; the other seeds are other senders' mail and must not be stamped with it. List ALL message IDs matching "from:<that address> in:inbox -has:userlabels", 500 per page, and add the seed if it is missing. Record the count and add the sender and its IDs to pending.
- Stamp pending senders with temp-counting in one bulk call once they hold 1,000 IDs or 20 senders, whichever comes first, then clear pending. Stamped mail no longer matches "-has:userlabels", so each sender is scanned once. If no seed has a parseable From, stamp just those unparseable seeds right away and count them under "(unknown)".
- With several workers on one account, claim the seed under a lock so two workers never take the same sender, and page the sender's IDs outside the lock. Pace all calls against the per-minute quota (Gmail: 6,000 units/min per user) instead of a fixed sleep.
- Save progress to a fresh state file per run, named with the date, time and accounts (sender_census_YYYY-MM-DD_HHMM_<accounts>.json or similar). Reusing an old state file double-counts a previous run's data.
- Cleanup, even on failure: delete the temp-counting label. Deleting a label removes it from every message in one call. If a run is killed before cleanup, list labels and delete the leftover label. Do not re-run a full census just to clean up.
- Output: per account, total senders, total emails, and senders ranked by count descending.
- Rate limits: if Gmail returns a rate-limit error, stop every worker on that account, still delete the label, report partial progress, and do not retry in a loop.

### 3. Refresh counts

Purpose: update an existing sender-rankings document after cleanup actions, much cheaper than a full census.

- Input: an account and a document whose sender lines have the form "<count> — <sender address>" (count, space, em dash, space, address), optionally with a totals line of the form "<N> senders, <M> emails" and a trailing section headed "## Dealt with".
- For each sender line, re-query the current count: list all IDs matching "in:inbox -has:userlabels from:(<sender>)" (paging 500 at a time) and count them.
- Rewrite the document: senders with a nonzero count get their new count; senders at zero are removed from the body and appended to the Dealt with section as a struck-through line noting the old count and that they were cleared (preserve previously dealt-with entries already in that section; create the section if missing). Update the totals line with the new sender/email totals and a refreshed timestamp.
- Print each sender's old-to-new count as you go, and a final summary. Stop and report on rate limit, as above.
