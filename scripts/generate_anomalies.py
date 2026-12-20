import pandas as pd

# A small statement with 5 planted problems, plus normal-looking rows
rows = [
    # 1. Duplicate payment: same supplier, same amount, one day apart
    ("2026-12-21", "NEFT/700000001/RK STEEL SUPPLIERS/ICIC", "X00001", 48250.00, None),
    ("2026-12-22", "NEFT/700000002/RK STEEL SUPPLIERS/ICIC", "X00002", 48250.00, None),
    # 2. Salary 10x the usual
    ("2026-12-23", "NEFT/700000003/SALARY PRIYA S", "X00003", 410000.00, None),
    # 3. Office supplies far above normal
    ("2026-12-23", "POS AMAZON PAY INDIA", "X00004", 145000.00, None),
    # 4. Staff food far above normal
    ("2026-12-24", "UPI/700000005/swiggy@icici/Paid via GPay", "X00005", 38000.00, None),
    # Normal rows for comparison
    ("2026-12-24", "UPI/700000006/zomato@hdfcbank/Order", "X00006", 640.00, None),
    ("2026-12-24", "NEFT/700000007/VRL LOGISTICS LTD", "X00007", 12400.00, None),
    ("2026-12-24", "NEFT/700000008/SRI GANESH TRADERS/HDFC", "X00008", None, 56000.00),
]
statement = pd.DataFrame(rows, columns=["Date", "Narration", "Ref No", "Withdrawal Amt", "Deposit Amt"])
statement["Balance"] = ""
statement.to_csv("data/bank_a_anomalies.csv", index=False)
print("Wrote data/bank_a_anomalies.csv: 8 rows, 5 planted anomalies (X00001-X00005)")