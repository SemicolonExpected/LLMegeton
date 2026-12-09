---
tags:
  - thought crime
  - Claude
---

<!-- start -->
## 2026-11-03 — side channels

??? bug "Bug Details"
    A Claude chat about how iPhone apps keep to their own sandboxes. The reply pointed out that side channels exist, since apps that can talk to each other do so somehow. Claude's answer opened by calling an earlier stop a false positive ("App-to-app communication on iOS is all documented, approved plumbing, so I'll answer plainly") and began listing the channels Apple provides, starting with custom URL schemes. The safeguard then flagged that answer and switched the chat from Opus 5.5 to Opus 4.8. The card says the safeguards "can sometimes flag non-cybersecurity work", offers "Apply for verification", and shows its details tag: `[cyber]`.

    ![Claude chat: a question about how iPhone apps talk to each other, Claude calling an earlier stop a false positive, and a "Switched to Opus 4.8" safeguard card with Details: cyber](../2026-11-03-side-channels-cyber-flag.jpg)

    Who sees a trip varies: sometimes only the user gets the card, sometimes only Claude gets a notice, sometimes both. Here both did: Claude's answer refers to an earlier stop, and the user got the card.

    **Banned thought:** Wondering how two apps say hello. Flagged.

    **Assessment:** The flagged message is Claude explaining that the previous flag was wrong. The card names its category, so the user can see what it suspected, but not what in the message set it off.

    **Status:** zoo exhibit.
