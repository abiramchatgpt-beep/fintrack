from pipeline.anomalies import detect_anomalies, flagged_with_reasons
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

from ml.retrain import retrain
from pipeline.corrections import save_corrections

DB_PATH = "data/fintrack.db"
VERSION_PATH = Path("ml/model_version.txt")
REVIEW_THRESHOLD = 0.70

st.set_page_config(page_title="Insights", layout="wide")
st.title("Insights")


def load_data():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql(
        """SELECT t.txn_id, t.txn_date, t.raw_description, t.amount_paise / 100.0 AS amount,
                  c.name AS category, t.user_corrected, p.confidence, p.model_version
           FROM transactions t
           LEFT JOIN categories c USING (category_id)
           LEFT JOIN ml_predictions p ON p.pred_id = (
               SELECT MAX(pred_id) FROM ml_predictions WHERE txn_id = t.txn_id)""",
        conn,
    )
    categories = [row[0] for row in conn.execute("SELECT name FROM categories ORDER BY name")]
    conn.close()
    return df, categories


df, categories = load_data()
version = VERSION_PATH.read_text().strip() if VERSION_PATH.exists() else "ml-v1"
queue = df[(df["confidence"] < REVIEW_THRESHOLD) & (df["user_corrected"] == 0)]

col1, col2, col3, col4 = st.columns(4)
col1.metric("Model version", version)
col2.metric("Decided by rules", f"{(df['model_version'] == 'rules').mean():.0%}")
col3.metric("Your corrections", int(df["user_corrected"].sum()))
col4.metric("Needs review", len(queue))

st.subheader("Review queue")
st.caption(
    f"Transactions the model is less than {REVIEW_THRESHOLD:.0%} sure about, least confident first. "
    "Fix any wrong category, then save: every row you save counts as checked by you."
)

if queue.empty:
    st.success("Nothing to review. The model is confident about everything.")
else:
    view = queue.sort_values("confidence").head(50)
    view = view.assign(confidence=view["confidence"] * 100)
    edited = st.data_editor(
        view[["txn_id", "txn_date", "raw_description", "amount", "category", "confidence"]],
        column_config={
            "txn_id": None,
            "category": st.column_config.SelectboxColumn("Category", options=categories, required=True),
            "confidence": st.column_config.ProgressColumn("Confidence", min_value=0, max_value=100, format="%.0f%%"),
            "amount": st.column_config.NumberColumn("Amount (₹)", format="%.2f"),
        },
        disabled=["txn_date", "raw_description", "amount", "confidence"],
        hide_index=True,
        width="stretch",
    )
    if st.button(f"Save review of {len(edited)} rows", type="primary"):
        count = save_corrections(zip(edited["txn_id"], edited["category"]))
        st.success(f"Saved {count} reviewed rows. Retrain to teach the model.")
        st.rerun()

st.subheader("Retrain the model")
st.caption("Learns from history plus every row you have corrected or reviewed, then re-categorises everything else.")
if st.button("Retrain now"):
    with st.spinner("Training..."):
        new_version = retrain()
    st.success(f"Model {new_version} is live. Check the review queue again.")
    st.rerun()
st.subheader("Unusual transactions")
st.caption("Possible duplicate payments, and amounts far from what you usually pay each merchant (Isolation Forest).")
if st.button("Scan for anomalies"):
    detect_anomalies()
    st.rerun()

flagged = flagged_with_reasons()
if flagged.empty:
    st.info("No unusual transactions flagged. Click Scan to check.")
else:
    st.dataframe(
        flagged[["txn_date", "raw_description", "amount", "reason", "anomaly_score"]],
        column_config={
            "amount": st.column_config.NumberColumn("Amount (₹)", format="%.2f"),
            "anomaly_score": st.column_config.ProgressColumn("Score", min_value=0, max_value=1),
        },
        hide_index=True,
        width="stretch",
    )    