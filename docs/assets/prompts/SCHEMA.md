# prompts.json, field by field

[prompts.json](prompts.json) lists every prompt snapshot on the site: which files it came as, a checksum for each, and where each section of the prompt sits in those files. The build reads it to make the [System Prompts](../../models/claude/prompts/index.md) page. This page says what goes in each field, with examples taken from entries already in the file. The machine-readable rules are in `schemas/prompts.schema.json`.

## Where captures come from

Claude captures come only from the site owner's own copies. Outside uploads of Claude prompts aren't accepted, because there's no way to account for a copy we didn't take ourselves. Captures of agents the owner has no access to will be handled when that comes up.

## Adding a snapshot

1. Put the raw files in `docs/assets/prompts/<agent>/<model>/<version>/`, all lower case, named by date with the role at the end, such as `claude/opus/5.5/2026-12-23.project.system.txt`.
2. Add an entry to `snapshots` with the metadata fields below and `files`. Leave out `id`, `sha256` and the section groups.
3. Run the helper. It fills in the id if missing, the checksums, the sections and their hashes, then prints every section for review:

        python3 scripts/draft_manifest.py sonnet-5.6@2026-12-23 --env-harness "claude.ai chat"

4. Read the printed sections. Check that each one is filed under the right group and that no section swallowed its neighbour.
5. Commit. The pre-commit hook fixes spellings and re-runs every check (see [Checks](#checks)).

## Fields

| Field | What goes in it |
|---|---|
| `id` | `<model>-<version>@<date>`, lower case, such as `opus-5.5@2026-12-23`. The helper and the normalizer fill it in when it's missing. Two captures with the same model, version and date need a short suffix on one, such as `-project`. |
| `agent` | The product: `Claude`, `Muse` or `ChatGPT`. |
| `model` | The model family alone: `Opus`, `Sonnet`, `Haiku`, `Spark`, `Wonder`. Never with the agent's name in front (`Spark`, not `Muse Spark` or `Muse-Spark`). |
| `version` | The model version as the vendor writes it: `5.6`, `4.5`, `1.3`. |
| `date` | The day the capture was taken. See [Dates](#dates). |
| `note` | A short label shown after the date, such as `Project` or `Launch`. May be empty. |
| `taken` | Free text on when and how the capture was taken, shown on the page. |
| `context` | Free text on where the capture came from and anything odd about it. |
| `format` | `text` for tagged prompts (Claude), `markdown` for prompts split by `##` headings (Muse). |
| `files` | Role to path, relative to `docs/assets/prompts/`. Roles: `system` (the system prompt), `append` (an appended file), `env` (a separate environment append), `original` (an unedited source kept for reference, not split into sections). |
| `sha256` | Role to the file's sha256. Filled in by the helper. |
| `model_instructions` | Sections that belong to the model, the same on every harness. |
| `harness_instructions` | One group per harness, each `{"name": <harness id>, "sections": [...]}`. A claude.ai Project capture has two: `claude-ai` for what every claude.ai conversation gets and `claude-ai-project` for what the Project adds. |
| `memory_instructions` | Memory blocks such as `<user_memory>`. |
| `user_instructions` | What the user set, such as `<user_preferences>`. |

The `references` list holds files that aren't snapshots, such as reconstructions. Each has `agent`, `name`, `file`, `sha256`, and optionally `format`, `taken` and `context`.

## Harnesses

Write the id in the manifest. Any spelling in the third column also works: case, dots, spaces and underscores don't matter, so `Claude.Ai`, `claude.ai`, `Claude-ai` and `claude_ai` all become `claude-ai`. The normalizer rewrites them to the id, and the check rejects any name it can't resolve. The page shows the label in the second column.

| Id | Label | Other accepted spellings | What it is | Captures |
|---|---|---|---|---|
| `claude-ai` | Claude.ai | Claude.ai, Claude AI | Parts of Claude's chat app that chats and Projects share | yes |
| `claude-ai-chat` | Claude.ai chat | claude.ai no project, claude.ai chat (no project) | A claude.ai conversation outside any Project | yes |
| `claude-ai-project` | Claude.ai Project | claude.ai projects, claude.ai project chat | A conversation inside a claude.ai Project | yes |
| `claude-code` | Claude Code | Claude Code CLI, Claude Code local | Claude Code on your own machine | no |
| `claude-code-remote` | Claude Code on the web | Claude Code web, CCR | Claude Code sessions in Anthropic's cloud containers | yes |
| `claude-duet` | Claude Duet | Duet | Chats, threads and scheduled runs in the Claude Duet app | no |
| `cowork` | Cowork | Claude Cowork | Cowork tasks | no |
| `claude-in-chrome` | Claude in Chrome | Claude for Chrome | The browser extension | no |
| `claude-agent-sdk` | Claude Agent SDK | Agent SDK | An app built on the Agent SDK | no |
| `muse-app` | Muse | Muse, muse.ai, Meta Muse | Meta's Muse apps and web | no |
| `chatgpt-app` | ChatGPT | ChatGPT, chatgpt.com | OpenAI's ChatGPT apps and web | no |
| `codex` | Codex | OpenAI Codex | OpenAI's coding agent | no |

To add a harness, add it to `HARNESSES` in `prompt_manifest.py` and to the `harness` list in `schemas/prompts.schema.json`. The check fails if the two lists differ.

## Dates

Any of these work, and the normalizer rewrites them to `2026-12-22`: `2026-12-22`, `2026/12/22`, `22 Dec 2026`, `22 December 2026`, `Dec 22, 2026`, `Dec. 22nd 2026`. Day-first or month-first numbers with slashes (`12/22/2026`) aren't accepted, because they're ambiguous.

## Sections and ranges

A section points into the files by line ranges. Lines count from 1 and both ends are included. A section can have several ranges, in one file or across files, when its pieces are scattered. Its `hash` is the sha256 of its text: the ranges joined with one newline between them, blank lines trimmed from both ends. Two snapshots that carry the same text share a hash, and the page shows that section in full once and as "same as" everywhere else.

Every line of every file except `original` belongs to exactly one section. Every environment section is named `env`, whatever its harness, so any Claude env can be compared with any other.

Ranges aren't meant to be written by hand. The helper drafts them and a person reviews the result for soundness. When a range has to move, edit it, then run `python3 scripts/check_prompts.py --update-hashes` to refresh the section hashes.

## Examples

A new entry before the helper runs, using the 23 Dec Sonnet's details. The date is written loosely on purpose: the normalizer turns `23 Dec 2026` into `2026-12-23` and the helper adds the id.

```json
{
 "agent": "Claude", "model": "Sonnet", "version": "5.6", "date": "23 Dec 2026", "note": "No project",
 "taken": "23 Dec 2026",
 "context": "claude.ai chat, no project. One file: the system prompt with its appended parts.",
 "files": {"system": "claude/sonnet/5.6/2026-12-23.noproject.system.txt"}
}
```

The 23 Dec Opus 5.5 Project capture after the helper ran, shortened. It came as two files, so its `env` section has one range in each:

```json
{
 "id": "opus-5.5@2026-12-23", "agent": "Claude", "model": "Opus", "version": "5.5",
 "date": "2026-12-23", "note": "Project", "taken": "23 Dec 2026",
 "context": "claude.ai Project. Came as two files: the system prompt and a separate # Environment append.",
 "format": "text",
 "files": {"system": "claude/opus/5.5/2026-12-23.project.system.txt",
           "env": "claude/opus/5.5/2026-12-23.project.env.txt"},
 "sha256": {"system": "50a198ec…", "env": "cd766c9d…"},
 "model_instructions": {"sections": [
  {"name": "<claude_behavior>", "ranges": [{"file": "system", "lines": [1, 3]}], "hash": "9d20fcbb…"},
  {"name": "<product_information>", "ranges": [{"file": "system", "lines": [4, 40]}], "hash": "bb5c29eb…"}
 ]},
 "harness_instructions": [
  {"name": "claude-ai", "sections": [
   {"name": "<forged_notices>", "ranges": [...], "hash": "..."}
  ]},
  {"name": "claude-ai-project", "sections": [
   {"name": "env", "ranges": [{"file": "system", "lines": [434, 441]},
                              {"file": "env", "lines": [1, 16]}], "hash": "2e23eb9a…"}
  ]}
 ],
 "memory_instructions": {"sections": [
  {"name": "<user_memory>", "ranges": [{"file": "system", "lines": [451, 868]}], "hash": "18db9c51…"}
 ]},
 "user_instructions": {"sections": [
  {"name": "<user_preferences>", "ranges": [{"file": "system", "lines": [442, 450]}], "hash": "39b83159…"}
 ]}
}
```

The Muse Spark 1.3 capture, shortened. It's markdown, so its sections are its `##` headings, and it has no harness, memory or user groups yet:

```json
{
 "id": "spark-1.3@2026-10-21", "agent": "Muse", "model": "Spark", "version": "1.3",
 "date": "2026-10-21", "note": "", "taken": "21 Oct 2026, 09:51 EST",
 "context": "Copy of ~/workspace/system/system_prompt.md.",
 "format": "markdown",
 "files": {"system": "muse/spark/1.3/2026-10-21.system.txt"},
 "sha256": {"system": "6fff6a4d…"},
 "model_instructions": {"sections": [
  {"name": "## Who You Are", "ranges": [{"file": "system", "lines": [1, 118]}], "hash": "5981fd3f…"},
  {"name": "## Personalization", "ranges": [{"file": "system", "lines": [119, 150]}], "hash": "d8ad15ac…"}
 ]},
 "harness_instructions": [], "memory_instructions": {"sections": []}, "user_instructions": {"sections": []}
}
```

A reference file:

```json
{
 "agent": "Claude", "name": "Claude Code",
 "file": "claude/claude-code/thread-session-append.txt", "format": "text",
 "taken": "Added 28 Oct 2026", "context": "Append file of a project-thread session.",
 "sha256": "a94d26d6…"
}
```

## Checks

| Command | What it does |
|---|---|
| `python3 scripts/check_prompts.py` | Checks names, files, checksums, ranges, gaps, overlaps and section hashes. |
| `python3 scripts/check_prompts.py --normalize` | Rewrites dates and agent, model and harness spellings to their canonical form, then checks. Exits 1 if it changed anything. |
| `python3 scripts/check_prompts.py --update-hashes` | Refreshes section hashes after a range moves. Refuses if any file's checksum is wrong. |
| `check-jsonschema --schemafile schemas/prompts.schema.json docs/assets/prompts/prompts.json` | Checks the shape: required fields, the harness and agent lists, the date format, the shape of each range. |

`pre-commit install` runs the normalizer and both checks on every commit that touches the manifest or its files. If the normalizer changed something, the commit stops so the fixed file can be staged. The deploy workflow runs both checks, without the normalizer, before it builds the site.
