---
name: email-cleanup
description: Bulk Gmail inbox cleanup — census unlabeled-inbox senders, classify them as promo / order-account / correspondence, then trash, label, or archive in bulk under standing guardrails (never starred, never labeled, never whitelisted, never order/account mail, never gift-card mail). Includes category/age sweeps in bounded passes. Use for "clean up my email", "delete emails from X", inbox organizing, and sender-census requests, when you can run Python against the Gmail API. If you can't run scripts, or your mail access is a connector the scripts can't use, use email-cleanup-instructions instead.
---

# Email Cleanup

The logic is built around Gmail: its search operators, its bulk label calls and its per-user quota. With another mail provider or connector, check "Why it's shaped this way" against what yours can do before assuming any of it saves time.

## Purpose

Bulk Gmail inbox cleanup across one or more accounts: count emails per sender, classify senders as promo / order-account / correspondence, and trash, label, or archive in bulk while respecting the standing delete scope and whitelist below.

## Setup

The bundled scripts talk to the Gmail API directly (Python 3, `google-api-python-client` and `google-auth-oauthlib`).

1. Create a Google Cloud project, enable the Gmail API, and create an OAuth desktop-app credential; save it as `credentials.json` next to the scripts (or point `GMAIL_CREDENTIALS` at it).
2. On first run each account opens a browser consent flow and caches a token file (`token-<account>.json` beside the scripts, or set `GMAIL_TOKEN_DIR`). Request the `gmail.modify` scope (read + label + trash; not permanent delete).
3. Accounts are identified by email address on the command line. If your agent environment already provides Gmail access through its own connector/MCP/tools, you may use that instead of the scripts — the workflow, queries, and guardrails below are the skill; the scripts are one implementation.

Never print tokens or credentials.

## Tooling (scripts/)

- `scripts/sender_census.py` — temp-label memoization census of unlabeled-inbox senders (O(senders) metadata reads instead of O(messages)). Usage: `sender_census.py [--workers N] <email> [<email> ...]`. Accounts run at the same time; `--workers N` runs N workers per account (default 1), paced under the per-user quota. Each run writes a fresh state file (`sender_census_YYYY-MM-DD_HHMM_<accounts>.json` in the working directory, or `$EMAIL_CLEANUP_STATE_DIR`) so reruns never double-count. Prints a ranked sender list per account.
- `scripts/refresh_counts.py` — refresh an existing rankings doc by re-querying each listed sender's current count. Usage: `refresh_counts.py <email> <doc-path>`. Cheaper than a full re-census after cleanup actions; zero-count senders are struck through into a "## Dealt with" section.
- `scripts/whitelist.py` — hashed sender whitelist (SHA-256 of the lowercased address, plus `domain:<dom>` wildcards covering subdomains). `check <addr>` / `add <addr>...` (`*@domain` adds a wildcard) / `remove <addr>` / `count`. Delete steps call `check`, or import `is_important(addr)` in a script of your own; none of the bundled scripts delete. Data lives in `$EMAIL_CLEANUP_WHITELIST`, or `scripts/whitelist.txt` beside it if that isn't set — supply your own. If the file is absent, `whitelist.py` creates an empty one (nothing whitelisted).
- `scripts/gmail_client.py` — thin Gmail API wrapper used by the other scripts (list/get/batchModify/labels/trash, with rate-limit detection).

## Parallelism

If you can run work concurrently (spawn at least one subagent, task or thread, or run several processes), read `parallelism.md` before a census or cleanup. For more than one inbox, run one census per account at the same time; Gmail's quota is per user, so the accounts don't compete.

## Key query patterns

Scope first, then act. The default delete scope is:

```
from:<addr> in:inbox -has:userlabels -is:starred
```

plus whatever sender/subject/category criteria the task adds (e.g. `category:promotions older_than:7d`).

- Bulk sender/subject scan: list message IDs for the scope query (500 per page), then fetch `From`/`Subject` metadata only for that bounded batch — never for the whole match set up front (see bounded passes).
- Trash in chunks of at most 100 message IDs per call (Gmail `messages.trash` per ID, or `batchModify` adding `TRASH`).
- Label + archive: `batchModify` with `addLabelIds: ["<label-id>"]`, `removeLabelIds: ["INBOX"]`, up to 1000 IDs per call.
- Create labels nested with `/` (e.g. `Finance/Tax Related`). Always list labels first and reuse an existing one — never create duplicates.

## Workflow

1. Census (only if sender counts are unknown/stale): run `sender_census.py`. It deletes its `temp-counting` label when it finishes or stops; a run that is killed outright does not. After such a run, list labels and delete any leftover `temp-counting` label (deleting a label strips it from every message). Do not re-run a full census just to clean up. Note: if cleanup actions have already been taken against a known sender list, do not re-census — subtract the moved/trashed counts from the existing document, or use `refresh_counts.py`.
2. Classify before deleting: sample ~10–15 subjects per sender; split order/account (keep) from promo/newsletter (deletable). Keep a `sender-classification.md` note if classifications are reused across sessions.
3. Guardrails on every bulk delete: whitelist check (`whitelist.py check` / `is_important()`), `-is:starred` and `-has:userlabels` in the query, order/account sender exclusion (Operating Rule 3), gift-card subject exclusion (Operating Rule 7), trash only.
4. Report: counts trashed/labeled/archived per sender, per account, plus kept counts by reason (deduplicated — see bounded passes).

