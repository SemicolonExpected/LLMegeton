# System Prompts

Every agent's system prompts on one page. We are adding these as we get them. Each snapshot date opens to that prompt's sections. The [raw files](../../../assets/prompts/index.md) page lists every raw prompt file.

# Claude

{%
  include-markdown "../Prompt Snapshots.md"
  start="<!-- snapshots:start -->"
%}

## Claude Code

This one has a Coordinator Claude who can't bash (nor see his own files) and a Thread Claude who needs the Coordinator's approval.

Agent types: claude, claude-code-guide, Explore, general-purpose, Plan, statusline-setup

!!! note
    Claude Code’s base prompt only exists in Coordinator Claude’s context since it never gets to be passed to a subagent and Coordinator Claude has no access to “Bash or file writing tools”. As such, the base system-prompt is a reconstruction made from the Coordinator passing its system prompt to a Thread Claude.

??? note "Full Prompt Reconstructed"
    {%
      include-markdown "../../../assets/prompts/claude/claude-code/full-system-prompt-reconstructed.txt"
    rewrite-relative-urls=false
    %}

## Claude Science

TBA

# Muse

From the [Muse Spark 1.3](../../muse/index.md) page.

{%
  include-markdown "../../muse/index.md"
  start="<!-- prompt:start -->"
%}
