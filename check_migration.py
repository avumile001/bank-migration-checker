"""Step 3: prove nothing got lost or changed during the move."""
import csv
import sqlite3
from collections import Counter
from datetime import datetime
from pathlib import Path

OLD = Path("data/old_system")
REPORT = Path("reports/migration_report.md")
REPORT.parent.mkdir(exist_ok=True)

db = sqlite3.connect("file:data/new_system/bank.db?mode=ro", uri=True)  # read only


def read(filename):
    with open(OLD / filename, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def query(sql):
    return db.execute(sql).fetchall()


def cents(value):
    """Count money in whole cents so rounding cannot hide a difference."""
    try:
        return round(float(value) * 100)
    except ValueError:
        return 0


results = []


def check(name, expected, actual):
    results.append((name, expected, actual, "PASS" if expected == actual else "FAIL"))


old_customers = read("customers.csv")
old_txns = read("transactions.csv")

# 1. Every old row is either loaded or rejected
for table, old_rows in (("customers", old_customers), ("transactions", old_txns)):
    loaded = query(f"SELECT COUNT(*) FROM {table}")[0][0]
    rejected = query(f"SELECT COUNT(*) FROM rejected WHERE source = '{table}'")[0][0]
    check(f"{table}: loaded + rejected = old rows", len(old_rows), loaded + rejected)

# 2. Every old ID can be found in the new system or the rejected list
for table, old_rows, key in (("customers", old_customers, "cust_no"),
                             ("transactions", old_txns, "txn_id")):
    old_ids = {int(r[key]) for r in old_rows}
    found = {r[0] for r in query(f"SELECT {key} FROM {table}")}
    found |= {r[0] for r in query(f"SELECT record_id FROM rejected WHERE source = '{table}'")}
    check(f"{table}: IDs that disappeared", 0, len(old_ids - found))

# 3. Loaded transactions still have the same customer, amount and date
old_values = Counter(
    (int(r["txn_id"]), int(r["cust_no"]), cents(r["amount"]),
     datetime.strptime(r["txn_date"], "%d/%m/%Y").date().isoformat())
    for r in old_txns)
changed = sum(
    (txn_id, cust, cents(amount), day) not in old_values
    for txn_id, cust, amount, day in query("SELECT txn_id, cust_no, amount, txn_date FROM transactions"))
check("transactions: values changed during the move", 0, changed)

# 4. Money adds up: old total = loaded total + rejected total
loaded_ids = {r[0] for r in query("SELECT txn_id FROM transactions")}
old_total = sum(cents(r["amount"]) for r in old_txns)
new_total = sum(cents(r[0]) for r in query("SELECT amount FROM transactions"))
# Rejected money: rows that never loaded, plus extra copies of loaded rows
seen, rejected_total = set(), 0
for r in old_txns:
    txn_id = int(r["txn_id"])
    if txn_id not in loaded_ids or txn_id in seen:
        rejected_total += cents(r["amount"])
    seen.add(txn_id)
check("money in cents: old = loaded + rejected", old_total, new_total + rejected_total)

# 5. No transaction belongs to a missing customer
orphans = query("SELECT COUNT(*) FROM transactions WHERE cust_no NOT IN (SELECT cust_no FROM customers)")[0][0]
check("transactions without a customer", 0, orphans)

# Write the report
passed = sum(r[3] == "PASS" for r in results)
lines = ["# Bank Data Migration Report", "",
         f"**{passed} of {len(results)} checks passed**", "",
         "| Check | Expected | Actual | Result |", "|---|---|---|---|"]
lines += [f"| {n} | {e} | {a} | {s} |" for n, e, a, s in results]
lines += ["", "## Money", "",
          f"- Old system: R{old_total / 100:,.2f}",
          f"- Loaded: R{new_total / 100:,.2f}",
          f"- Held back in rejected rows: R{rejected_total / 100:,.2f}",
          "", "## Rejected records (need follow-up)", "",
          "| Source | ID | Reason |", "|---|---|---|"]
lines += [f"| {s} | {i} | {why} |" for s, i, why in query("SELECT * FROM rejected")]
REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
db.close()

for name, expected, actual, status in results:
    print(f"{status}  {name}")
print(f"\n{passed} of {len(results)} checks passed. Report: {REPORT}")
raise SystemExit(0 if passed == len(results) else 1)