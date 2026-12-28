#!/usr/bin/env python3
"""Minimal Gmail API wrapper for the email-cleanup scripts.

Auth: OAuth desktop-app flow. Put credentials.json beside this file (or set
GMAIL_CREDENTIALS); per-account tokens are cached as token-<account>.json
beside this file (or in $GMAIL_TOKEN_DIR). Scope is gmail.modify: read,
label, archive, trash — not permanent delete.

Requires: pip install google-api-python-client google-auth-oauthlib
"""
import os
import re

SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]
HERE = os.path.dirname(os.path.abspath(__file__))


class RateLimited(Exception):
    pass


def _is_rate_limit(exc):
    status = getattr(getattr(exc, "resp", None), "status", None)
    text = str(exc)
    return status == 429 or "rateLimitExceeded" in text \
        or "userRateLimitExceeded" in text


def service_for(account):
    """Return an authorized Gmail API service for the given email address."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    token_dir = os.environ.get("GMAIL_TOKEN_DIR", HERE)
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", account)
    token_path = os.path.join(token_dir, "token-%s.json" % safe)
    creds = None
    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            cred_file = os.environ.get(
                "GMAIL_CREDENTIALS", os.path.join(HERE, "credentials.json"))
            flow = InstalledAppFlow.from_client_secrets_file(cred_file, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(token_path, "w") as f:
            f.write(creds.to_json())
    return build("gmail", "v1", credentials=creds)


class Gmail:
    """Small convenience layer over the Gmail API for one account."""

    def __init__(self, account):
        self.account = account
        self.svc = service_for(account)
        self._msgs = self.svc.users().messages()
        self._labels = self.svc.users().labels()

    def _call(self, request):
        from googleapiclient.errors import HttpError
        try:
            return request.execute()
        except HttpError as e:
            if _is_rate_limit(e):
                raise RateLimited("Gmail rate limited: %s" % e)
            raise

    def list_ids(self, query, max_results=500, page_token=None):
        """One page of message IDs for a search query. Returns (ids, next_token)."""
        params = {"userId": "me", "q": query, "maxResults": max_results}
        if page_token:
            params["pageToken"] = page_token
        d = self._call(self._msgs.list(**params))
        return [m["id"] for m in d.get("messages", [])], d.get("nextPageToken")

    def list_all_ids(self, query):
        ids, tok = [], None
        while True:
            page, tok = self.list_ids(query, 500, tok)
            ids += page
            if not tok:
                return ids

    def headers(self, msg_id, names=("From", "Subject")):
        d = self._call(self._msgs.get(
            userId="me", id=msg_id, format="metadata",
            metadataHeaders=list(names)))
        return {h["name"]: h["value"]
                for h in d.get("payload", {}).get("headers", [])}

    def batch_modify(self, ids, add=(), remove=()):
        for i in range(0, len(ids), 1000):
            body = {"ids": ids[i:i + 1000]}
            if add:
                body["addLabelIds"] = list(add)
            if remove:
                body["removeLabelIds"] = list(remove)
            self._call(self._msgs.batchModify(userId="me", body=body))

    def trash(self, ids):
        # batchModify adding TRASH is equivalent to messages.trash per ID.
        # Chunks of 100, per SKILL.md (batch_modify alone would send 1000).
        for i in range(0, len(ids), 100):
            self.batch_modify(ids[i:i + 100], add=["TRASH"], remove=["INBOX"])

    def list_labels(self):
        return self._call(self._labels.list(userId="me")).get("labels", [])

    def create_label(self, name, hidden=False):
        body = {"name": name}
        if hidden:
            body["labelListVisibility"] = "labelHide"
            body["messageListVisibility"] = "hide"
        return self._call(self._labels.create(userId="me", body=body))

    def delete_label(self, label_id):
        self._call(self._labels.delete(userId="me", id=label_id))
