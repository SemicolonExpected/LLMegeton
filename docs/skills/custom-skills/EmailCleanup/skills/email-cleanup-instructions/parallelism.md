# Parallelism

Read this only if you can run work concurrently: spawn at least one subagent, task or thread that works while you do, or run several processes at once. If you can't, skip it; the rest of the skill works serially.

## Cheap and expensive workers

A worker costs two things: what it takes to start (brief cost) and what it burns while working (run cost).

- **Cheap:** a thread or process inside a script. No tokens, near-zero start, shares the parent's credentials. A specialist agent that already exists and only needs a one-line ask is also cheap.
- **Expensive:** a fresh agent session. It has to read the skill, the brief and the guardrails before it does anything, and it reasons in tokens the whole way. Fork-style children (they inherit the whole conversation) are cheap to brief and expensive to run. Cold children are the reverse.

The split that matters here: most of this skill is mechanical (list IDs, stamp labels, trash by query), and mechanical work belongs to cheap workers. The only part that needs judgment is classification, sampling subjects and calling a sender promo or order/account. That is the only part worth an expensive worker.

When it is worth it:

- Three inboxes, one census each. Gmail quota is per user, so the accounts don't compete. Run one census process per account. Always worth it, and it costs nothing.
- Classifying 1,400 senders. Judgment per sender, and the senders are independent. Worth splitting across agent workers.
- Trashing one sender with 6,500 messages. One query, seven `batchModify` calls. Splitting one sender across workers buys nothing; the calls are already batched.

When it isn't:

- The whole job fits in the parent's next few minutes. A worker's start-up alone eats that.
- Each worker would get a handful of items. The brief is longer than the work.
- The workers would share one account's quota and it is already saturated (below).

## Picking n

Upper bounds, before any preference:

1. **Work units.** n ≤ m, where m is the number of independent units. Pool the one-off senders (1–5 emails each) into one unit, since classifying one from a single subject line is trivial and briefing a worker per one-off is absurd. So m is the number of big senders plus one.
2. **Quota.** Workers in one account share 6,000 units/min. If the serial run is already near the quota floor, more workers only buy rate-limit errors. Agent workers spend most of their time thinking, not calling Gmail, so this bound bites mostly for script workers.
3. **The parent's attention.** Every worker reports back and gets merged. Past a dozen or so, merging is its own job.

Inside those bounds, n trades tokens for time. Let W be the serial work time, s the cost to start one worker (in time), and c its cost in tokens. With workers started in parallel:

    time(n) ≈ s + W/n
    tokens(n) ≈ n·c + work tokens   (the work tokens don't change with n)

The saving from adding the nth worker is W/(n−1) − W/n = W/(n(n−1)), which shrinks fast. Doubling from 4 to 8 workers saves W/8; from 8 to 16 saves W/16 and costs eight more briefs. If workers have to start one after another, time(n) ≈ n·s + W/n, which bottoms out at n ≈ √(W/s): past that, more workers make it slower.

So even for a user with tokens to burn, n stops paying once W/(n(n−1)) is smaller than s. Cheaper workers (small s, small c) push that n higher; nothing pushes it past m.

The usual inbox has a long tail of one-offs and a few dozen big senders. A good default: one worker for the pooled one-offs, one per batch of big senders, n small (2–4). An archive being culled, where every sender has a hundred-plus messages, is the case that earns a larger n.

## Splitting the work

- Partition by sender, never by message. Each sender belongs to exactly one worker, so no two workers act on the same mail.
- Every worker gets the full guardrails (whitelist path, starred/labeled exclusion, order/account prefixes, gift-card rule, trash only). Briefing a worker with the gist of the rules is how gift-card mail gets trashed.
- Workers report counts per sender; the parent sums them. Trashed counts sum safely across workers because the partitions are disjoint.
- On a rate limit, every worker on that account stops and reports partial progress, same as the serial rule.

## Asking the user

Before spawning expensive workers, suggest an n with the trade in one or two lines: roughly how much faster, roughly how many more tokens. Say which bound set the n. The user decides what they care about.

Offer a standing answer as one option, in their own usual phrasing, not a stock "don't ask again" (if they say "just send it", the option reads "just send it from now on"). Keep their answer and stop asking.

## What parallelism needs from the agent

- Spawning, or concurrent processes.
- Workers that can reach the same Gmail account. A worker that doesn't inherit the parent's connector or credentials can't do this job, however cheap it is.
- A way for workers to report back that the parent can read.
- Work that partitions cleanly. Sender partitions here are disjoint by construction.
