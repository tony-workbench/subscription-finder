"""Write the numbers block of README.md from data/proof.json (between the two proof markers).

    python scripts/fill_readme.py
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = json.load(open(os.path.join(ROOT, "data", "proof.json")))
LABEL = {"monthly": "Monthly subscriptions", "yearly": "Yearly subscriptions", "price_increase": "Price went up",
         "trial_to_paid": "Trial turned paid", "lookalike": "Look-alikes left out (rent, loans, groceries, coffee, rides)"}
k = p["per_kind"]
lines = [
    "<!-- proof:start -->",
    f"Measured on a blind set of {p['statements']} synthetic statements in real Chase, Amex and Bank of America layouts, "
    f"written by a separate writer that never saw this code, with {p['blind_items']} planted items. "
    "A subscription counts only if its exact statement lines, interval, kind of change and latest price are right; "
    "the dollar figure adds up the plans still billing at the end of each statement. "
    "This is the fourth blind set: each of the first three showed faults, which were fixed before a new writer made the next set "
    "([their first scores](docs/testing.md)).",
    "",
    "| Kind | Right |",
    "|---|---|",
    *[f"| {LABEL[n]} | {v['ok']}/{v['total']} |" for n, v in k.items()],
    "",
    f"Attacks: {p['attacks_blocked']} of {p['attacks']} blocked ([table](docs/attacks.md)). "
    f"Model for the blind set and the recorded run: `{p['model']}` (Gemini through FAL; the ASI:One daily quota was used up). "
    "Every score and the run are in [testing](docs/testing.md) and `data/`.",
    "<!-- proof:end -->",
]
path = os.path.join(ROOT, "README.md")
text = open(path).read()
head = (f"<!-- headline -->**Found ${p['found_monthly']:,.2f} a month across {p['statements']} blind test statements, "
        f"{p['false_subscriptions']} false subscriptions.**<!-- /headline -->")
text = re.sub(r"<!-- headline -->.*?<!-- /headline -->", lambda _: head, text)
text = text.replace("**Found {FOUND} across {N} sample statements, {FALSE}.**", head)
block = "\n".join(lines)
if "<!-- proof:start -->" in text:
    text = re.sub(r"<!-- proof:start -->.*?<!-- proof:end -->", lambda _: block, text, flags=re.S)
else:
    text = text.replace("{PROOF}", block)
open(path, "w").write(text)
print("README numbers written")
