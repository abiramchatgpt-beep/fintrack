import sqlite3
from pathlib import Path

DB_PATH = Path("data/fintrack.db")


def save_corrections(changes):
    """changes: list of (txn_id, new_category_name). Returns how many rows changed."""
    changes = list(changes)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    category_ids = dict(conn.execute("SELECT name, category_id FROM categories").fetchall())
    for txn_id, category in changes:
        conn.execute(
            "UPDATE transactions SET category_id = ?, user_corrected = 1 WHERE txn_id = ?",
            (category_ids[category], int(txn_id)),
        )
    conn.commit()
    conn.close()
    return len(changes)