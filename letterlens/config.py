"""Settings read from the environment (on Streamlit Cloud, from the app's Secrets box)."""

import os
from urllib.parse import quote
from pathlib import Path

# Which Claude model reads the letters. Change in Secrets without touching code:
#   LETTER_LENS_MODEL  = "claude-sonnet-5-5" | "claude-opus-5-5" | "claude-haiku-5-5"
#   LETTER_LENS_EFFORT = "low" | "medium" | "high"
MODEL = os.environ.get("LETTER_LENS_MODEL", "claude-sonnet-5-5")
EFFORT = os.environ.get("LETTER_LENS_EFFORT", "medium")

# Where the app keeps letters' explanations (never photos). On Streamlit Community Cloud
# this folder is wiped when the app restarts, so treat it as short-term storage.
DATA_DIR = Path(os.environ.get("LETTER_LENS_DATA", Path(__file__).resolve().parent.parent / "data"))

# Online database so letters survive app restarts (e.g. Supabase's "Session pooler" URI).
# Unset: a local SQLite file in DATA_DIR. Put the URL in Secrets, never in the code.
def _secret(name: str) -> str:
    """Environment first; then Streamlit's Secrets box (in case it wasn't copied to the environment)."""
    value = os.environ.get(name, "")
    if not value:
        try:
            import streamlit as st
            value = str(st.secrets.get(name, ""))
        except Exception:   # no secrets file (local runs, tests)
            value = ""
    return value.strip().strip('"').strip()


def _tidy_database_url(url: str) -> str:
    """Fix the usual copy-paste slips in a Supabase link: the password left inside [brackets],
    or a password with symbols (@ # / ? ...) that must be %-encoded to fit in a link."""
    head, sep, rest = url.partition("://")
    if not sep or "@" not in rest:
        return url
    login, host = rest.rsplit("@", 1)          # the host part never contains "@"
    user, colon, password = login.partition(":")
    if not colon:
        return url
    if password.startswith("[") and password.endswith("]") and password != "[YOUR-PASSWORD]":
        password = password[1:-1]
    if "%" not in password:                    # not already encoded
        password = quote(password, safe="")
    return f"{head}://{user}:{password}@{host}"


DATABASE_URL = _tidy_database_url(_secret("DATABASE_URL"))

MAX_PAGES = 6
SHARE_DAYS = 30  # family share links stop working after this many days


def ai_enabled() -> bool:
    """True when a Claude API key is set. Without one the app runs in a labelled demo mode."""
    return bool(os.environ.get("ANTHROPIC_API_KEY"))
