# Bank Data Migration Checker

A bank is moving customer and transaction data from an old system to a new one. This project checks that nothing was silently lost or changed. All data is fake.

## Flow
create_old_data.py -> migrate.py -> check_migration.py -> explain_failures.py -> export_for_powerbi.py

## Run it
Only Python is needed, with no extra packages.

    python run_all.py

## Checks
- Loaded + rejected rows equal old rows
- No IDs disappear
- Customer, amount and date are unchanged
- Money totals match to the cent
- No transaction belongs to a missing customer

## Results on the sample data
- 101 customers: 99 loaded, 2 rejected
- 501 transactions: 494 loaded, 7 rejected
- 7 of 7 checks pass

## Rejected record explanations
Fixed rules by default. If GEMINI_API_KEY is set, Google Gemini is tried first. The `written_by` column shows which was used.

## Limitations
- Sample data is generated, not real
- Blank or unreadable amounts count as zero in money totals and need follow-up