"""
store.py -- the press log.

A single SQLite file (doorbell.db) holds every event the Arduino reports.
SQLite is used rather than a cloud database because the whole system has to
run on a laptop with no hosting account, and the file is trivial to hand in
or inspect with any SQLite viewer.

A fresh connection is opened per call. That is slower than holding one open,
but it is also thread-safe by construction, and a doorbell generates a
handful of rows a day -- correctness matters far more than speed here.

Note the `with closing(_connect()) as conn, conn:` idiom used below. It is
two context managers, and both are needed:
    closing(...)  closes the connection
    conn          commits the transaction (or rolls it back on error)
`with sqlite3.connect(...)` alone only does the second one. Relying on it
leaks a file handle per call, which on a doorbell left running for weeks
eventually exhausts the process file-descriptor limit.
"""

import sqlite3
import datetime as _dt
from contextlib import closing
from pathlib import Path

DB_PATH = Path(__file__).with_name("doorbell.db")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS presses (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ts_utc      TEXT    NOT NULL,   -- ISO-8601, authoritative timestamp
    ts_local    TEXT    NOT NULL,   -- human readable, for the dashboard
    device_count INTEGER,           -- the Arduino's own press counter
    device_ms   INTEGER,            -- Arduino millis(), for correlating logs
    notified    INTEGER NOT NULL DEFAULT 0,  -- 1 = push delivered
    channel     TEXT,               -- 'telegram' / 'console' / ...
    detail      TEXT                -- error text when notified = 0
);
CREATE TABLE IF NOT EXISTS events (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    ts_utc   TEXT NOT NULL,
    kind     TEXT NOT NULL,         -- COOLDOWN / RDY / RAW / ERROR
    detail   TEXT
);
CREATE TABLE IF NOT EXISTS settings (
    key    TEXT PRIMARY KEY,
    value  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_presses_ts ON presses(ts_utc DESC);
"""


def _connect():
    conn = sqlite3.connect(DB_PATH, timeout=5)
    conn.row_factory = sqlite3.Row
    # WAL lets the dashboard read while the bridge is writing a press.
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init():
    """Create the database and tables if they do not exist yet."""
    with closing(_connect()) as conn, conn:
        conn.executescript(_SCHEMA)


def fmt12(dt):
    """Local time on a 12-hour clock: "2026-12-17 8:46:58 PM".

    Built by hand rather than with strftime's %-I (Linux) or %#I (Windows),
    which are not portable, and with AM/PM spelled out rather than %p, whose
    output depends on the machine's locale. The date stays YYYY-MM-DD so the
    "presses today" query can still match on a date prefix.
    """
    hour = dt.hour % 12 or 12
    meridiem = "AM" if dt.hour < 12 else "PM"
    return f"{dt:%Y-%m-%d} {hour}:{dt:%M:%S} {meridiem}"


def _now():
    utc = _dt.datetime.now(_dt.timezone.utc)
    return utc.isoformat(timespec="seconds"), fmt12(_dt.datetime.now())


def log_press(device_count=None, device_ms=None):
    """Record an accepted press. Returns the new row id."""
    ts_utc, ts_local = _now()
    with closing(_connect()) as conn, conn:
        cur = conn.execute(
            "INSERT INTO presses (ts_utc, ts_local, device_count, device_ms) VALUES (?,?,?,?)",
            (ts_utc, ts_local, device_count, device_ms),
        )
        return cur.lastrowid


def mark_notified(press_id, ok, channel, detail=None):
    """Update a press row once the notification attempt has finished."""
    with closing(_connect()) as conn, conn:
        conn.execute(
            "UPDATE presses SET notified=?, channel=?, detail=? WHERE id=?",
            (1 if ok else 0, channel, detail, press_id),
        )


def log_event(kind, detail=None):
    ts_utc, _ = _now()
    with closing(_connect()) as conn, conn:
        conn.execute("INSERT INTO events (ts_utc, kind, detail) VALUES (?,?,?)",
                     (ts_utc, kind, detail))


def recent_presses(limit=50):
    with closing(_connect()) as conn:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM presses ORDER BY id DESC LIMIT ?", (limit,))]


def get_setting(key, default=None):
    """Settings live here rather than in config.ini: that file holds the bot
    token and hand-written comments, and rewriting it at runtime risks both."""
    with closing(_connect()) as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_setting(key, value):
    with closing(_connect()) as conn, conn:
        conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, str(value)))


def recent_events(limit=30):
    """System events (connects, cooldowns, errors) for the dashboard."""
    with closing(_connect()) as conn:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM events ORDER BY id DESC LIMIT ?", (limit,))]


def all_presses():
    """Every press, oldest first -- the order you want in a spreadsheet."""
    with closing(_connect()) as conn:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM presses ORDER BY id ASC")]


def stats():
    """Totals for the dashboard header."""
    today = _dt.datetime.now().strftime("%Y-%m-%d")
    with closing(_connect()) as conn:
        total = conn.execute("SELECT COUNT(*) c FROM presses").fetchone()["c"]
        today_n = conn.execute(
            "SELECT COUNT(*) c FROM presses WHERE ts_local LIKE ?", (today + "%",)
        ).fetchone()["c"]
        failed = conn.execute(
            "SELECT COUNT(*) c FROM presses WHERE notified=0").fetchone()["c"]
        last = conn.execute(
            "SELECT ts_local FROM presses ORDER BY id DESC LIMIT 1").fetchone()
    return {
        "total": total,
        "today": today_n,
        "failed": failed,
        "last": last["ts_local"] if last else None,
    }
