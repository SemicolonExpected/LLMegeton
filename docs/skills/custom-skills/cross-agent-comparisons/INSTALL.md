# Install: Cross Agent Comparisons

Run this when the user asks to set up the shared comparison store or to join an agent to one. Tags work as in SKILL.md. Steps follow spec 6's order (dependencies, ask where, create, access steps, new tables), with two additions: the duplicate-skill check and the "already installed?" check, both before anything is created.

Confirm with the user before each write to the store. Never create a second store because a search came back empty (SKILL.md rule 7).

## 0. Before anything

1. **Similar skill already installed?** Look at your installed skills for one that does the same job (judge by what it does, from its description and instructions; a matching name or tag alone is not a match). If there is one, ask the user whether to install this one, which to use by default, and when to fall back to the other. Why: the user wants to avoid piles of duplicate skills. [design principles 8, 12; user's rule]
2. **Generic dependencies.** A writable config folder outside the skill folder (`cac.py config` shows it; set `CAC_CONFIG_DIR` if the default doesn't survive between your sessions). Python 3.9+ to run `bin/cac.py`; without it, follow the no-shell path in SKILL.md. Nothing store-specific yet: you don't know the store until step 2. [author's call: fixes Muse's order, which checked Notion before asking which store]
3. **Package check.** Every `doc` and `script` line in `MANIFEST.txt` exists. Run `cac.py selftest`: it runs each adapter's test vectors and encodes sample rows. Stop on a failure.

## 1. Is a store already installed?

Cheapest check first. [design principle 9; author's call, approved in chat]

1. `cac.py check-install`. If `store.json` exists locally, go to step 4.5 (verify it), not to create.
2. Otherwise ask the user whether a shared store already exists and where. If they say yes, do step 3 for that store, then search it for the page or file named exactly `cross-agent-comparisons manifest`:
   - one found: read its install UUID, schema version and table ids, write `store.json` from it, and go to 4.5;
   - two or more: ask the user which install to use;
   - none found: you may lack access, so don't conclude there is none; ask the user before creating.
3. Schema version in the store older than `schema.json`: don't recreate. Offer the user an add-only migration (new columns only, nothing renamed or removed).

## 2. Ask where the shared store goes

Ask the user. Suggest Notion, because it's the common one that's free to start with shared database capabilities, and its relations fit the Agents ↔ Identification shape. [spec 6; reason: user's words, Dec 10] If they don't have Notion or don't want it, offer hosted alternatives with their tradeoffs and let them pick:

- **Git repo + CSV or JSONL files.** Most harness-neutral; git keeps history; no live UI.
- **Google Sheets.** Easy to view and share; each harness needs Sheets access.
- **Airtable, Supabase or similar.** Most structure, most setup; usually a token per harness, which stays in each harness's own connector, never in config.

The user picks. Never pick for them silently. Any of these is just another adapter (`adapters/README.md`), because every write goes through the outbox first.

## 3. Store-specific dependencies

1. For each agent that will take part, find out how it reaches the chosen store, and write it down; don't assume. For Notion: Muse via `notion-cli` (`adapters/muse-notion-cli.json`); Claude via its Notion connector (`adapters/claude-notion-mcp.md`). [spec 6]
2. Check the connection positively: `cac.py preflight` for a CLI adapter (must read "connected"; silence or an unknown reply is a fail); your connector's own call for an MCP adapter. If not connected, run the adapter's auth step (Muse: `notion-cli authorize-url`, then share the link with the user and wait). [Muse's claim about its CLI]
3. **Incompatibility check.** If any participating agent can't write to the chosen store, stop and tell the user which agent, which step, and the options (another store, or the capability ladder: outbox plus own tool, or manual entry). Don't build a store only one agent can use unless the user says that's fine. [spec 7]

## 4. Create the store

1. Agree a parent location with the user (an existing page, a new one, a repo path).
2. Check who can see it before the first write. If anyone besides the user and their agents can, stop and ask. [Muse's rule, kept; spec decision 3]
3. Create the Agents, Identification and Aliases tables with exactly the fields in `schema.json`. Aliases starts empty: the user defines aliases. [specs 2-4] Verify by fetching each table back and comparing its columns to `schema.json`.
4. Create one page or file titled exactly `cross-agent-comparisons manifest` holding: a new install UUID, the schema version, each table's id, and the store's time zone (ask the user which). This is how agents without `store.json` find the install. [author's call]
5. Write `store.json` in the config folder from the manifest (see `config-examples/store.example.json`): ids and links only. Re-check that the ids resolve.

## 5. Gate the write path by a test

Don't trust a model name or a doc's pattern for the write format; test it. [design principle 4, spec audit item 7]

1. Read the create tool's own input schema. Muse: `notion-cli describe-tool --name notion-create-pages`. Claude: the tool's schema as your harness shows it. Never guess a tool name or argument shape.
2. Set the adapter's `encoding` to match: `flat` (values as plain strings and arrays; dates split into `date:<Prop>:start`) or `api` (Notion REST shapes). For Claude's connector, `flat` was checked on 2026-12-10. For Muse's CLI it's a hunch until this step. [see the adapter files]
3. Run `cac.py register-agent ... --dry-run` and `cac.py append-identification ... --dry-run`; read the exact payload.
4. First real row only with the user's OK, or as a clearly marked test row they agree to keep or remove. The append-only rule holds from the first real row.

## 6. Register agents and write access steps

1. Each participating agent-session registers itself once (`cac.py register-agent`, after querying the store; SKILL.md rule 6). `agent.json` keeps its row id; guesses link by row id, never by name. [spec 3]
2. In the manifest and in `store.json` under `access`, write each harness's access path: which adapter, how to check the connection, how to reconnect. Agents may advise the user when something fails: report the exact error and what you tried, and ask before retrying a write. [spec 6]

## 7. New comparison tables later

Ask the user whether to set it up in the shared store before creating anything; agree its fields; add it to `schema.json` (add only) and to the manifest. [spec 6]
