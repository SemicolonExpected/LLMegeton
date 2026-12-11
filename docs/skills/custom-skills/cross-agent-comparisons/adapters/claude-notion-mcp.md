# Claude + Notion connector

How a Claude agent writes rows when it reaches Notion through its connector tools, not a CLI. Tool names are the part after the last `__` (checked in a Claude Duet session, 2026-12-10). Other Claude surfaces may differ: use the names your tool list shows.

## With a shell (Claude Code, Duet threads)

1. Find the tables: read `store.json` (ids), or search for the page `cross-agent-comparisons manifest` with `notion-search` and read it with `notion-fetch`.
2. `notion-fetch` the Agents and Identification databases first. The create tool asks for this, and it gives each table's `collection://` data source id and its exact column names. Compare the columns to `schema.json`; stop and tell the user if they differ.
3. Register once: query Agents with `notion-query-data-sources` (or `notion-search`) for your exact name + agent id + account. Then `cac.py register-agent --name ... --model ... --agent-id ... --account ... --store-checked none|<row id> --adapter claude-notion-mcp`.
4. Log a guess: `cac.py append-identification <image> self "<guess>" --adapter claude-notion-mcp`.
5. Each write prints `send_with` and `arguments`. Call `notion-create-pages` with those arguments as given, checking that `parent` is `{"data_source_id": "<id from step 2>"}`. If `store.json` held a different id (such as the database page id), use the data source id instead.
6. Read the row back (`notion-fetch` on the returned page, or query by Entry id). Then `cac.py mark-sent <entry_id> --row-id <page id> --verified`.
7. If the call errors or times out, don't resend. Query by Entry id: found → `mark-sent`; not found → `cac.py mark-failed <entry_id> --kind definite`; can't tell → `--kind unknown` and tell the user.

## Without a shell (claude.ai chat)

Same steps by hand, from `schema.json`:

- Build the properties yourself: text values as strings, `"date:Date of ID:start": "YYYY-MM-DD"` with `"date:Date of ID:is_datetime": 0`, the Agent relation as an array with your Agents row URL, and a new UUID in `Entry id`.
- Never write `Verdict`. Leave it empty.
- With no disk, there's no outbox: before each create, query by Entry id so a retry can't duplicate a row, and tell the user each row you added.
- Get the date in the store's time zone from the manifest, not your own clock's zone.
