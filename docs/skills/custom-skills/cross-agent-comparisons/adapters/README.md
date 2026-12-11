# Adapters

An adapter fills in the parts of the skill that differ by harness or store (the "madlibs"). The core, `bin/cac.py`, never names a harness, tool or CLI; it reads them from here. Why: the same rows must be writable by any agent, and the user confirmed per-harness adapters fill these slots. [design principles 1, 3, 14; user, Dec 10]

Pick one with `--adapter <name>` or `"adapter"` in `agent.json`. With none set, the core uses `manual` (prints the row for a person or the agent to enter).

## Kinds

- `cli`: the core runs a command itself (Muse's `notion-cli`).
- `mcp`: the agent's own tool makes the call. The core queues the entry and prints `{"entry_id", "send_with", "arguments"}`; the agent calls `send_with` with `arguments`, reads the row back, then runs `cac.py mark-sent <entry_id> --row-id <id> --verified`.
- `manual`: like `mcp`, but a person adds the row.

## Slots

| Slot | Kinds | What it holds |
|---|---|---|
| `adapter`, `kind`, `about` | all | Name, kind, and a plain sentence on how this harness reaches the store. |
| `cli.candidates` | cli | Paths tried in order; `$VAR` entries come from the environment. First executable wins. |
| `status.argv`, `status.connected_regex`, `status.not_connected_regex` | cli | Positive connection check. The not-connected pattern is tested first, because "not_connected" contains "connected". Silence or anything unmatched fails. |
| `authorize`, `describe`, `call` | cli | argv templates. `{tool}` and `{json}` are filled by the core. |
| `tools.create/fetch/search/query` | cli, mcp | The store's tool names. Never guess them: read them from the harness. |
| `encoding` | all | `flat` (plain strings and arrays; dates as `date:<Prop>:start`) or `api` (Notion REST shapes). Confirm with the create tool's own schema before the first real write. |
| `parent_key` | all | What the create call's parent takes (`data_source_id` or `database_id`). |
| `row_id_regex` | cli | Pulls the new row's id from the CLI's output. If it doesn't match, the write is recorded as `unknown`, never retried blind. |
| `agent_id_source`, `config_dir`, `platform_files` | all | Notes for the agent: where its agent id comes from (for Claude Duet, the transcript id / container id), where config can live, and harness files the skill needs (Muse: `skill.yaml`). |
| `tests` | cli | Status replies with the expected verdict. `cac.py selftest` runs them. |
| `*_status` | all | Whether a value is checked (with date and how) or a hunch. |

## Writing a new adapter

For a git + CSV/JSONL store, Google Sheets, Airtable or another harness:

1. Copy the closest JSON file and rename `adapter`.
2. Fill each slot from what the harness or store itself shows (a tool list, `--help`, a tool's input schema). Mark each value checked or hunch, with the date. [design principle 23]
3. No credentials in the file or in config: tokens stay in the harness's own connector or keychain. The core refuses config keys that look like secrets.
4. `cac.py selftest --adapter <name>`, then a `--dry-run` of each write. Gate on the test, not on the model or store name. [design principle 4]
5. If the store has no notion of relations, store the Agents row id as text in the Agent column; the outbox and `schema.json` don't change.