## Bulk category cleanup (bounded passes)

For a category/age sweep (for example promotions older than a week) across one or more accounts:

- Do not list every matching ID first and then fetch metadata message by message to check senders. That burns the Gmail request budget before anything is trashed, and a rate limit then aborts the whole attempt with zero progress.
- Work in bounded passes per account instead. Each pass lists one batch (up to 500) for the scope query, fetches sender/subject metadata for just that batch, filters it (whitelist, the order/account sender prefixes in Operating Rule 3, and any subject containing "gift card" (case-insensitive) unless the user explicitly asked to include gift-card mail), and trashes the survivors. Trashed mail leaves the scope query, so the next pass surfaces the next batch.
- Stop an account when a pass trashes 0. The remainder is kept-only mail (whitelisted, gift-card, or otherwise excluded) that will reappear in every further pass. Do not run extra confirmation passes over it; they only re-read the same kept set and waste quota.
- Count kept mail by distinct message ID across passes, or report it from the final zero-trash pass only. Never sum the per-pass skipped counts, because the same kept messages recur in later passes and summing double- or triple-counts them. Trashed sender counts may be summed across passes, since trashed batches are disjoint.
- On a Gmail rate-limit error (HTTP 429 / `rateLimitExceeded` / `userRateLimitExceeded`), stop the attempt and report partial progress per account (trashed so far, kept, accounts not started). Do not sleep-and-retry in a loop or delegate a retry in the same attempt. When the user asks for a later retry, resume the same pass loop; the scope query naturally excludes mail already trashed.

## Why it's shaped this way

Read this if your Gmail access isn't the Gmail API with these scripts (another connector, an MCP server, a different mail provider). The steps are tuned to Gmail's quota, not to anything magic, so rebuild them from the reasons:

- **Quota is the real budget.** Gmail allows 6,000 quota units per minute per user. messages.list costs 5, messages.get 20, batchModify 50, labels.delete 5. A census that reads every message's headers costs 20 units a message; one that reads one header per sender costs 20 units a sender. Inboxes have far fewer senders than messages, so count by sender.
- **Memoize with a label, then exclude instead of re-labeling.** Stamping a sender's mail with a hidden label takes it out of the next "-has:userlabels" search, so no sender is scanned twice. batchModify is the most expensive call, and most senders have a handful of emails, so hold counted-but-unstamped senders out of the next seed search with -from: and stamp up to 1,000 IDs in one call.
- **Only the seed that named the sender belongs to that sender.** The other seeds in the same list are other people's mail; stamping them under this sender hides those senders from the census.
- **Delete the label to clean up.** Deleting a label removes it from every message in one call. Unstamping every message one batch at a time is wasted quota.
- **Quota is per user.** Separate accounts never compete, so run them at the same time. Workers inside one account share one quota, so pace them against the per-minute limit instead of a fixed sleep.

If your connector has different costs, no bulk label call, or no search operators, redo this math before assuming any of it saves time. A connector that can only fetch messages one by one may make a plain per-message pass the cheaper option.

## Operating Rules

1. Default delete scope: unstarred, inbox, no user labels, not order/account related, not whitelisted. NEVER delete a starred email under any criteria.
2. Trash, never permanent delete — everything stays recoverable for 30 days.
3. `receipts@`, `orders@`, `bookings@`, `billing@`, `payments@`, `security@`, and `alerts@` senders are always order/account related. More generally: receipts, order confirmations, shipping/tracking, billing/payments, bank/financial alerts, security alerts, and account notices (password, verification, terms, membership) are excluded.
4. When the account is ambiguous (user didn't say which inbox), ask — don't guess.
5. Star colors are distinguishable (`YELLOW_STAR`, `RED_STAR`, …) but every starred message also carries `STARRED`, so `-is:starred` covers them all.
6. Check the label list before creating any label; create only when it doesn't exist.
7. NEVER touch Amazon gift card emails in any way — no trashing, no filing, no labeling, no moving, ever. They represent money received. Only touch them if the user explicitly says to, naming gift cards directly.

## Receipt Filing Method

For filing order-related emails into a Receipts hierarchy (only when asked):

1. **Label check:** If no `Receipts` label (or similar) exists on the account, ask the user if they'd like to create one before proceeding.
2. **Sort in a temp doc:** Use a clean temporary document for initial sorting (group emails by order, identify receipt vs updates). Discard the temp doc after the task is complete.
3. **What to keep per order:** Keep the order receipt and the last update. Also keep any intermediary update with interesting information (e.g. shipped in two parts, a delay/issue, a partial refund). Trash the routine tracking-step noise. If unsure whether a step is important, ask the user.
4. **File location:** File each order's kept emails under `Receipts/<Year>/<Month>`, using the year/month the last update for that order was received. Create nested labels with `/` (e.g. `Receipts/2026/10`). For single-email orders, that email's own year/month is the file location (it is technically the last update).
