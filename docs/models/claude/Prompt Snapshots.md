# Prompt Snapshots

Copies of the system prompt and the append file from Claude sessions. Every Claude model gets the same base prompt and the harness is what changes, so snapshots are listed in one tab per harness, newest first. The [Prompt diffs](../prompt-diffs.md) page compares any two of them section by section.

Each date opens to that snapshot's sections, grouped as Model, Harness (one group per harness, such as Claude.ai and Claude.ai Project), Memory and User, each titled with the prompt's own tag or heading. Every line of the raw files belongs to exactly one section; a section whose pieces are scattered shows them joined by a ⋯ line. The [raw files](../../assets/prompts/index.md) page lists every file, and the page is built from [prompts.json](../../assets/prompts/prompts.json), which points into each file by line ranges.

<!-- snapshots:start -->

<!-- PROMPTS agent="Claude" -->

## Notes

Subagent prompts are not included. Compare two snapshots by hash first. The Oct 5 and Sep 29 snapshots were written up in a session running a Sonnet 5.5 prompt dated Oct 4, which was not saved as a file.
