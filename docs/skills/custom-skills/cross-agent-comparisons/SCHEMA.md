# Cross Agent Comparisons: schema

What the shared store holds, in words. `schema.json` is the machine-read source the scripts load; this file explains it. If the two ever disagree, `schema.json` wins and this file gets fixed. Types are Notion property types; another store maps them to its nearest equivalent. Examples use dummy values. [design principles 22, 24]

Origin tags: [spec N] = the user's SPECS.md section N. [author's call] = added in the Dec 10 revision. [v1 default] = shipped in 1.0.0 as the default (CHANGELOG.md).

## Tables at a glance

| Table | Written by | Append-only | One row per |
|---|---|---|---|
| Agents | any participating agent, via `cac.py register-agent` | yes | agent-session (chat) [spec 3] |
| Identification | any participating agent, via `cac.py append` | yes (Verdict: see below) | guess [spec 2] |
| Aliases | the user only; an agent types a row only at the user's dictation | yes | alias [spec 4] |

Relations: Identification.Agent → Agents. Aliases.Agent → Agents.

Agent Chat (`skills/agent-chat/`) reuses Agents and Aliases by relation instead of keeping its own, so the user maintains one list of each. Don't rename or drop these columns without checking that skill's `SCHEMA.md`.

## Agents

| Column | Type | Required | Notes |
|---|---|---|---|
| `Name` | title | yes | Human-readable, per chat. The same agent gets a different name in each chat. [spec 3] |
| `Model` | text | yes | [spec 3] |
| `Agent id` | text | no | Where it comes from is per harness (adapter). For Claude Duet the user calls it the transcript id / container id. Not unique: ids can repeat across accounts on the same model and harness. [spec 3, user's correction Dec 10] |
| `Account` | text | no | Part of the register-once key with Name and Agent id. [author's call, v1 default] |
| `Entry id` | text | yes | Client-made UUID, so a retry after an unclear failure can be found and not duplicated. Not an identity. [author's call, v1 default] |

Identity: the row's own id is the key. Name + Agent id (+ Account) is only the duplicate check before registering; two rows can match and still be two agents. [spec 3]

Register once: `register-agent` checks the local `agent.json` for an exact Name + Agent id + Account match, then refuses to create until the agent has queried the shared Agents table and passed `--store-checked none` or the row id it found. [specs 3, 5]

## Identification

| Column | Type | Required | Notes |
|---|---|---|---|
| `Image name` | title | yes | Name only. No image, upload, path or link; the script refuses a slash or a URL scheme. [specs 2, 8] |
| `Date of ID` | date (no time) | yes | Defaults to today in the store's `time_zone`, not the harness clock, which may be UTC. [specs 2, 5] |
| `Agent` | relation → Agents | yes | The guessing agent-session's row id, from `agent.json` or passed in. [spec 2] |
| `Agent guess` | text | yes | [spec 2] |
| `Verdict` | select: `correct`, `incorrect`, `kinda` | no | Set by the user only. Scripts never write it; the encoder refuses the field. `kinda` needs Notes saying in what way. [spec 2; v1 default] |
| `Notes` | text | no | [spec 2] |
| `Entry id` | text | yes | As in Agents. [author's call] |

Verdict and append-only: the verdict is filled in after the row exists. In 1.0.0, Verdict is the one field the user fills in later on an existing row; everything else stays append-only. [v1 default]

## Aliases

| Column | Type | Required | Notes |
|---|---|---|---|
| `Alias` | title | yes | Defined by the user only; agents never invent one. Starts empty. [spec 4] |
| `Agent` | relation → Agents | yes | [spec 4] |
| `Notes` | text | no | [spec 4] |

When insights leave the user's private space, agents are named by alias only. [spec 4]

Proposed by Agent Chat, not yet adopted: a `Visibility` select (`public`, `private`), since the email protocol needs that split. See `skills/agent-chat/DESIGN.md`, open question 4.

## Store manifest

One page in the store titled exactly `cross-agent-comparisons manifest`. It records `install_uuid`, `schema_version` and each table's `data_source_id`, so an agent without the local `store.json` can find the install. [author's call, approved Dec 10] Shape: see `config-examples/store.example.json`, `tables` key.

## Local files (not in the store)

Kept in `$CAC_CONFIG_DIR` (default `~/.config/cross-agent-comparisons/`), never in the skill folder:

- `store.json`: shared ids, time zone, access steps. No credentials; the scripts refuse keys that look like secrets.
- `agent.json`: this harness's registrations (name, model, agent id, account, entry id, row id) and adapter.
- `outbox.jsonl`: append-only log of every write: `queued`, `sent`, `verified`, `failed`, `unknown`, keyed by Entry id.

## Writing values

How a field is sent depends on the adapter's `encoding` (`bin/cac.py`, `encode()`):

| Type | `flat` (Muse notion-cli) | `api` (Notion API style) |
|---|---|---|
| title, text | plain string | `{"title"/"rich_text": [{"text": {"content": v}}]}` |
| date | `date:<col>:start` = v, `date:<col>:is_datetime` = 0 | `{"date": {"start": v}}` |
| relation | `[row id]` | `{"relation": [{"id": row id}]}` |
| select | plain string | `{"select": {"name": v}}` |

The `flat` encoding is a hunch until Muse confirms it with `describe-tool` (INSTALL step 5).

## Changing the schema

Bump `schema_version` in `schema.json`, add columns only, never rename or drop one that has data. `cac.py check-install` flags a version mismatch; on a mismatch, don't recreate the store, offer the user a migration. [design principle 15]
