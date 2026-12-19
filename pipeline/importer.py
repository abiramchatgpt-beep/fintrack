import sqlite3
from pathlib import Path

import pandas as pd

from pipeline.cleaning import detect_payment_mode

DB_PATH = Path("data/fintrack.db")

# The mapping spec: how each bank's columns map to our standard fields
BANK_FORMATS = {
    "A": {
        "account_name": "Bank A Current Account",
        "date": "Date", "date_format": "%Y-%m-%d",
        "narration": "Narration", "ref": "Ref No",
        "debit": "Withdrawal Amt", "credit": "Deposit Amt",
    },
    "B": {
        "account_name": "Bank B Current Account",
        "date": "Txn Date", "date_format": "%d-%m-%Y",
        "narration": "Description", "ref": "Reference",
        "amount": "Amount", "drcr": "Dr/Cr",
    },
    "C": {
        "account_name": "Bank C Current Account",
        "date": "Value Date", "date_format": "%d/%m/%y",
        "narration": "Transaction Remarks", "ref": "Chq/Ref No",
        "debit": "Debit", "credit": "Credit",
    },
}


def to_number(column):
    cleaned = column.astype(str).str.replace(",", "", regex=False).str.strip()
    return pd.to_numeric(cleaned, errors="coerce")


def standardise(raw, fmt):
    out = pd.DataFrame()
    out["txn_date"] = pd.to_datetime(
        raw[fmt["date"]], format=fmt["date_format"], errors="coerce"
    ).dt.strftime("%Y-%m-%d")
    out["raw_description"] = raw[fmt["narration"]].astype(str).str.strip()
    out["ref_no"] = raw[fmt["ref"]].astype(str).str.strip()

    if "amount" in fmt:
        amount = to_number(raw[fmt["amount"]])
        out["txn_type"] = raw[fmt["drcr"]].str.upper().map({"DR": "debit", "CR": "credit"})
    else:
        debit = to_number(raw[fmt["debit"]])
        credit = to_number(raw[fmt["credit"]])
        out["txn_type"] = debit.notna().map({True: "debit", False: "credit"})
        amount = debit.fillna(credit)

    out["amount_paise"] = (amount * 100).round().astype("Int64")
    out["payment_mode"] = out["raw_description"].map(detect_payment_mode)

    bad = out["txn_date"].isna() | out["amount_paise"].isna() | out["txn_type"].isna()
    return out[~bad], int(bad.sum())


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def get_or_create_account(conn, account_name):
    conn.execute(
        "INSERT OR IGNORE INTO users (user_id, name, email) VALUES (1, 'Demo SME', 'demo@fintrack.local')"
    )
    row = conn.execute(
        "SELECT account_id FROM accounts WHERE account_name = ?", (account_name,)
    ).fetchone()
    if row:
        return row[0]
    cur = conn.execute(
        "INSERT INTO accounts (user_id, account_name, account_type) VALUES (1, ?, 'current')",
        (account_name,),
    )
    return cur.lastrowid


def import_statement(csv_path, bank_code):
    fmt = BANK_FORMATS[bank_code]
    raw = pd.read_csv(csv_path, dtype=str)
    clean, skipped_bad = standardise(raw, fmt)

    conn = get_connection()
    account_id = get_or_create_account(conn, fmt["account_name"])
    cur = conn.execute(
        "INSERT INTO import_batches (user_id, source_file) VALUES (1, ?)",
        (Path(csv_path).name,),
    )
    batch_id = cur.lastrowid

    before = conn.total_changes
    conn.executemany(
        """INSERT OR IGNORE INTO transactions
           (account_id, batch_id, ref_no, txn_date, amount_paise, txn_type, raw_description, payment_mode)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        [
            (account_id, batch_id, r.ref_no, r.txn_date, int(r.amount_paise), r.txn_type, r.raw_description, r.payment_mode)
            for r in clean.itertuples()
        ],
    )
    inserted = conn.total_changes - before
    conn.execute("UPDATE import_batches SET row_count = ? WHERE batch_id = ?", (inserted, batch_id))
    conn.commit()
    conn.close()

    duplicates = len(clean) - inserted
    print(f"{Path(csv_path).name}: {inserted} imported, {duplicates} duplicates skipped, {skipped_bad} invalid rows skipped")
    return inserted


if __name__ == "__main__":
    for code in BANK_FORMATS:
        import_statement(f"data/bank_{code.lower()}_statement.csv", code)