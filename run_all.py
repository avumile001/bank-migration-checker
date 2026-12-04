"""Step 5b: run the whole pipeline with one command."""
import subprocess
import sys

STEPS = ["create_old_data.py", "migrate.py", "check_migration.py",
         "explain_failures.py", "export_for_powerbi.py"]

for step in STEPS:
    print(f"\n=== {step} ===", flush=True)
    if subprocess.run([sys.executable, step]).returncode != 0:
        sys.exit(f"Stopped: {step} failed. Fix it before going on.")

print("\nAll steps finished.")