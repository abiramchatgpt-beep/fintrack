import re
import sqlite3
from pathlib import Path

DB_PATH = Path("data/fintrack.db")

NOISE_WORDS = {
    "upi", "neft", "imps", "rtgs", "pos", "cr",
    "paid", "via", "gpay", "phonepe",
    "hdfc", "sbin", "icic", "itns",
}


def clean_narration(text):
    t = str(text).lower()
    t = re.sub(r"@[a-z]+", " ", t)
    t = re.sub(r"\d+", " ", t)
    t = re.sub(r"[^a-z ]", " ", t)
    words = [w for w in t.split() if w not in NOISE_WORDS and len(w) > 1]
    return " ".join(words)


def detect_payment_mode(text):
    t = str(text).upper()
    if "CHG" in t or "CHARGES" in t:
        return "BANK_CHARGE"
    for mode in ["UPI", "NEFT", "IMPS", "RTGS"]:
        if t.startswith(mode):
            return mode
    if t.startswith("POS"):
        return "CARD"
    return "OTHER"


def update_payment_modes():
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("SELECT txn_id, raw_description FROM transactions").fetchall()
    conn.executemany(
        "UPDATE transactions SET payment_mode = ? WHERE txn_id = ?",
        [(detect_payment_mode(desc), txn_id) for txn_id, desc in rows],
    )
    conn.commit()
    conn.close()
    print(f"payment_mode set for {len(rows)} transactions")


if __name__ == "__main__":
    examples = [
        "UPI/688343096/rkstores@okaxis/Paid via GPay",
        "Neft/627983834/Sri Ganesh Traders/Hdfc",
        "NEFT/398704996/SALARY RAMESH K",
        "POS INDIAN OIL PETROL PUMP BANGALORE",
        "IMPS CHG 552019384",
        "UPI/CR/120394857/sunrisestores@okaxis",
    ]
    for e in examples:
        print(f"{e:<45} -> {clean_narration(e):<35} [{detect_payment_mode(e)}]")
    update_payment_modes()