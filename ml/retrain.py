import sqlite3
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from ml.train import build_model
from pipeline.categorise import categorise_all
from pipeline.cleaning import clean_narration

DB_PATH = Path("data/fintrack.db")
MODEL_PATH = Path("ml/category_model.joblib")
VERSION_PATH = Path("ml/model_version.txt")


def load_labelled_data():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql(
        """SELECT t.ref_no, t.raw_description, t.amount_paise, t.txn_type, t.payment_mode,
                  t.user_corrected, c.name AS corrected_category
           FROM transactions t LEFT JOIN categories c USING (category_id)""",
        conn,
    )
    conn.close()
    history = pd.read_csv("data/ground_truth.csv")
    df = df.merge(history, on="ref_no", how="left")
    # Ravi's corrections win over history; rows with neither have no label yet
    df["label"] = df["corrected_category"].where(df["user_corrected"] == 1, df["true_category"])
    df = df[df["label"].notna()].copy()
    df["clean_text"] = df["raw_description"].map(clean_narration)
    df["log_amount"] = np.log1p(df["amount_paise"] / 100)
    return df


def retrain():
    df = load_labelled_data()
    corrections = int(df["user_corrected"].sum())
    model = build_model().fit(df, df["label"])
    joblib.dump(model, MODEL_PATH)
    version = "ml-" + datetime.now().strftime("%Y%m%d-%H%M")
    VERSION_PATH.write_text(version)
    print(f"Retrained {version} on {len(df)} labelled rows ({corrections} from your corrections)")
    categorise_all(only_new=False)
    return version


if __name__ == "__main__":
    retrain()