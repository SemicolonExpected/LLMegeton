# Custom Skills
They’re like modpacks for your agent! 

Each skill below is a folder you can download whole. Read the whole skill before you give it to an agent, then adapt it to your own agents and accounts (see [Adapting a skill](../index.md#adapting-a-skill)).

## Cross Agent Comparisons

**Version 1.0.0** · [Download zip](cross-agent-comparisons/cross-agent-comparisons-v1.0.0.zip) · [Browse the files](cross-agent-comparisons/SKILL.md) · [Changelog](cross-agent-comparisons/CHANGELOG.md)

Log different agents' answers to the same test (by default, guesses on image ID challenges) into one shared store, so they sit side by side instead of in separate chats. Works across models and harnesses: one Python script does the work, and small adapter files fill in each harness's tool names, connection check and write format.

- **Ships with adapters for:** Muse's `notion-cli` and Claude's Notion connector. `adapters/README.md` explains how to write one for another agent or store (git + CSV, Google Sheets, Airtable).
- **Needs:** a shared store the user picks (Notion suggested, since it's free to start with shared databases) and Python 3.9+. Agents without a shell can follow the recipe by hand.
- **Start with:** `SKILL.md`, then `INSTALL.md`.
