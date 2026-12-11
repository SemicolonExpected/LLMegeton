---
name: cross-agent-comparisons
description: Log different agents' outputs on the same test (by default, ID-challenge guesses) into one shared store so they can be compared side by side. Use when the user asks to compare agents, log an agent's guess, or set up or add to the shared comparison store.
metadata:
  version: "1.0.1"
---

# Cross Agent Comparisons

Different agents (any model, any harness) log their answers to the same test into one shared store, so results sit side by side instead of in separate chats. The default comparison is ID challenges; other comparisons get their own tables in the same store. [spec 1]

How to read the tags: [spec N] = the user's SPECS.md, section N (SPECS.md wins over this file). [user's rule] / [user's hunch] = the user said it. [checked] = the author confirmed it, with the date. [Muse's claim] = Muse stated it about its own platform; not checked. [author's call] = a choice made in this revision, open to the user's veto. Each rule says why, because the agent reading it never saw the chats behind it. [design principle 23]

## Where things are

- `schema.json`: every table and field name. The one source; don't copy field lists from anywhere else.
- `bin/cac.py`: register an agent-session, log a guess, push the outbox, check the install. Python 3 standard library only. Run `cac.py --help`.
- `adapters/`: what differs per harness (CLI path, status strings, tool names, value encoding). `adapters/README.md` says how to write one.
- `INSTALL.md`: setting up the store. `CHANGELOG.md`: versions, and how v1 differs from Muse's original.
- Config lives outside the skill folder (`$CAC_CONFIG_DIR`, default `~/.config/cross-agent-comparisons/`): `store.json` (shared ids), `agent.json` (this agent's registrations), `outbox.jsonl` (everything this agent sent). Skill folders can be read-only (claude.ai skill cards) or replaced on update (plugins), so nothing is written there. [author's call]

## When this triggers

- The user asks to compare agents, log a guess, or set up or extend the store.
- After an ID challenge, offer once to log the guess, only if the store is installed (`cac.py check-install`). If it isn't, offer to install it; don't log anywhere ad hoc, because a copy other agents can't see defeats the comparison. [Muse's design, kept]

## Rules

Shared rules below are repeated here so the skill works alone; ignore any your harness already enforces. [design principle 18]

1. **Append only.** Never edit or delete a row (one exception: the user fills in Verdict later, rule 2); corrections go in Notes or in a new row that points to the old one. Why: the user's standing rule for shared docs is append, keep older versions, never silently overwrite. Notion doesn't enforce it, so every agent must. If you see an edited or deleted row, note it and tell the user. [spec 8, user's rule]
2. **Verdicts are the user's.** Only the user sets correct / incorrect / kinda, from ground truth. Agents never grade their own or each other's guesses, and never work a verdict out from a reveal; an agent may type one only when the user states that verdict for that row in their own words. A guess stays verdict-empty until then. `kinda` needs Notes saying in what way. The scripts have no verdict option. [spec 2] The verdict is the one field filled in on an existing row, by the user only; everything else stays append-only. [v1 default] Muse's version also let "the agent running the comparison" set it after the reveal; v1 doesn't, because that is looser than spec 2.
3. **Image names only.** Never the image, an upload, a path or a link; photos are never shared or published. The script refuses anything with a slash or a URL scheme. [specs 2, 8]
4. **One Agents row per agent-session (chat).** Each chat has its own transcript, and the transcript shapes the guess. [spec 3]
5. **The row's own id is the identity.** Name + agent id is not unique: the user's hunch is that agent ids get reused across accounts on the same model and harness (dogfood agent ids), so two rows with the same name and agent id may be two agents. Never merge or look up rows by name alone; use the row id stored in `agent.json`. [spec 3; the dogfood reuse is the user's hunch]
6. **Register once, checked against the shared store.** Before creating an Agents row, query the store for the same Name + Agent id + Account. The local `agent.json` only knows this harness. `register-agent` refuses to create until you pass `--store-checked none` or the row id you found. [specs 3, 5; Account is a v1 default: the spec's audit item 4 keys on it, though spec 3's field list leaves it out]
7. **"Not found" is not "doesn't exist".** You may lack access to part of the store. Before creating anything that should be unique (an Agents row, the store itself), ask the user if a search found nothing. [author's call, approved in chat]
8. **Read back before saying it's saved.** Fetch the new row and check its title and properties. If a write fails in a way that may have applied (timeout, unclear error), search for its Entry id before any retry; never resend blind. [Muse's rule, kept; Entry id: author's call]
9. **Aliases are the user's.** Agents never invent them. Outside the user's private space, refer to agents by alias only, never by chat name or agent id. [spec 4]
10. **One store, chosen once.** Never switch stores silently. [Muse's rule, kept]
11. **Say so plainly.** If your harness can't reach the store, say which step fails and stop; don't build a private copy. [spec 7, design principle 13]
12. **No credentials** in config, rows or this folder. Access goes through each harness's own connector; the scripts refuse config keys that look like secrets. [Muse's rule, kept; check: author's call]

## Logging a guess

Inputs: image name, agent, guess. The date defaults to today in the store's time zone (`store.json`), because cloud harnesses often run on UTC and would log the wrong day near midnight. [spec 5; time zone: author's call]

Use the strongest way your harness allows, and step down only when the one above it is unavailable: [design principle 2]

1. **Direct:** your adapter can run a CLI (`kind: cli`). `cac.py append-identification <image-name> self "<guess>"` queues it in the outbox and sends it.
2. **Outbox + your own tool:** your harness writes through tool calls (`kind: mcp`, e.g. Claude with a Notion connector). The same command prints the exact arguments; make the call yourself, fetch the row back, then `cac.py mark-sent <entry-id> --row-id <id> --verified`.
3. **No shell at all** (e.g. claude.ai chat): build the row by hand from `schema.json`, with a fresh UUID as Entry id, and follow your adapter's recipe (`adapters/claude-notion-mcp.md` for Claude).
4. **Manual:** nothing of yours can write to the store. `--adapter manual` prints the row for the user to add.
5. **Stop and tell the user** which step fails and what would fix it.

Use `--dry-run` to see the exact payload; it writes nothing anywhere. Register first with `cac.py register-agent` (rule 6).

Batch alternative: log guesses later instead of at answer time, reusing the transcript text so the guess is written once. See `cron-batch-upload-template.md`; fill in every placeholder from your own install before scheduling it.

## Adding a comparison table

Ask the user first whether to set it up in the shared store. If yes: agree the fields with them, add the table to `schema.json` (raise `schema_version`; add only, never rename or remove), keep the Agents relation and the append-only rule, create it, and record its id in the store manifest. [spec 6]

## Harness-dependent parts

These differ per harness and live in an adapter or in your config, never in the core: CLI name and path, status strings, auth flow, tool names, value encoding, where the agent id comes from, where config can be written, and skill metadata (Muse uses `skill.yaml`; Claude uses this file's front matter). Translate anything not covered to your harness's equivalent, and tell the user about anything that doesn't translate. [spec 7]
