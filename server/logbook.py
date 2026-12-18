"""
logbook.py -- the written record.

Two places every event goes:
  1. logs/doorbell.log -- plain text, timestamped, rotating. Openable in
     Notepad, pasteable into a report, survives restarts.
  2. doorbell.db (see store.py) -- structured, queryable, drives the dashboard.

The text log exists because a .db file is awkward to show anyone. The database
exists because text is awkward to count. Both are written for every event, so
they cannot disagree.

Rotation keeps 5 files of 1 MB. A doorbell writes a few lines a day, so that
is years of history, but it can never fill a disk.
"""

import datetime as _dt
import logging
import logging.handlers
import sys
from pathlib import Path

LOG_DIR = Path(__file__).with_name("logs")
LOG_FILE = LOG_DIR / "doorbell.log"
MAX_BYTES = 1_000_000
BACKUPS = 5

_log = None


class Clock12(logging.Formatter):
    """Timestamps on a 12-hour clock.

    strftime's unpadded 12-hour code is %-I on Linux and %#I on Windows, and
    %p follows the machine's locale, so the time is assembled by hand instead.
    """

    def formatTime(self, record, datefmt=None):
        dt = _dt.datetime.fromtimestamp(record.created)
        hour = dt.hour % 12 or 12
        meridiem = "AM" if dt.hour < 12 else "PM"
        return f"{dt:%Y-%m-%d} {hour}:{dt:%M:%S} {meridiem}"


def init(name="doorbell"):
    """Set up console + file logging. Safe to call more than once."""
    global _log
    if _log is not None:
        return _log

    LOG_DIR.mkdir(exist_ok=True)

    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    logger.propagate = False

    # File: full timestamp, for the record.
    fh = logging.handlers.RotatingFileHandler(
        LOG_FILE, maxBytes=MAX_BYTES, backupCount=BACKUPS, encoding="utf-8")
    fh.setFormatter(Clock12("%(asctime)s  %(levelname)-7s  %(message)s"))
    logger.addHandler(fh)

    # Console: bare message, so the terminal stays readable while you watch it.
    ch = logging.StreamHandler(sys.stdout)
    ch.setFormatter(logging.Formatter("  %(message)s"))
    logger.addHandler(ch)

    _log = logger
    return logger


def get():
    return _log if _log is not None else init()


def path():
    return LOG_FILE
