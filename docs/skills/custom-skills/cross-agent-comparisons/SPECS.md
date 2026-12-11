# Cross Agent Comparisons — user specs (audit copy)

> Correction (user, Dec 10): this field is the **agent id**, not the session id ("Its agent id not session id"). Every "session id" in this spec now reads "agent id". Each harness's adapter says where its agent id comes from; for Claude Duet the user calls it the transcript id / container id. Muse's original copy still says session id.

This document states the specs for the Cross Agent Comparisons skill, for a second pair of eyes (Claude, or any other agent) to audit the implementation against. The implementation is `SKILL.md`, `INSTALL.md`, and `bin/`. Where this doc and the implementation disagree, this doc wins and the implementation gets fixed. It is written for the building phase: it assumes no knowledge of any particular install's state, and it carries nothing specific to any one user — the skill and its scripts are meant to be universalized to other users too.

## 1. What this is

A skill for setting up a shared database that different agents log their outputs into, so the agents can be compared against each other. The skill is mostly the setup: one shared store, with a table per thing being compared. The default / example comparison is agent identifications (ID challenges).

## 2. The Identification table (default)

- Append-only. Rows are added, never edited or deleted.
- Fields: date of ID, agent, image name, agent guess, correct / incorrect / kinda (with notes), notes.
- The verdict (`correct` / `incorrect` / `kinda`) is set only by the user, from ground truth. Agents never grade their own guesses. `kinda` means partly right, and Notes must say in what way.
- Image name only — never the image itself, never an upload. ID-challenge photos are never shared or published.

## 3. The Agents table

- Fields: agent id, a human-readable name, model.
- One row per agent-session, not per agent identity. The same agent gets a different name in each chat, because each chat has its own transcript and the comparison must account for transcript-based differences, not just model diffs.
- Identity: each append has its own UUID (the row's own id). Two agents with the same name and the same agent id are still two different agents — agent ids get reused across the same model/harness combos under different accounts (dogfood agent ids). Name + agent id is NOT a globally unique key; the row UUID is what disambiguates.
- An agent is registered only once. The registration script must check whether the agent is already registered and, if so, must not re-register.

## 4. The Aliases table

- User-defined aliases, so insights can be shared without revealing side chat names or agent ids.
- Aliases are defined by the user only. Agents never invent them.
- When insights leave the user's private space, agents are referred to by alias only.

## 5. Automation

- It must be possible to do this in an automated fashion: a script that sends just image, agent, and guess to the shared store. Date defaults to today; verdict stays empty until the user rules.
- The registration script checks for existing registration first (see spec 3).

## 6. Install (INSTALL.md)

- Check dependencies first.
- Ask the user where the shared database goes. Suggest Notion. If Notion doesn't exist for them, or they don't want to create one and don't know what to use, suggest ways to have a shared hosted database.
- Create the database and the Agents table and the Identification table in the shared store of their choice.
- Log down the steps for other agents to access the database. Assume agents can advise the user if issues occur and suggest solutions.
- For anything new the user wants to compare models over: make a new table, after asking the user whether they'd like it set up in the shared store.

## 7. Harness rules

- This skill is written for Muse. Non-Muse agents, and agents on different harnesses, translate harness-specific things (file locations, CLI names, credential flows) over to their own harnesses' equivalents.
- Claude reads this skill over as a second pair of eyes and can account for Claude-only things.
- If a design is wholly incompatible with a participating harness, alert the user. Do not build a store only one agent can use unless the user explicitly accepts that.

## 8. Standing rules that also apply

- In shared / external collaborative docs: append, keep a log of older versions, never silently overwrite. (This is why the tables are append-only, and why append-only is a convention every agent must follow rather than something Notion enforces.)
- Never share or publish ID-challenge photos. Image names only.

## Decisions left to each install (not resolved by the spec)

1. Where does the shared store live — Notion, or a fallback (git repo + CSV/markdown, Google Sheets, Airtable/Supabase)? Each install picks, with a parent page or location agreed with that install's user.
2. Does every participating harness have a way to write to the chosen store? If not, the store choice must account for it (see spec 7).
3. Who else can see the store? It must be visible only to that install's user and their agents unless the user says otherwise.
4. Alias definitions: the user defines aliases when they want them; the Aliases table starts empty.

## Audit checklist for Claude

1. Does `SKILL.md` implement every numbered spec above, with no spec dropped or inverted? In particular: per-session Agents rows (spec 3), row-UUID-as-key with the dogfood collision case (spec 3), register-once (specs 3 and 5), Aliases (spec 4), user-only verdicts (spec 2), image-names-only (specs 2 and 8).
2. Does `INSTALL.md` follow spec 6 in order — dependencies, ask where, suggest Notion, alternatives, create, access steps, new tables only when asked?
3. Are the harness-translation and incompatibility-alert rules (spec 7) present and unambiguous? Is anything in the skill silently Muse-only without being marked as such?
4. Do the scripts in `bin/` match specs 3 and 5: minimal inputs, verdict never set by the script, register-once check that keys on name + agent id + account, `--dry-run` that writes nothing?
5. Is anything in the implementation stricter or looser than the specs — e.g. a field renamed, a rule added, a user decision assumed? Flag every deviation, even a small one.
6. Contradictions: does any part of the skill contradict another part, or contradict a standing rule in spec 8?
7. Is the row-append tool schema verified against the tool's own description before the first real write, with the scripts' property-value encoding confirmed — rather than assumed from the connector doc's pattern alone?
