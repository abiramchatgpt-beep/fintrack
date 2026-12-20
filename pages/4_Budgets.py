import sqlite3

import pandas as pd
import streamlit as st

DB_PATH = "data/fintrack.db"

st.set_page_config(page_title="Budgets", layout="wide")
st.title("Budgets")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


conn = get_connection()
months = [row[0] for row in conn.execute(
    "SELECT DISTINCT substr(txn_date, 1, 7) FROM transactions ORDER BY 1 DESC")]
categories = dict(conn.execute(
    "SELECT name, category_id FROM categories WHERE kind = 'expense' ORDER BY name").fetchall())
conn.close()

month = st.selectbox("Month", months)

with st.form("set_budget", clear_on_submit=True):
    st.write("**Set a monthly limit**")
    col1, col2 = st.columns(2)
    category = col1.selectbox("Category", list(categories))
    limit = col2.number_input("Limit (₹)", min_value=100, step=1000, value=10000)
    if st.form_submit_button("Save budget", type="primary"):
        conn = get_connection()
        conn.execute(
            """INSERT INTO budgets (user_id, category_id, month, limit_paise)
               VALUES (1, ?, ?, ?)
               ON CONFLICT (user_id, category_id, month)
               DO UPDATE SET limit_paise = excluded.limit_paise""",
            (categories[category], month, int(limit * 100)),
        )
        conn.commit()
        conn.close()
        st.success(f"Budget for {category} in {month} set to ₹{limit:,.0f}")

conn = get_connection()
status = pd.read_sql(
    """SELECT c.name AS category,
              b.limit_paise / 100.0 AS budget,
              COALESCE(SUM(t.amount_paise), 0) / 100.0 AS spent
       FROM budgets b
       JOIN categories c USING (category_id)
       LEFT JOIN transactions t
              ON t.category_id = b.category_id
             AND t.txn_type = 'debit'
             AND substr(t.txn_date, 1, 7) = b.month
       WHERE b.month = ?
       GROUP BY c.name, b.limit_paise
       ORDER BY spent * 1.0 / b.limit_paise DESC""",
    conn,
    params=(month,),
)
conn.close()

if status.empty:
    st.info(f"No budgets for {month} yet. Set one above.")
    st.stop()

status["used"] = status["spent"] / status["budget"]
over = status[status["used"] > 1]

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total budget", f"₹{status['budget'].sum():,.0f}")
col2.metric("Spent", f"₹{status['spent'].sum():,.0f}")
col3.metric("Remaining", f"₹{status['budget'].sum() - status['spent'].sum():,.0f}")
col4.metric("Over budget", len(over))

for row in status.itertuples():
    label = f"**{row.category}**: ₹{row.spent:,.0f} of ₹{row.budget:,.0f} ({row.used:.0%})"
    if row.used > 1:
        st.error(f"{label}, over by ₹{row.spent - row.budget:,.0f}")
    elif row.used > 0.8:
        st.warning(label)
    else:
        st.write(label)
    st.progress(min(row.used, 1.0))