from pipeline.anomalies import detect_anomalies
from pathlib import Path

import pandas as pd
import streamlit as st

from pipeline.categorise import categorise_all
from pipeline.importer import BANK_FORMATS, import_statement

UPLOAD_DIR = Path("data/uploads")

st.set_page_config(page_title="Import", layout="wide")
st.title("Import bank statement")
st.caption("Step 1: choose the bank. Step 2: upload its CSV. Step 3: check the preview and import.")

bank = st.selectbox(
    "Bank format",
    list(BANK_FORMATS),
    format_func=lambda code: BANK_FORMATS[code]["account_name"],
)
uploaded = st.file_uploader("Statement CSV", type="csv")

if uploaded is not None:
    preview = pd.read_csv(uploaded, dtype=str)
    expected = {v for k, v in BANK_FORMATS[bank].items() if k not in ("account_name", "date_format")}
    missing = expected - set(preview.columns)

    st.write(f"**{len(preview)} rows found.** First 5 rows:")
    st.dataframe(preview.head(), hide_index=True, width="stretch")

    if missing:
        st.error(f"This file doesn't match the {bank} format. Missing columns: {', '.join(sorted(missing))}")
    elif st.button("Import and categorise", type="primary"):
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        path = UPLOAD_DIR / uploaded.name
        path.write_bytes(uploaded.getvalue())

        with st.spinner("Importing..."):
            inserted = import_statement(path, bank)
            by_rules, by_ml = categorise_all(only_new=True)
            detect_anomalies()

        duplicates = len(preview) - inserted
        st.success(f"Imported {inserted} new transactions ({duplicates} duplicates skipped).")
        if inserted:
            st.info(f"Categorised {by_rules} by rules and {by_ml} by ML. Check the Transactions page.")