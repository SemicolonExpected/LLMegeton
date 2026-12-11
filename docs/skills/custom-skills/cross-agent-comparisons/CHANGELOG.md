# Changelog

Versions follow semver (MAJOR.MINOR.PATCH):

- **Patch (1.0.x):** fixes and wording; no change to `schema.json` or to what agents write.
- **Minor (1.x.0):** new features or new optional fields, added only (existing columns never renamed or removed).
- **Major (2.0.0):** a breaking change to the store, such as renaming or removing a column. Bump `schema_version` in `schema.json` too, and give INSTALL's migration step the way across.

The version lives in `SKILL.md` front matter (`metadata.version`), `schema.json` (`skill_version`) and `MANIFEST.txt`. Change all three together, add an entry here, and tag the release `cross-agent-comparisons-vX.Y.Z`. Why: the same skill runs on more than one agent, and the shared store has to match what each agent's copy writes. A store's manifest page records `schema_version`, so an agent can tell when its copy is out of step.

## 1.0.1 (2026-12-11)

Patch. One-line reason: script output must not carry follow-up commands, because a safety filter flags tool output that instructs the agent.

- `bin/cac.py` (CLI path only): the success print now reports the Entry id and row id with an unverified status and no follow-up command; the unknown-outcome error now reports the Entry id, that no row id was parsed, and the error text, with no follow-up command. Verification stays in SKILL.md rule 8, read from the skill, not issued by the script. No change to `schema.json` fields, `schema_version` (still 1), encoding, or what agents write. The MCP/manual branch is unchanged.
- Adds `cron-batch-upload-template.md` (documentation only, no user values, listed in `MANIFEST.txt`, pointed to from SKILL.md): a general scheduled batch-upload template for other agents, with placeholders for store, transcript, agent row, time zone, and schedule, dedupe-first and verify-each-row steps, and silent-if-nothing-new reporting.

## 1.0.0 (2026-12-11)

First release. A revision of the user's Cross Agent Comparisons skill, first drafted by Muse.

### Changed from Muse's draft

- One harness-neutral script (`bin/cac.py`, Python standard library) replaces the two bash scripts. Field names come from `schema.json`.
- Harness-specific parts (CLI path and status strings, tool names, write format, where the agent id comes from) moved into adapter files. Ships with adapters for Muse's `notion-cli` and Claude's Notion connector, plus a contract for writing more.
- Register-once is checked against the shared store, not only a local file. The match is on the exact name, agent id and account, never a substring of the name.
- The connection check must positively read "connected"; an empty or unknown reply fails.
- Install asks which store before checking that store's dependencies. It first checks whether a store already exists, cheapest check first, and never decides "absent" from an empty search.
- Dates use the store's time zone, not the harness clock.
- Each write gets a client-made Entry id and goes through a local append-only outbox, so a timed-out write is looked up before any retry.
- Config (`store.json`, `agent.json`) lives outside the skill folder; keys that look like secrets are refused.
- The identity field is named agent id (the user's spec first said session id).
- Every rule states its reason and where it came from.

### Defaults chosen for 1.0.0

- **Verdict:** set by the user only. An agent types one only when the user states it for that row in their own words. Muse's draft also let the comparing agent set it after the reveal.
- **Verdict vs append-only:** Verdict is the one field filled in on an existing row, by the user. Everything else is append-only.
- **Account:** added to the Agents table, because the spec's register-once check keys on it.
- **Entry id:** added to Agents and Identification, for safe retries.
- **Image name** is the Identification table's title column, as in Muse's draft.

### Not checked yet

- The Muse adapter's write format, search and query tool names, and row-id pattern. Muse confirms them with `describe-tool` before its first real row (INSTALL step 5).
- Where each harness reads its agent id, except Claude Duet (transcript id / container id).
