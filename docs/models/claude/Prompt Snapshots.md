# Prompt Snapshots

Copies of the system prompt and the append file from Claude sessions, kept to compare what differs between models.

Each date opens to that snapshot's sections, in the order the prompt has them, titled with the prompt's own tag (or its heading, for parts with no tag). Joined in order, the sections give back the raw file byte for byte. Sections numbered A00 onward come from the append file, and ENV is the environment block, kept in its own file. The [raw files](../../assets/prompts/index.md) page lists every file, and the page is built from [prompts.csv](../../assets/prompts/prompts.csv): a new snapshot is its files plus one row per file there.

<!-- snapshots:start -->

<!-- PROMPTS agent="Claude" -->

## Notes

Subagent prompts are not included. Compare two snapshots by hash first. The Oct 5 and Sep 29 snapshots were written up in a session running a Sonnet 5.5 prompt dated Oct 4, which was not saved as a file.
