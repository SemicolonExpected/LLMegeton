# Custom Skills
They’re like modpacks for your agent! 

Each skill below is a folder you can download whole. Read the whole skill before you give it to an agent, then adapt it to your own agents and accounts (see [Adapting a skill](../index.md#adapting-a-skill)).

## Cross Agent Comparisons

**Version 1.0.0** · [Download zip](cross-agent-comparisons/cross-agent-comparisons-v1.0.0.zip) · [Browse the files](cross-agent-comparisons/SKILL.md) · [Changelog](cross-agent-comparisons/CHANGELOG.md)

Log different agents' answers to the same test (by default, guesses on image ID challenges) into one shared store, so they sit side by side instead of in separate chats. Works across models and harnesses: one Python script does the work, and small adapter files fill in each harness's tool names, connection check and write format.

- **Ships with adapters for:** Muse's `notion-cli` and Claude's Notion connector. `adapters/README.md` explains how to write one for another agent or store (git + CSV, Google Sheets, Airtable).
- **Needs:** a shared store the user picks (Notion suggested, since it's free to start with shared databases) and Python 3.9+. Agents without a shell can follow the recipe by hand.
- **Start with:** `SKILL.md`, then `INSTALL.md`.

## EmailCleanup

**Version 0.1.0** · [Browse the files](EmailCleanup/README.md) · [Plugin repo](https://github.com/SemicolonExpected/SKILL-EmailCleanup)

Bulk Gmail cleanup that counts by sender instead of reading every email, then trashes, labels or archives in bulk under hard guardrails: never starred, labeled or whitelisted mail, never receipts, order, account or gift-card mail, trash only. This copy is the full v0.1.0 plugin with both skills; the marketplace plugin carries the instructions-only one.

- **Two skills:** `email-cleanup` ships Python scripts for the Gmail API (census, count refresh, hashed whitelist). `email-cleanup-instructions` describes the same scripts closely enough to rebuild or run by hand through any Gmail connector.
- **Needs:** Gmail access that can search, read headers, label and trash. The scripts build also needs Python 3 and a Gmail API OAuth desktop credential.
- **Start with:** `README.md`, then the SKILL.md of the build you want.

## Paper Trail

**Version 0.1.0** · [Browse the files](PaperTrail/README.md) · [Plugin repo](https://github.com/SemicolonExpected/Paper-Trail)

A paper trail for agents: what it ran, what it changed, where its browser went. Five skills, each usable alone: `tool-log`, `file-changelog`, `agent-browser-history`, `session-startup`, `scheduled-backups`.

- **Installs from:** its own repo, as a Claude Code plugin marketplace. Hooks stay silent until each skill's install asks for your settings.
- **Needs:** Python 3. `file-changelog` uses git if you have it.
- **Start with:** `README.md`, then `bundle/SKILLS.md`.
