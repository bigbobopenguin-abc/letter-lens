"""Small store: Postgres (e.g. Supabase) when DATABASE_URL is set, else a local SQLite file.

Keeps explanations (personal details already masked), never photos.

Each household has a private "space" id, kept in their bookmark link. Nothing is shared
between spaces except through a family share link the owner creates and can stop.
"""

import json
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta

from . import config

TABLES = ("ll_spaces", "ll_letters", "ll_members", "ll_shares", "ll_activity")

SCHEMA = """
CREATE TABLE IF NOT EXISTS ll_spaces (id TEXT PRIMARY KEY, created TEXT, settings TEXT DEFAULT '{}');
CREATE TABLE IF NOT EXISTS ll_letters (id TEXT PRIMARY KEY, space TEXT, created TEXT, result TEXT, done TEXT DEFAULT '[]');
CREATE TABLE IF NOT EXISTS ll_members (id TEXT PRIMARY KEY, space TEXT, name TEXT, relation TEXT, phone TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS ll_shares (token TEXT PRIMARY KEY, space TEXT, letter TEXT, member TEXT, fields TEXT,
                                      created TEXT, expires TEXT, revoked INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS ll_activity (id __SERIAL__, space TEXT, share TEXT, kind TEXT, text TEXT, created TEXT);
CREATE INDEX IF NOT EXISTS ll_letters_space ON ll_letters(space);
CREATE INDEX IF NOT EXISTS ll_shares_space ON ll_shares(space);
"""

# Supabase publishes tables in "public" through its web API to anyone holding the project's
# public (anon) key. Turn on row-level security with no policies and revoke API roles, so only
# this app's direct database login can read or write. Skipped on plain Postgres.
LOCKDOWN = """
DO $$ BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
    EXECUTE 'REVOKE ALL ON ll_spaces, ll_letters, ll_members, ll_shares, ll_activity FROM anon, authenticated';
  END IF;
END $$;
""" + "".join(f"ALTER TABLE {t} ENABLE ROW LEVEL SECURITY;\n" for t in TABLES)
DEFAULT_SETTINGS = {"lang": "en", "size": "large", "speed": "normal", "remind_days": 3, "family_alerts": True}


class _Postgres:
    """Lets the same "?"-style SQL run on Postgres; rows come back as dicts."""

    def __init__(self, con):
        self.con = con

    def execute(self, sql: str, params=()):
        return self.con.execute(sql.replace("?", "%s"), params)

    def executescript(self, script: str):
        self.con.execute(script)


_ready = False
_pool = None


def _pg_pool():
    """One small pool per app process: opening a fresh TLS connection per query is slow."""
    global _pool
    if _pool is None:
        from psycopg.rows import dict_row
        from psycopg_pool import ConnectionPool
        _pool = ConnectionPool(config.DATABASE_URL, min_size=1, max_size=4, open=True, timeout=20,
                               kwargs={"row_factory": dict_row, "prepare_threshold": None,
                                       "connect_timeout": 10},
                               check=ConnectionPool.check_connection)
        import atexit
        atexit.register(_pool.close)
    return _pool


def diagnose() -> str:
    """Why the online database can't be reached, in plain words for whoever set up the app.
    Never includes the link or the password."""
    url = config.DATABASE_URL
    host = url.rsplit("@", 1)[-1].split("/", 1)[0] if "@" in url else ""
    if not url.startswith(("postgres://", "postgresql://")):
        return "DATABASE_URL doesn't look like a database link. It should start with postgresql://"
    if "YOUR-PASSWORD" in url:
        return "The link still says [YOUR-PASSWORD]. Put your database password there (without the brackets)."
    if "…" in url or "..." in host:
        return "The link has '…' in it. Copy the full link with Supabase's copy button instead of typing it."
    if host.startswith("db.") and host.split(":")[0].endswith(".supabase.co"):
        return ("This is Supabase's 'Direct connection' link, which Streamlit Cloud can't reach. "
                "In Supabase press Connect, choose Session pooler, and copy that link instead.")
    try:
        import psycopg
        psycopg.connect(url, connect_timeout=10).close()
    except Exception as err:
        text = str(err).lower()
        for words, hint in (
            (("password authentication failed",), "Supabase didn't accept the password. Reset it in Supabase "
             "(Project Settings > Database), use only letters and numbers, and update the secret."),
            (("tenant or user not found",), "Supabase doesn't recognise this project in that region. Copy the "
             "Session pooler link again from Supabase's Connect button, without changing the start of it."),
            (("could not translate host", "name or service not known", "nodename nor servname"),
             "The server name in the link is wrong. Copy the link again from Supabase's Connect button."),
            (("network is unreachable", "timeout", "timed out"), "The database didn't answer. If the Supabase "
             "project is paused or still starting, open it in Supabase and wait until it's ready."),
        ):
            if any(w in text for w in words):
                return hint
        return f"Connecting failed ({type(err).__name__}). Check the link in Secrets and that the project is running."
    return "The database answered now. Press Reboot app and try again."


