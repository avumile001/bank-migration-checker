"""Step 1: create fake data from a bank's old system. No real customer data."""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(42)  # same data on every run
OUT = Path("data/old_system")
OUT.mkdir(parents=True, exist_ok=True)

NAMES = ["Thabo", "Lerato", "Sipho", "Naledi", "Johan", "Ayesha"]
SURNAMES = ["Dlamini", "Mokoena", "Naidoo", "Botha", "Khumalo", "Smith"]


def save(filename, rows):
    with open(OUT / filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Created {OUT / filename} with {len(rows)} rows")


customers = [
    {"cust_no": 1000 + i,
     "full_name": f"{random.choice(NAMES)} {random.choice(SURNAMES)}",
     "opened": (date(2020, 1, 1) + timedelta(days=random.randint(0, 2000))).strftime("%d/%m/%Y")}
    for i in range(100)
]

transactions = [
    {"txn_id": 50000 + i,
     "cust_no": random.choice(customers)["cust_no"],
     "amount": f"{random.uniform(10, 5000):.2f}",
     "txn_date": (date(2026, 1, 1) + timedelta(days=random.randint(0, 300))).strftime("%d/%m/%Y")}
    for i in range(500)
]

# Break some records on purpose, so there is something to catch later
customers[5]["full_name"] = ""                                       # missing name
customers[8]["full_name"] = f"  {customers[8]['full_name'].upper()} "  # messy text
customers.append(dict(customers[12]))                                # duplicate customer
transactions[20]["amount"] = ""                                      # missing amount
transactions[35]["amount"] = "abc"                                   # not a number
transactions[50]["cust_no"] = 9999                                   # customer does not exist
transactions.append(dict(transactions[60]))                          # duplicate transaction

save("customers.csv", customers)
save("transactions.csv", transactions)