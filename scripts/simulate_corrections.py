import sqlite3
import sys

import pandas as pd

from pipeline.corrections import save_corrections

# Pretend Ravi works through the review queue: lowest confidence first
how_many = int(sys.argv[1]) if len(sys.argv) > 1 else 20

conn = sqlite3.connect("data/fintrack.db")
queue = pd.read_sql(
    """SELECT t.txn_id, t.ref_no, p.confidence
       FROM transactions t
       JOIN ml_predictions p ON p.pred_id = (
           SELECT MAX(pred_id) FROM ml_predictions WHERE txn_id = t.txn_id)
       WHERE t.user_corrected = 0 AND t.ref_no LIKE 'D%'
       ORDER BY p.confidence ASC
       LIMIT ?""",
    conn,
    params=(how_many,),
)
conn.close()

truth = pd.read_csv("data/ground_truth_december.csv")
queue = queue.merge(truth, on="ref_no")
count = save_corrections(zip(queue["txn_id"], queue["true_category"]))
print(f"Ravi reviewed the {count} least-confident December transactions")