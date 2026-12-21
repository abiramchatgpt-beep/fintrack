import sqlite3

import pandas as pd
import plotly.express as px
import streamlit as st

from pathlib import Path

@st.cache_resource
def build_demo():
    if not Path("data/fintrack.db").exists():
        import scripts.setup_demo


DB_PATH = "data/fintrack.db"
REVIEW_THRESHOLD = 0.70

st.set_page_config(page_title="FinTrack", layout="wide")
build_demo()


def load_transactions():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql(
        """SELECT t.txn_id, t.txn_date, t.raw_description, t.amount_paise, t.txn_type,
                  t.payment_mode, c.name AS category, p.confidence
           FROM transactions t
           LEFT JOIN categories c USING (category_id)
           LEFT JOIN ml_predictions p ON p.pred_id = (
               SELECT MAX(pred_id) FROM ml_predictions WHERE txn_id = t.txn_id)""",
        conn,
    )
    conn.close()
    df["amount"] = df["amount_paise"] / 100
    df["month"] = df["txn_date"].str[:7]
    return df


st.title("FinTrack")
st.caption("Automatic transaction categorisation for small businesses")

df = load_transactions()
if df.empty:
    st.info("No transactions yet. Import a statement first.")
    st.stop()

months = sorted(df["month"].unique(), reverse=True)
month = st.selectbox("Month", months)
this_month = df[df["month"] == month]

income = this_month.loc[this_month["txn_type"] == "credit", "amount"].sum()
expenses = this_month.loc[this_month["txn_type"] == "debit", "amount"].sum()
needs_review = (this_month["confidence"] < REVIEW_THRESHOLD).sum()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Income", f"₹{income:,.0f}")
col2.metric("Expenses", f"₹{expenses:,.0f}")
col3.metric("Net", f"₹{income - expenses:,.0f}")
col4.metric("Needs review", int(needs_review))

left, right = st.columns(2)

spend = (
    this_month[this_month["txn_type"] == "debit"]
    .groupby("category", as_index=False)["amount"].sum()
    .sort_values("amount")
)
left.subheader("Spend by category")
left.plotly_chart(
    px.bar(spend, x="amount", y="category", orientation="h", labels={"amount": "₹", "category": ""}),
    width="stretch",
)

trend = (
    df[df["txn_type"] == "debit"].groupby("month", as_index=False)["amount"].sum()
)
right.subheader("Monthly expenses")
right.plotly_chart(
    px.bar(trend, x="month", y="amount", labels={"amount": "₹", "month": ""}),
    width="stretch",
)

st.subheader("Recent transactions")
recent = this_month.sort_values("txn_date", ascending=False).head(10)
st.dataframe(
    recent[["txn_date", "raw_description", "category", "txn_type", "amount", "confidence"]],
    hide_index=True,
    width="stretch",
)