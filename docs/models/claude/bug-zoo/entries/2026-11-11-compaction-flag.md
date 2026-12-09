---
tags:
  - thought crime
  - Claude
  - ClaudeCode
---

<!-- start -->
## 2026-11-11 — flagged on cleanup

??? bug "Bug Details"
    A Claude Code session on Opus 5.5 was paused: "Opus 5.5's safety measures flagged this message for sensitive topics. To continue, switch to a different model." Running `/compact` afterwards failed too: "Error during compaction: API Error: Opus 5.5's safeguards flagged this message ... This sometimes happens with safe, normal conversations. Claude Code can't respond to this message with Opus 5.5." Both notices show the same details tag as the [sticky flag, blind retry](2026-10-16-sticky-flag-blind-retry.md) exhibit, and the error gives a request ID and message ID (blacked out in the screenshot).

    ![Claude Code session: a "Session paused" notice, then /compact, then a red "Error during compaction" message with a details tag, and the request ID and message ID blacked out](../2026-11-11-compaction-flag.jpg)

    A rare Claude Code specimen: in the reporter's experience, a trip during compaction is uncommon.

    **Banned thought:** Asking Claude to tidy its own notes. Flagged.

    **Assessment:** Compaction is the session summarizing itself. Once a session is flagged, the summary trips the same flag, so the session can't be shrunk to get out of it: the only way forward is a new session or another model.

    **Status:** zoo exhibit.
