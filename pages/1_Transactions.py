import sqlite3

import pandas as pd
import streamlit as st

from pipeline.corrections import save_corrections

DB_PATH = "data/fintrack.db"
REVIEW_THRESHOLD = 0.70

st.set_page_config(page_title="Transactions", layout="wide")
st.title("Transactions")


def load_data():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql(
        """SELECT t.txn_id, t.txn_date, t.raw_description, t.txn_type,
                  t.amount_paise / 100.0 AS amount, c.name AS category,
                  p.confidence, t.user_corrected
           FROM transactions t
           LEFT JOIN categories c USING (category_id)
           LEFT JOIN ml_predictions p ON p.pred_id = (
               SELECT MAX(pred_id) FROM ml_predictions WHERE txn_id = t.txn_id)
           ORDER BY t.txn_date DESC""",
        conn,
    )
    categories = [row[0] for row in conn.execute("SELECT name FROM categories ORDER BY name")]
    conn.close()
    return df, categories


df, categories = load_data()

col1, col2, col3 = st.columns([2, 1, 1])
search = col1.text_input("Search narration")
category_filter = col2.selectbox("Category", ["All"] + categories)
review_only = col3.checkbox("Only needs review")

view = df
if search:
    view = view[view["raw_description"].str.contains(search, case=False)]
if category_filter != "All":
    view = view[view["category"] == category_filter]
if review_only:
    view = view[(view["confidence"] < REVIEW_THRESHOLD) & (view["user_corrected"] == 0)]

view = view.assign(confidence=view["confidence"] * 100)

st.caption(f"Showing {len(view)} of {len(df)} transactions. Edit the Category column, then click Save.")

edited = st.data_editor(
    view,
    column_config={
        "txn_id": None,
        "user_corrected": st.column_config.CheckboxColumn("Corrected", disabled=True),
        "category": st.column_config.SelectboxColumn("Category", options=categories, required=True),
        "confidence": st.column_config.ProgressColumn("Confidence", min_value=0, max_value=100, format="%.0f%%"),
        "amount": st.column_config.NumberColumn("Amount (₹)", format="%.2f"),
    },
    disabled=["txn_date", "raw_description", "txn_type", "amount", "confidence"],
    hide_index=True,
    width="stretch",
    height=500,
)

changed = edited[edited["category"] != view["category"]]
if st.button(f"Save {len(changed)} correction(s)", disabled=changed.empty, type="primary"):
    count = save_corrections(zip(changed["txn_id"], changed["category"]))
    st.success(f"Saved {count} correction(s). They will be used at the next retrain.")
    st.rerun()