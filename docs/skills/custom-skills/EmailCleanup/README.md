# EmailCleanup

Agents clean inboxes by reading every email. On a 50k-message inbox that is hours of quota spent on the same forty senders. EmailCleanup counts by sender instead, then trashes, labels or archives in bulk under hard guardrails.

The guardrails hold on every bulk action: never starred mail, never labeled mail, never whitelisted senders, never receipts, order or account mail, never gift-card mail, trash only.

## Two skills

- **email-cleanup:** ships Python scripts that talk to the Gmail API directly (census, count refresh, hashed whitelist). Use it if your agent can run Python and you can set up a Gmail API credential.
- **email-cleanup-instructions:** the same method with no scripts. Every script is described closely enough to rebuild or to carry out by hand with Gmail search, label and trash calls. Use it if your agent can't run custom scripts, or reaches Gmail only through a connector the scripts can't use.

Install the one that fits. Both carry `parallelism.md`, for agents that can run workers at the same time.

## Gmail, specifically

The method is tuned to Gmail: its search operators, its bulk label call and its quota of 6,000 units per minute per user. With another provider or connector, read "Why it's shaped this way" in either SKILL.md and check it against what yours can do before assuming it saves time.

## Setup (email-cleanup)

Needs Python 3, `google-api-python-client` and `google-auth-oauthlib`, and a Gmail API OAuth desktop credential. SKILL.md has the steps.

Keep your data outside the plugin folder, since an update replaces it:

- `EMAIL_CLEANUP_WHITELIST`: path to your whitelist file. Created empty if missing.
- `GMAIL_CREDENTIALS` and `GMAIL_TOKEN_DIR`: your credential and cached tokens.
- `EMAIL_CLEANUP_STATE_DIR`: where census state files go.

None of these belong in a repo. `.gitignore` covers the default names.

## License

CC BY-NC-SA 4.0. See LICENSE.md.