def backend() -> str:
    return "postgres" if config.DATABASE_URL else "sqlite"


@contextmanager
def db():
    """A connection for one unit of work, committed at the end (rolled back on error)."""
    global _ready
    if config.DATABASE_URL:
        with _pg_pool().connection() as raw:   # commits on success, rolls back on error
            con = _Postgres(raw)
            if not _ready:
                con.executescript(SCHEMA.replace("__SERIAL__", "BIGSERIAL PRIMARY KEY"))
                con.executescript(LOCKDOWN)
                _ready = True
            yield con
        return
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(config.DATA_DIR / "letterlens.db")
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA.replace("__SERIAL__", "INTEGER PRIMARY KEY AUTOINCREMENT"))
    try:
        yield con
        con.commit()
    finally:
        con.close()


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def new_id() -> str:
    return secrets.token_urlsafe(16)  # 128 bits: not guessable


# ---------------------------------------------------------------- spaces and settings

def ensure_space(space: str | None) -> str:
    """Return a valid space id, creating a new private space if needed."""
    with db() as con:
        if space and len(space) >= 16 and con.execute("SELECT 1 FROM ll_spaces WHERE id=?", (space,)).fetchone():
            return space
        space = new_id()
        con.execute("INSERT INTO ll_spaces (id, created) VALUES (?, ?)", (space, _now()))
        return space


def get_settings(space: str) -> dict:
    with db() as con:
        row = con.execute("SELECT settings FROM ll_spaces WHERE id=?", (space,)).fetchone()
    return {**DEFAULT_SETTINGS, **json.loads(row["settings"] if row else "{}")}


def save_settings(space: str, settings: dict) -> None:
    with db() as con:
        con.execute("UPDATE ll_spaces SET settings=? WHERE id=?", (json.dumps(settings), space))


def delete_space_data(space: str) -> None:
    """Delete every letter, family helper and share link in this space."""
    with db() as con:
        for table in ("ll_letters", "ll_members", "ll_shares", "ll_activity"):
            con.execute(f"DELETE FROM {table} WHERE space=?", (space,))


# ---------------------------------------------------------------- letters

def save_letter(space: str, result: dict) -> str:
    letter_id = new_id()
    with db() as con:
        con.execute("INSERT INTO ll_letters (id, space, created, result, done) VALUES (?, ?, ?, ?, '[]')",
                    (letter_id, space, datetime.now().isoformat(timespec="microseconds"), json.dumps(result, ensure_ascii=False)))
    return letter_id


def replace_result(space: str, letter_id: str, result: dict) -> None:
    with db() as con:
        con.execute("UPDATE ll_letters SET result=?, done='[]' WHERE id=? AND space=?",
                    (json.dumps(result, ensure_ascii=False), letter_id, space))


def swap_result(space: str, letter_id: str, result: dict) -> None:
    """Same letter, another language: keep the ticked steps."""
    with db() as con:
        con.execute("UPDATE ll_letters SET result=? WHERE id=? AND space=?",
                    (json.dumps(result, ensure_ascii=False), letter_id, space))


def _letter(row) -> dict:
    return {"id": row["id"], "created": row["created"], "result": json.loads(row["result"]),
            "done": json.loads(row["done"])}


def list_letters(space: str) -> list[dict]:
    with db() as con:
        rows = con.execute("SELECT * FROM ll_letters WHERE space=? ORDER BY created DESC", (space,)).fetchall()
    return [_letter(r) for r in rows]


def navigation_letter(space: str, selected: str | None) -> str | None:
    """Use the selected letter if it belongs here, otherwise the newest one."""
    with db() as con:
        row = con.execute(
            "SELECT id FROM ll_letters WHERE space=? ORDER BY CASE WHEN id=? THEN 0 ELSE 1 END, created DESC LIMIT 1",
            (space, selected or ""),
        ).fetchone()
    return row["id"] if row else None


