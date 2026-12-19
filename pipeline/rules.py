import re
import sqlite3
from pathlib import Path

import pandas as pd

from pipeline.cleaning import clean_narration

DB_PATH = Path("data/fintrack.db")
RULES_PATH = Path("data/rules.csv")
INCOME_CATEGORIES = {"Sales receipts"}


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def seed_categories(conn):
    names = pd.read_csv("data/ground_truth.csv")["true_category"].unique()
    for name in sorted(names):
        kind = "income" if name in INCOME_CATEGORIES else "expense"
        conn.execute(
            "INSERT OR IGNORE INTO categories (name, kind) VALUES (?, ?)", (name, kind)
        )
    return dict(conn.execute("SELECT name, category_id FROM categories").fetchall())


def match_rule(clean_text, rules):
    for keyword, category in rules:
        if re.search(rf"\b{re.escape(keyword)}\b", clean_text):
            return category
    return None


def apply_rules():
    rules = list(pd.read_csv(RULES_PATH).itertuples(index=False, name=None))
    conn = get_connection()
    category_ids = seed_categories(conn)

    rows = conn.execute(
        "SELECT txn_id, raw_description FROM transactions WHERE user_corrected = 0"
    ).fetchall()
    updates = []
    for txn_id, raw in rows:
        category = match_rule(clean_narration(raw), rules)
        updates.append((category_ids.get(category), txn_id))

    conn.executemany("UPDATE transactions SET category_id = ? WHERE txn_id = ?", updates)
    conn.commit()
    conn.close()
    matched = sum(1 for cat_id, _ in updates if cat_id is not None)
    print(f"Rules matched {matched} of {len(updates)} transactions")


def evaluate():
    conn = get_connection()
    db = pd.read_sql(
        """SELECT t.ref_no, c.name AS predicted
           FROM transactions t LEFT JOIN categories c USING (category_id)""",
        conn,
    )
    conn.close()
    truth = pd.read_csv("data/ground_truth.csv")
    df = truth.merge(db, on="ref_no")

    covered = df["predicted"].notna()
    correct = df["predicted"] == df["true_category"]
    print(f"Coverage: {covered.mean():.1%} of transactions got a rule")
    print(f"Precision: {correct[covered].mean():.1%} of rule matches were correct")
    print(f"Overall accuracy: {correct.mean():.1%}  <- the baseline ML must beat")

    per_cat = df.assign(covered=covered).groupby("true_category")["covered"].mean()
    print("\nCoverage by category:")
    print(per_cat.sort_values().map("{:.0%}".format).to_string())


if __name__ == "__main__":
    apply_rules()
    evaluate()