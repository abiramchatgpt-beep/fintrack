import streamlit as st

st.set_page_config(page_title="FinTrack", layout="wide")

st.title("FinTrack")
st.caption("Automatic transaction categorisation for small businesses")

col1, col2, col3 = st.columns(3)

col1.metric("Transactions this month", 0)
col2.metric("Auto-categorised", "0%")
col3.metric("Needs review", 0)
