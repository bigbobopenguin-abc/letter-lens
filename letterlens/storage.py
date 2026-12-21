"""Small SQLite store. Keeps explanations (NRIC hidden), never photos.

Each household has a private "space" id, kept in their bookmark link. Nothing is shared
between spaces except through a family share link the owner creates and can stop.
"""

import json
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS spaces (id TEXT PRIMARY KEY, created TEXT, settings TEXT DEFAULT '{}');
CREATE TABLE IF NOT EXISTS letters (id TEXT PRIMARY KEY, space TEXT, created TEXT, result TEXT, done TEXT DEFAULT '[]');
CREATE TABLE IF NOT EXISTS members (id TEXT PRIMARY KEY, space TEXT, name TEXT, relation TEXT, phone TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS shares (token TEXT PRIMARY KEY, space TEXT, letter TEXT, member TEXT, fields TEXT,
                                   created TEXT, expires TEXT, revoked INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS activity (id INTEGER PRIMARY KEY AUTOINCREMENT, space TEXT, share TEXT,
                                     kind TEXT, text TEXT, created TEXT);
CREATE INDEX IF NOT EXISTS letters_space ON letters(space);
CREATE INDEX IF NOT EXISTS shares_space ON shares(space);
"""

DEFAULT_SETTINGS = {"lang": "en", "size": "large", "speed": "normal", "remind_days": 3, "family_alerts": True}


@contextmanager
def db():
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(config.DATA_DIR / "letterlens.db")
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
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
        if space and len(space) >= 16 and con.execute("SELECT 1 FROM spaces WHERE id=?", (space,)).fetchone():
            return space
        space = new_id()
        con.execute("INSERT INTO spaces (id, created) VALUES (?, ?)", (space, _now()))
        return space


def get_settings(space: str) -> dict:
    with db() as con:
        row = con.execute("SELECT settings FROM spaces WHERE id=?", (space,)).fetchone()
    return {**DEFAULT_SETTINGS, **json.loads(row["settings"] if row else "{}")}


def save_settings(space: str, settings: dict) -> None:
    with db() as con:
        con.execute("UPDATE spaces SET settings=? WHERE id=?", (json.dumps(settings), space))


def delete_space_data(space: str) -> None:
    """Delete every letter, family helper and share link in this space."""
    with db() as con:
        for table in ("letters", "members", "shares", "activity"):
            con.execute(f"DELETE FROM {table} WHERE space=?", (space,))


# ---------------------------------------------------------------- letters

def save_letter(space: str, result: dict) -> str:
    letter_id = new_id()
    with db() as con:
        con.execute("INSERT INTO letters (id, space, created, result, done) VALUES (?, ?, ?, ?, '[]')",
                    (letter_id, space, _now(), json.dumps(result, ensure_ascii=False)))
    return letter_id


def replace_result(space: str, letter_id: str, result: dict) -> None:
    with db() as con:
        con.execute("UPDATE letters SET result=?, done='[]' WHERE id=? AND space=?",
                    (json.dumps(result, ensure_ascii=False), letter_id, space))


def _letter(row) -> dict:
    return {"id": row["id"], "created": row["created"], "result": json.loads(row["result"]),
            "done": json.loads(row["done"])}


def list_letters(space: str) -> list[dict]:
    with db() as con:
        rows = con.execute("SELECT * FROM letters WHERE space=? ORDER BY created DESC, rowid DESC", (space,)).fetchall()
    return [_letter(r) for r in rows]


def navigation_letter(space: str, selected: str | None) -> str | None:
    """Use the selected letter if it belongs here, otherwise the newest one."""
    with db() as con:
        row = con.execute(
            "SELECT id FROM letters WHERE space=? ORDER BY (id=?) DESC, created DESC, rowid DESC LIMIT 1",
            (space, selected),
        ).fetchone()
    return row["id"] if row else None


def get_letter(space: str, letter_id: str) -> dict | None:
    with db() as con:
        row = con.execute("SELECT * FROM letters WHERE id=? AND space=?", (letter_id, space)).fetchone()
    return _letter(row) if row else None


def set_done(space: str, letter_id: str, done: list[int]) -> None:
    with db() as con:
        con.execute("UPDATE letters SET done=? WHERE id=? AND space=?", (json.dumps(sorted(set(done))), letter_id, space))


def delete_letter(space: str, letter_id: str) -> None:
    with db() as con:
        con.execute("DELETE FROM letters WHERE id=? AND space=?", (letter_id, space))
        con.execute("DELETE FROM shares WHERE letter=? AND space=?", (letter_id, space))


# ---------------------------------------------------------------- family

def add_member(space: str, name: str, relation: str, phone: str) -> str:
    member_id = new_id()
    with db() as con:
        con.execute("INSERT INTO members VALUES (?, ?, ?, ?, ?, ?)",
                    (member_id, space, name.strip()[:60], relation.strip()[:40], phone.strip()[:20], _now()))
    return member_id


def list_members(space: str) -> list[dict]:
    with db() as con:
        return [dict(r) for r in con.execute("SELECT * FROM members WHERE space=? ORDER BY created", (space,))]


def remove_member(space: str, member_id: str) -> None:
    with db() as con:
        con.execute("DELETE FROM members WHERE id=? AND space=?", (member_id, space))
        con.execute("UPDATE shares SET revoked=1 WHERE member=? AND space=?", (member_id, space))


def create_share(space: str, letter_id: str, member_id: str, fields: list[str]) -> str:
    token = new_id()
    expires = (datetime.now() + timedelta(days=config.SHARE_DAYS)).isoformat(timespec="seconds")
    with db() as con:
        con.execute("INSERT INTO shares (token, space, letter, member, fields, created, expires) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (token, space, letter_id, member_id, json.dumps(fields), _now(), expires))
    return token


def list_shares(space: str) -> list[dict]:
    with db() as con:
        rows = con.execute("SELECT * FROM shares WHERE space=? AND revoked=0 ORDER BY created DESC", (space,)).fetchall()
    return [{**dict(r), "fields": json.loads(r["fields"])} for r in rows if r["expires"] > _now()]


def revoke_share(space: str, token: str) -> None:
    with db() as con:
        con.execute("UPDATE shares SET revoked=1 WHERE token=? AND space=?", (token, space))


def open_share(token: str) -> dict | None:
    """What a family member's link may see. None if the link is wrong, stopped or expired."""
    if not token or len(token) < 16:
        return None
    with db() as con:
        s = con.execute("SELECT * FROM shares WHERE token=? AND revoked=0", (token,)).fetchone()
        if not s or s["expires"] <= _now():
            return None
        letter = con.execute("SELECT * FROM letters WHERE id=? AND space=?", (s["letter"], s["space"])).fetchone()
        member = con.execute("SELECT * FROM members WHERE id=? AND space=?", (s["member"], s["space"])).fetchone()
        settings = con.execute("SELECT settings FROM spaces WHERE id=?", (s["space"],)).fetchone()
    if not letter or not member:
        return None
    return {"share": {**dict(s), "fields": json.loads(s["fields"])}, "letter": _letter(letter),
            "member": dict(member), "settings": {**DEFAULT_SETTINGS, **json.loads(settings["settings"])}}


def add_activity(token: str, kind: str, text: str = "") -> bool:
    shared = open_share(token)
    if not shared:
        return False
    with db() as con:
        con.execute("INSERT INTO activity (space, share, kind, text, created) VALUES (?, ?, ?, ?, ?)",
                    (shared["share"]["space"], token, kind, text.strip()[:500], _now()))
    return True


def list_activity(space: str, limit: int = 20) -> list[dict]:
    with db() as con:
        rows = con.execute(
            """SELECT a.*, m.name AS member_name, s.letter AS letter FROM activity a
               JOIN shares s ON s.token = a.share LEFT JOIN members m ON m.id = s.member
               WHERE a.space=? ORDER BY a.id DESC LIMIT ?""", (space, limit)).fetchall()
    return [dict(r) for r in rows]
