"""Step 5a: save the new database tables as CSV files for Power BI."""
import csv
import sqlite3
from pathlib import Path

OUT = Path("data/powerbi")
OUT.mkdir(parents=True, exist_ok=True)
db = sqlite3.connect("file:data/new_system/bank.db?mode=ro", uri=True)

for table in ("customers", "transactions", "rejected"):
    cursor = db.execute(f"SELECT * FROM {table}")
    with open(OUT / f"{table}.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([column[0] for column in cursor.description])
        writer.writerows(cursor)
    print(f"Exported {OUT / table}.csv")

db.close()