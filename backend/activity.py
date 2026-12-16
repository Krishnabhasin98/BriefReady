"""Opt-in aggregate counters for API calls only. No text, IP, or user identifiers."""
import logging
import sqlite3
from .learning import db


def record(kind, clarity):
    try:
        with db() as conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS activity(
                kind TEXT PRIMARY KEY, calls INTEGER NOT NULL, clarity_sum INTEGER NOT NULL)""")
            conn.execute("""INSERT INTO activity VALUES(?,1,?)
              ON CONFLICT(kind) DO UPDATE SET calls=calls+1,
              clarity_sum=clarity_sum+excluded.clarity_sum""", (kind,clarity))
    except (OSError,sqlite3.Error):
        logging.getLogger(__name__).warning("Could not update local activity totals.")


def counts():
    with db() as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='activity'").fetchone():
            return {}
        return {r["kind"]:dict(calls=r["calls"],clarity=r["clarity_sum"]/r["calls"])
                for r in conn.execute("SELECT * FROM activity")}
