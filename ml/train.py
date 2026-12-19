import sqlite3
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import GroupShuffleSplit, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder

from pipeline.cleaning import clean_narration
from pipeline.rules import match_rule

DB_PATH = Path("data/fintrack.db")
MODEL_PATH = Path("ml/category_model.joblib")


def load_data():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql(
        "SELECT ref_no, raw_description, amount_paise, txn_type, payment_mode FROM transactions",
        conn,
    )
    conn.close()
    truth = pd.read_csv("data/ground_truth.csv")
    df = df.merge(truth, on="ref_no")
    df["clean_text"] = df["raw_description"].map(clean_narration)
    df["log_amount"] = np.log1p(df["amount_paise"] / 100)
    return df


def build_model():
    features = ColumnTransformer([
        ("text", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4)), "clean_text"),
        ("type", OneHotEncoder(handle_unknown="ignore"), ["txn_type", "payment_mode"]),
        ("amount", FunctionTransformer(), ["log_amount"]),
    ])
    return Pipeline([
        ("features", features),
        ("classifier", LogisticRegression(max_iter=2000, C=10)),
    ])


def rules_then_ml(model, test, rules):
    ml_pred = model.predict(test)
    rule_pred = test["clean_text"].map(lambda t: match_rule(t, rules))
    return rule_pred.fillna(pd.Series(ml_pred, index=test.index))


def main():
    df = load_data()
    rules = list(pd.read_csv("data/rules.csv").itertuples(index=False, name=None))
    y = df["true_category"]

    # Test 1: random split (merchants in the test set were also seen in training)
    train, test = train_test_split(df, test_size=0.25, random_state=42, stratify=y)
    model = build_model().fit(train, train["true_category"])
    acc_random = accuracy_score(test["true_category"], rules_then_ml(model, test, rules))

    # Test 2: unseen merchants (no merchant appears in both train and test)
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=7)
    train_idx, test_idx = next(splitter.split(df, y, groups=df["clean_text"]))
    train2, test2 = df.iloc[train_idx], df.iloc[test_idx]
    model2 = build_model().fit(train2, train2["true_category"])
    pred2 = rules_then_ml(model2, test2, rules)
    acc_unseen = accuracy_score(test2["true_category"], pred2)

    rules_only = test["clean_text"].map(lambda t: match_rule(t, rules))
    acc_rules = (rules_only == test["true_category"]).mean()

    print(f"Rules only (baseline):          {acc_rules:.1%}")
    print(f"Rules + ML, known merchants:    {acc_random:.1%}")
    print(f"Rules + ML, unseen merchants:   {acc_unseen:.1%}")
    print("\nUnseen-merchant report:")
    print(classification_report(test2["true_category"], pred2, zero_division=0))

    final = build_model().fit(df, y)
    MODEL_PATH.parent.mkdir(exist_ok=True)
    joblib.dump(final, MODEL_PATH)
    print(f"Final model trained on all {len(df)} rows and saved to {MODEL_PATH}")


if __name__ == "__main__":
    main()