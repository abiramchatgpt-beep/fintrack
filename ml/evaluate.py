import sqlite3
from pathlib import Path

import pandas as pd

DB_PATH = Path("data/fintrack.db")
REVIEW_THRESHOLD = 0.70


def evaluate_december():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql(
        """SELECT t.ref_no, c.name AS category, t.user_corrected, p.confidence
           FROM transactions t
           JOIN categories c USING (category_id)
           LEFT JOIN ml_predictions p ON p.pred_id = (
               SELECT MAX(pred_id) FROM ml_predictions WHERE txn_id = t.txn_id)
           WHERE t.ref_no LIKE 'D%'""",
        conn,
    )
    conn.close()
    truth = pd.read_csv("data/ground_truth_december.csv")
    df = truth.merge(df, on="ref_no")
    correct = df["category"] == df["true_category"]
    untouched = df["user_corrected"] == 0
    review = ((df["confidence"] < REVIEW_THRESHOLD) & untouched).sum()
    print(f"December: {len(df)} rows, {int((~untouched).sum())} corrected by hand")
    print(f"All December categories correct:  {correct.mean():.1%}")
    print(f"Model accuracy on untouched rows: {correct[untouched].mean():.1%}")
    print(f"Still needs review (<{REVIEW_THRESHOLD:.0%} confidence): {review}")
    return correct.mean()


if __name__ == "__main__":
    evaluate_december()