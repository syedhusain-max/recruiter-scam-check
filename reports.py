"""Save user reports to Supabase so they can be reviewed and used to improve the model.

Switched off until the app's Streamlit secrets hold:
    [supabase]
    url = "https://<project>.supabase.co"
    anon_key = "<anon public key>"
The table only accepts inserts from the app (see supabase_schema.sql); nobody can read reports
through the app's key. Personal details are removed before anything is sent.
"""

from __future__ import annotations

import re

import requests

TIMEOUT = 5  # seconds; a slow database must never hang the app

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_PHONE = re.compile(r"\+?\d[\d\s().-]{6,}\d")
_GREETING = re.compile(
    r"^(\s*(?:hi|hello|dear|hey)\s+)([^\s,]+)", re.IGNORECASE | re.MULTILINE
)
_LONG_NUMBER = re.compile(r"\b\d{9,}\b")


def redact(text: str) -> str:
    """Remove email addresses, phone numbers, long ID numbers and the greeting name."""
    text = _EMAIL.sub("[email]", text or "")
    text = _PHONE.sub("[phone]", text)
    text = _LONG_NUMBER.sub("[number]", text)
    return _GREETING.sub(lambda m: m.group(1) + "[name]", text)[:20_000]


def configured(secrets) -> bool:
    try:
        return bool(secrets["supabase"]["url"] and secrets["supabase"]["anon_key"])
    except (KeyError, FileNotFoundError, TypeError):
        return False


def save_report(secrets, report: dict) -> bool:
    """Insert one report. Returns False on any failure instead of raising."""
    try:
        url = secrets["supabase"]["url"].rstrip("/") + "/rest/v1/reports"
        key = secrets["supabase"]["anon_key"]
        r = requests.post(
            url,
            json=report,
            headers={
                "apikey": key,
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
                "Prefer": "return=minimal",
            },
            timeout=TIMEOUT,
            allow_redirects=False,
        )
        return r.status_code in (200, 201, 204)
    except (requests.RequestException, KeyError, TypeError):
        return False
