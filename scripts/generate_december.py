import random
from datetime import date, timedelta

import pandas as pd

random.seed(2026)

# December: some familiar merchants, plus NEW ones the model has never seen
DECEMBER = {
    "Raw material": ("debit", 8000, 120000, [
        "NEFT/{ref}/KAVERI INDUSTRIES/ICIC",
        "RTGS/{ref}/OMKAR TRADING CO",
        "UPI/{ref}/balajienterprises@ybl/Paid via GPay",
        "NEFT/{ref}/RK STEEL SUPPLIERS/ICIC",
    ]),
    "Sales receipts": ("credit", 5000, 150000, [
        "NEFT/{ref}/SAGAR DISTRIBUTORS/HDFC",
        "IMPS/{ref}/NEW ERA RETAIL",
        "NEFT/{ref}/SRI GANESH TRADERS/HDFC",
    ]),
    "Freight & logistics": ("debit", 1500, 25000, [
        "NEFT/{ref}/TCI EXPRESS",
        "UPI/{ref}/shadowfax@icici/Pickup",
        "UPI/{ref}/delhivery@icici/Shipment",
    ]),
    "Office supplies": ("debit", 300, 15000, [
        "POS SHARMA BOOK DEPOT",
        "UPI/{ref}/vijaysales@okicici/Purchase",
        "POS AMAZON PAY INDIA",
    ]),
    "Staff food & welfare": ("debit", 200, 4000, [
        "POS UDUPI GRAND HOTEL",
        "UPI/{ref}/nandini@ybl/Milk",
        "UPI/{ref}/swiggy@icici/Paid via GPay",
    ]),
    "Salaries": ("debit", 15000, 45000, ["NEFT/{ref}/SALARY RAMESH K"]),
}


def main():
    rows = []
    for i in range(150):
        category = random.choice(list(DECEMBER))
        kind, low, high, templates = DECEMBER[category]
        rows.append({
            "ref_no": f"D{i:05d}",
            "txn_date": date(2026, 12, 1) + timedelta(days=random.randint(0, 19)),
            "narration": random.choice(templates).format(ref=random.randint(100000000, 999999999)),
            "amount": round(random.uniform(low, high), 2),
            "txn_type": kind,
            "true_category": category,
        })
    df = pd.DataFrame(rows).sort_values("txn_date").reset_index(drop=True)

    statement = pd.DataFrame({
        "Date": df["txn_date"].map(lambda d: d.strftime("%Y-%m-%d")),
        "Narration": df["narration"],
        "Ref No": df["ref_no"],
        "Withdrawal Amt": df["amount"].where(df["txn_type"] == "debit"),
        "Deposit Amt": df["amount"].where(df["txn_type"] == "credit"),
        "Balance": "",
    })
    statement.to_csv("data/bank_a_december.csv", index=False)
    df[["ref_no", "true_category"]].to_csv("data/ground_truth_december.csv", index=False)
    print("Wrote data/bank_a_december.csv (150 rows) and data/ground_truth_december.csv")


if __name__ == "__main__":
    main()