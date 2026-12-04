"""Step 4: explain each rejected record in plain English and suggest a fix."""
import csv
import json
import os
import sqlite3
import time
import urllib.request
from pathlib import Path

# If one model is busy, the next one is tried. Lightest first.
MODELS = ["gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-3.8-flash"]
BASE = "https://generativelanguage.googleapis.com/v1beta/models"
KEY = os.environ.get("GEMINI_API_KEY")  # never type your key into the code
OUT = Path("reports/rejected_explained.csv")
OUT.parent.mkdir(exist_ok=True)

# Used when there is no key or the AI call fails. These are fixed rules, not AI.
RULES = {
    "missing name": ("The customer has no name.", "Confirm the name from source documents."),
    "duplicate customer": ("This customer appears more than once.", "Compare both rows and keep one."),
    "amount missing or not a number": ("The amount cannot be read.", "Recover the amount from the old system."),
    "customer not in new system": ("The linked customer was not loaded.", "Fix the customer, then reload."),
    "duplicate transaction": ("This transaction ID appears more than once.", "Check it is not a double charge."),
}


def ask_ai(reason, model):
    prompt = (f"A bank data migration rejected a record. Reason: '{reason}'. "
              'Reply with JSON only: {"explanation": "one plain sentence", "fix": "one short action"}')
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"}}
    request = urllib.request.Request(
        f"{BASE}/{model}:generateContent", data=json.dumps(body).encode(),
        headers={"x-goog-api-key": KEY, "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        reply = json.load(response)
    answer = json.loads(reply["candidates"][0]["content"]["parts"][0]["text"])
    return answer["explanation"], answer["fix"]


def explain(reason):
    if KEY:
        for attempt in range(2):  # two rounds through the models
            for model in MODELS:
                try:
                    answer = (*ask_ai(reason, model), "AI")
                    print(f"AI answered '{reason}' using {model}")
                    return answer
                except Exception as error:  # try the next model
                    print(f"{model} failed for '{reason}': {error}")
                    time.sleep(5 * (attempt + 1))
    return (*RULES.get(reason, ("Unknown problem.", "Review manually.")), "rules")


db = sqlite3.connect("file:data/new_system/bank.db?mode=ro", uri=True)
rejected = db.execute("SELECT source, record_id, reason FROM rejected").fetchall()
db.close()

# Ask once per type of problem. Only the reason is sent, never customer data.
answers = {reason: explain(reason) for reason in sorted({r[2] for r in rejected})}

with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.writer(f)
    writer.writerow(["source", "record_id", "reason", "explanation", "suggested_fix", "written_by"])
    writer.writerows([*row, *answers[row[2]]] for row in rejected)

used_ai = sum(answers[r[2]][2] == "AI" for r in rejected)
print(f"Explained {len(rejected)} records ({used_ai} by AI, {len(rejected) - used_ai} by rules). See {OUT}")