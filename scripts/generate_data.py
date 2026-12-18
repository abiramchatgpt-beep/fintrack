import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

random.seed(42)

DATA_DIR = Path("data")
START = date(2026, 6, 1)
DAYS = 183
OPENING_BALANCE = 500000

# category: (kind, min amount, max amount, how often, list of narration templates)
CATEGORIES = {
    "Sales receipts": ("credit", 5000, 150000, 18, [
        "NEFT/{ref}/SRI GANESH TRADERS/HDFC",
        "NEFT/{ref}/MAHALAXMI AGENCIES/SBIN",
        "IMPS/{ref}/KRISHNA ENTERPRISES",
        "UPI/CR/{ref}/sunrisestores@okaxis",
        "RTGS/{ref}/BLUEWAVE EXPORTS PVT LTD",
    ]),
    "Raw material": ("debit", 8000, 120000, 14, [
        "NEFT/{ref}/RK STEEL SUPPLIERS/ICIC",
        "RTGS/{ref}/PRIME POLYMERS LTD",
        "UPI/{ref}/rkstores@okaxis/Paid via GPay",
        "IMPS/{ref}/SHREE PACKAGING MATERIALS",
    ]),
    "Salaries": ("debit", 15000, 45000, 8, [
        "NEFT/{ref}/SALARY RAMESH K",
        "NEFT/{ref}/SALARY PRIYA S",
        "IMPS/{ref}/SAL ADVANCE MOHAN",
    ]),
    "Rent": ("debit", 35000, 35000, 2, [
        "NEFT/{ref}/OFFICE RENT LAKSHMI PROPERTIES",
        "UPI/{ref}/rent.lakshmiprop@okhdfc/Rent",
    ]),
    "Electricity": ("debit", 3000, 12000, 2, [
        "BESCOM BILL PAY {ref}",
        "UPI/{ref}/bescom@ybl/Electricity",
    ]),
    "Internet & phone": ("debit", 600, 2500, 3, [
        "AIRTEL BROADBAND {ref}",
        "UPI/{ref}/jio@ybl/Recharge",
        "ACT FIBERNET BILL {ref}",
    ]),
    "Freight & logistics": ("debit", 1500, 25000, 7, [
        "UPI/{ref}/delhivery@icici/Shipment",
        "NEFT/{ref}/VRL LOGISTICS LTD",
        "IMPS/{ref}/SAFEXPRESS PVT LTD",
        "UPI/{ref}/porter@axl/Delivery",
    ]),
    "Fuel & travel": ("debit", 300, 6000, 8, [
        "POS INDIAN OIL PETROL PUMP BANGALORE",
        "POS HP PETROL MG ROAD",
        "UPI/{ref}/uber@hdfcbank/Trip",
        "UPI/{ref}/irctc@sbi/Ticket",
    ]),
    "Staff food & welfare": ("debit", 200, 4000, 8, [
        "UPI/{ref}/swiggy@icici/Paid via GPay",
        "UPI/{ref}/zomato@hdfcbank/Order",
        "POS CHAI POINT KORAMANGALA",
    ]),
    "Office supplies": ("debit", 300, 15000, 6, [
        "POS AMAZON PAY INDIA",
        "UPI/{ref}/flipkart@axisbank/Order",
        "POS RELIANCE DIGITAL BANGALORE",
        "UPI/{ref}/officeneeds@okicici/Stationery",
    ]),
    "Taxes": ("debit", 5000, 60000, 2, [
        "GST PAYMENT CHALLAN {ref}",
        "TDS PAYMENT {ref} ITNS281",
    ]),
    "Bank charges": ("debit", 18, 590, 3, [
        "SMS CHARGES FOR QTR",
        "IMPS CHG {ref}",
        "CHQ BOOK ISSUE CHGS",
        "NEFT CHG {ref}",
    ]),
}

STARTER_RULES = [
    ("salary", "Salaries"), ("sal advance", "Salaries"),
    ("rent", "Rent"), ("bescom", "Electricity"),
    ("airtel", "Internet & phone"), ("jio", "Internet & phone"),
    ("delhivery", "Freight & logistics"), ("vrl logistics", "Freight & logistics"),
    ("petrol", "Fuel & travel"), ("uber", "Fuel & travel"),
    ("swiggy", "Staff food & welfare"), ("zomato", "Staff food & welfare"),
    ("amazon", "Office supplies"), ("gst payment", "Taxes"),
    ("tds payment", "Taxes"), ("sms charges", "Bank charges"),
    ("chg", "Bank charges"), ("chgs", "Bank charges"),
]


def make_transactions(n, bank_code):
    names = list(CATEGORIES)
    weights = [CATEGORIES[c][3] for c in names]
    rows = []
    for i in range(n):
        category = random.choices(names, weights=weights)[0]
        kind, low, high, _, templates = CATEGORIES[category]
        ref = random.randint(100000000, 999999999)
        rows.append({
            "ref_no": f"{bank_code}{i:05d}",
            "txn_date": START + timedelta(days=random.randint(0, DAYS - 1)),
            "narration": random.choice(templates).format(ref=ref),
            "amount": round(random.uniform(low, high), 2),
            "txn_type": kind,
            "true_category": category,
        })
    df = pd.DataFrame(rows).sort_values("txn_date").reset_index(drop=True)
    signed = df["amount"].where(df["txn_type"] == "credit", -df["amount"])
    df["balance"] = (OPENING_BALANCE + signed.cumsum()).round(2)
    return df


def bank_a(df):
    return pd.DataFrame({
        "Date": df["txn_date"].map(lambda d: d.strftime("%Y-%m-%d")),
        "Narration": df["narration"],
        "Ref No": df["ref_no"],
        "Withdrawal Amt": df["amount"].where(df["txn_type"] == "debit"),
        "Deposit Amt": df["amount"].where(df["txn_type"] == "credit"),
        "Balance": df["balance"],
    })


def bank_b(df):
    return pd.DataFrame({
        "Txn Date": df["txn_date"].map(lambda d: d.strftime("%d-%m-%Y")),
        "Description": df["narration"],
        "Reference": df["ref_no"],
        "Amount": df["amount"],
        "Dr/Cr": df["txn_type"].map({"debit": "DR", "credit": "CR"}),
        "Balance": df["balance"],
    })


def bank_c(df):
    def money(x):
        return "" if pd.isna(x) else f"{x:,.2f}"
    return pd.DataFrame({
        "Value Date": df["txn_date"].map(lambda d: d.strftime("%d/%m/%y")),
        "Transaction Remarks": df["narration"].str.title(),
        "Chq/Ref No": df["ref_no"],
        "Debit": df["amount"].where(df["txn_type"] == "debit").map(money),
        "Credit": df["amount"].where(df["txn_type"] == "credit").map(money),
        "Closing Balance": df["balance"].map(money),
    })


def main():
    DATA_DIR.mkdir(exist_ok=True)
    banks = [("A", bank_a, 700), ("B", bank_b, 650), ("C", bank_c, 650)]
    truth = []
    for code, formatter, n in banks:
        df = make_transactions(n, code)
        formatter(df).to_csv(DATA_DIR / f"bank_{code.lower()}_statement.csv", index=False)
        truth.append(df[["ref_no", "true_category"]])
        print(f"Bank {code}: {n} transactions written")
    pd.concat(truth).to_csv(DATA_DIR / "ground_truth.csv", index=False)
    pd.DataFrame(STARTER_RULES, columns=["keyword", "category"]).to_csv(
        DATA_DIR / "rules.csv", index=False)
    print("ground_truth.csv and rules.csv written")


if __name__ == "__main__":
    main()