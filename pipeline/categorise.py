import sqlite3
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from pipeline.cleaning import clean_narration
from pipeline.rules import match_rule, seed_categories

DB_PATH = Path("data/fintrack.db")
MODEL_PATH = Path("ml/category_model.joblib")
VERSION_PATH = Path("ml/model_version.txt")


def categorise_all(only_new=True):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    category_ids = seed_categories(conn)
    rules = list(pd.read_csv("data/rules.csv").itertuples(index=False, name=None))
    model = joblib.load(MODEL_PATH)
    model_version = VERSION_PATH.read_text().strip() if VERSION_PATH.exists() else "ml-v1"

    df = pd.read_sql(
        """SELECT txn_id, raw_description, amount_paise, txn_type, payment_mode
           FROM transactions WHERE user_corrected = 0""" + (" AND category_id IS NULL" if only_new else ""),
        conn,
    )
    if df.empty:
        conn.close()
        print("Nothing to categorise")
        return 0, 0
    df["clean_text"] = df["raw_description"].map(clean_narration)
    df["log_amount"] = np.log1p(df["amount_paise"] / 100)

    probabilities = model.predict_proba(df)
    ml_category = model.classes_[probabilities.argmax(axis=1)]
    ml_confidence = probabilities.max(axis=1)

    by_rules = by_ml = 0
    for i, row in enumerate(df.itertuples()):
        rule_category = match_rule(row.clean_text, rules)
        if rule_category:
            category, confidence, version = rule_category, 1.0, "rules"
            by_rules += 1
        else:
            category, confidence, version = ml_category[i], float(ml_confidence[i]), model_version
            by_ml += 1
        category_id = category_ids[category]
        conn.execute(
            "UPDATE transactions SET category_id = ? WHERE txn_id = ?",
            (category_id, row.txn_id),
        )
        conn.execute(
            """INSERT INTO ml_predictions (txn_id, model_version, predicted_category_id, confidence)
               VALUES (?, ?, ?, ?)""",
            (row.txn_id, version, category_id, round(confidence, 4)),
        )
    conn.commit()
    conn.close()
    print(f"Categorised {by_rules + by_ml} transactions: {by_rules} by rules, {by_ml} by ML")
    return by_rules, by_ml


if __name__ == "__main__":
    categorise_all(only_new=False)