import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from pipeline.cleaning import clean_narration

DB_PATH = Path("data/fintrack.db")
DUPLICATE_WINDOW_DAYS = 3


def load():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql(
        """SELECT txn_id, account_id, txn_date, raw_description, amount_paise, txn_type,
                  anomaly_score, is_anomaly
           FROM transactions""",
        conn,
    )
    conn.close()
    df["merchant"] = df["raw_description"].map(clean_narration)
    df["amount"] = df["amount_paise"] / 100
    df["date"] = pd.to_datetime(df["txn_date"])
    return df


def add_features(df):
    median = df.groupby("merchant")["amount"].transform("median")
    df["vs_usual"] = np.log(df["amount"] / median)
    return df


def find_duplicates(df):
    df = df.sort_values("date")
    gap = df.groupby(["account_id", "merchant", "amount_paise"])["date"].diff().dt.days
    return df.index[gap <= DUPLICATE_WINDOW_DAYS]


def detect_anomalies(contamination=0.005):
    df = add_features(load())
    features = df[["vs_usual"]]

    model = IsolationForest(n_estimators=200, contamination=contamination, random_state=42)
    model.fit(features)
    raw = -model.score_samples(features)
    df["anomaly_score"] = (raw - raw.min()) / (raw.max() - raw.min())
    df["is_anomaly"] = (model.predict(features) == -1).astype(int)
    df.loc[find_duplicates(df), ["is_anomaly", "anomaly_score"]] = [1, 1.0]

    conn = sqlite3.connect(DB_PATH)
    conn.executemany(
        "UPDATE transactions SET anomaly_score = ?, is_anomaly = ? WHERE txn_id = ?",
        [(round(float(s), 4), int(a), int(t)) for s, a, t in
         zip(df["anomaly_score"], df["is_anomaly"], df["txn_id"])],
    )
    conn.commit()
    conn.close()
    print(f"Checked {len(df)} transactions, flagged {int(df['is_anomaly'].sum())} as unusual")
    return df


def explain(row):
    if row["anomaly_score"] >= 1.0:
        return "Possible duplicate payment"
    times = np.exp(row["vs_usual"])
    if times >= 1:
        return f"{times:.1f}x the usual amount for this merchant"
    return f"Only {times:.0%} of the usual amount for this merchant"


def flagged_with_reasons():
    df = add_features(load())
    flagged = df[df["is_anomaly"] == 1].sort_values("anomaly_score", ascending=False)
    return flagged.assign(reason=flagged.apply(explain, axis=1))


if __name__ == "__main__":
    detect_anomalies()
    flagged = flagged_with_reasons()
    print(flagged[["txn_date", "raw_description", "amount", "anomaly_score", "reason"]].head(15).to_string(index=False))