def get_letter(space: str, letter_id: str) -> dict | None:
    with db() as con:
        row = con.execute("SELECT * FROM ll_letters WHERE id=? AND space=?", (letter_id, space)).fetchone()
    return _letter(row) if row else None


def set_done(space: str, letter_id: str, done: list[int]) -> None:
    with db() as con:
        con.execute("UPDATE ll_letters SET done=? WHERE id=? AND space=?", (json.dumps(sorted(set(done))), letter_id, space))


def delete_letter(space: str, letter_id: str) -> None:
    with db() as con:
        con.execute("DELETE FROM ll_letters WHERE id=? AND space=?", (letter_id, space))
        con.execute("DELETE FROM ll_shares WHERE letter=? AND space=?", (letter_id, space))


# ---------------------------------------------------------------- family

def add_member(space: str, name: str, relation: str, phone: str) -> str:
    member_id = new_id()
    with db() as con:
        con.execute("INSERT INTO ll_members VALUES (?, ?, ?, ?, ?, ?)",
                    (member_id, space, name.strip()[:60], relation.strip()[:40], phone.strip()[:20], _now()))
    return member_id


def list_members(space: str) -> list[dict]:
    with db() as con:
        return [dict(r) for r in con.execute("SELECT * FROM ll_members WHERE space=? ORDER BY created", (space,))]


def remove_member(space: str, member_id: str) -> None:
    with db() as con:
        con.execute("DELETE FROM ll_members WHERE id=? AND space=?", (member_id, space))
        con.execute("UPDATE ll_shares SET revoked=1 WHERE member=? AND space=?", (member_id, space))


def create_share(space: str, letter_id: str, member_id: str, fields: list[str]) -> str:
    token = new_id()
    expires = (datetime.now() + timedelta(days=config.SHARE_DAYS)).isoformat(timespec="seconds")
    with db() as con:
        con.execute("INSERT INTO ll_shares (token, space, letter, member, fields, created, expires) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (token, space, letter_id, member_id, json.dumps(fields), _now(), expires))
    return token


def list_shares(space: str) -> list[dict]:
    with db() as con:
        rows = con.execute("SELECT * FROM ll_shares WHERE space=? AND revoked=0 ORDER BY created DESC", (space,)).fetchall()
    return [{**dict(r), "fields": json.loads(r["fields"])} for r in rows if r["expires"] > _now()]


def revoke_share(space: str, token: str) -> None:
    with db() as con:
        con.execute("UPDATE ll_shares SET revoked=1 WHERE token=? AND space=?", (token, space))


def open_share(token: str) -> dict | None:
    """What a family member's link may see. None if the link is wrong, stopped or expired."""
    if not token or len(token) < 16:
        return None
    with db() as con:
        s = con.execute("SELECT * FROM ll_shares WHERE token=? AND revoked=0", (token,)).fetchone()
        if not s or s["expires"] <= _now():
            return None
        letter = con.execute("SELECT * FROM ll_letters WHERE id=? AND space=?", (s["letter"], s["space"])).fetchone()
        member = con.execute("SELECT * FROM ll_members WHERE id=? AND space=?", (s["member"], s["space"])).fetchone()
        settings = con.execute("SELECT settings FROM ll_spaces WHERE id=?", (s["space"],)).fetchone()
    if not letter or not member:
        return None
    return {"share": {**dict(s), "fields": json.loads(s["fields"])}, "letter": _letter(letter),
            "member": dict(member), "settings": {**DEFAULT_SETTINGS, **json.loads(settings["settings"])}}


def add_activity(token: str, kind: str, text: str = "") -> bool:
    shared = open_share(token)
    if not shared:
        return False
    with db() as con:
        con.execute("INSERT INTO ll_activity (space, share, kind, text, created) VALUES (?, ?, ?, ?, ?)",
                    (shared["share"]["space"], token, kind, text.strip()[:500], _now()))
    return True


def list_activity(space: str, limit: int = 20) -> list[dict]:
    with db() as con:
        rows = con.execute(
            """SELECT a.*, m.name AS member_name, s.letter AS letter FROM ll_activity a
               JOIN ll_shares s ON s.token = a.share LEFT JOIN ll_members m ON m.id = s.member
               WHERE a.space=? ORDER BY a.id DESC LIMIT ?""", (space, limit)).fetchall()
    return [dict(r) for r in rows]
