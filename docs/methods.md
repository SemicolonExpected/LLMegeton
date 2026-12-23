# Methods

How the material on this site was collected. Some of it is files we hold. Some of it is what we think is going on, worked out from watching the agents.

## Collected artifacts

What the archive holds as files, copied as found.

- **Files:** taken whole from each agent's own file system.
- **File trees:** made with `filetree.py`.

    ??? info "filetree.py --help"

        ```text
        usage: filetree.py [-h] [--static] [-o OUTPUT]
                           [--collapse [COLLAPSE ...]] [--open [OPEN ...]]
                           [--leaf] [--max-entries MAX_ENTRIES]
                           [--max-depth MAX_DEPTH]
                           [root]

        Collapsible HTML file tree

        positional arguments:
          root

        options:
          -h, --help            show this help message and exit
          --static              write the tree as plain HTML so it shows
                                without scripts (saved copies, previews)
          -o, --output OUTPUT
          --collapse [COLLAPSE ...]
                                extra folder names to collapse
          --open [OPEN ...]     folder names to expand even if the built-in
                                collapse or shallow lists would collapse them
          --leaf                expand every folder to its leaves: ignore the
                                built-in collapse and shallow lists, and
                                ignore the max-depth and max-entries limits
                                unless set explicitly
          --max-entries MAX_ENTRIES
          --max-depth MAX_DEPTH
        ```

- **Changelogs:** one copy of a file compared against the copy before it, with `diff <previous> <current>`.
- **System prompts:** captured from the agent's own session. Every file has a sha256 on the [raw files](assets/prompts/index.md) page, and [prompts.json, field by field](assets/prompts/SCHEMA.md) says how each one is split into sections.

!!! warning "Some Claude prompts are transcribed"
    A capture marked as transcribed is Claude's own best-effort copy of its prompt, not the file itself. It may differ from the original in small ways, such as spacing, line breaks or a dropped word. Compare it with other captures section by section, not byte for byte.

## Inferred behavior

Claims about what goes on inside an agent that no file can show. These come from watching what the agents do, and they can only be tested and argued from what we observe. The [Bug Zoo](models/claude/bug-zoo/index.md) pages are where most of them live.

!!! note "Read these as hypotheses"
    An inferred claim is our best reading of what we saw. A later observation can overturn it.

## Data availability

SemicolonExpected is not only documenting granular changes to the system prompt. Journalists and researchers who wish to inquire about what is being documented or gain access to our data/archives can contact SemicolonExpected directly via vzhong[@]nyu.edu.
Please put "LLMegeton Inquiry" in the subject line. For any data requests, please include in the email the specific data you would like and what you would like this data for.
