"""Step 2: move the old bank data into a new database."""
import csv
import sqlite3
from datetime import datetime
from pathlib import Path

OLD = Path("data/old_system")
NEW = Path("data/new_system")
NEW.mkdir(parents=True, exist_ok=True)


def read(filename):
    with open(OLD / filename, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def new_date(text):
    """Old system: 21/02/2020. New system: 2020-02-21."""
    return datetime.strptime(text, "%d/%m/%Y").date().isoformat()


db = sqlite3.connect(NEW / "bank.db")
db.executescript("""
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS transactions;
DROP TABLE IF EXISTS rejected;
CREATE TABLE customers (cust_no INTEGER PRIMARY KEY, full_name TEXT NOT NULL, opened TEXT NOT NULL);
CREATE TABLE transactions (txn_id INTEGER PRIMARY KEY, cust_no INTEGER NOT NULL,
                           amount REAL NOT NULL, txn_date TEXT NOT NULL);
CREATE TABLE rejected (source TEXT, record_id INTEGER, reason TEXT);
""")


def reject(source, record_id, reason):
    db.execute("INSERT INTO rejected VALUES (?, ?, ?)", (source, record_id, reason))


# Customers
loaded_customers = set()
for row in read("customers.csv"):
    cust_no = int(row["cust_no"])
    name = " ".join(row["full_name"].split()).title()  # fix spaces and capitals
    if not name:
        reject("customers", cust_no, "missing name")
    elif cust_no in loaded_customers:
        reject("customers", cust_no, "duplicate customer")
    else:
        db.execute("INSERT INTO customers VALUES (?, ?, ?)", (cust_no, name, new_date(row["opened"])))
        loaded_customers.add(cust_no)

# Transactions
loaded_txns = set()
for row in read("transactions.csv"):
    txn_id, cust_no = int(row["txn_id"]), int(row["cust_no"])
    try:
        amount = float(row["amount"])
    except ValueError:
        reject("transactions", txn_id, "amount missing or not a number")
        continue
    if txn_id in loaded_txns:
        reject("transactions", txn_id, "duplicate transaction")
    elif cust_no not in loaded_customers:
        reject("transactions", txn_id, "customer not in new system")
    else:
        db.execute("INSERT INTO transactions VALUES (?, ?, ?, ?)",
                   (txn_id, cust_no, amount, new_date(row["txn_date"])))
        loaded_txns.add(txn_id)

db.commit()
for table in ("customers", "transactions", "rejected"):
    count = db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    print(f"{table}: {count} rows")
db.close()