"""Copy the recorded run and the proof into web/data, and the sample statements' charge rows, so web/ can be served as-is.

    python scripts/build_site.py
"""
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from subscription_finder.statement import read  # noqa: E402

os.makedirs(os.path.join(ROOT, "web", "data"), exist_ok=True)
for name in ("run.json", "proof.json"):
    shutil.copy(os.path.join(ROOT, "data", name), os.path.join(ROOT, "web", "data", name))
rows = {}
for key, path in (("first", "samples/card_2024.csv"), ("next", "samples/card_2025.pdf")):
    _, charges = read(open(os.path.join(ROOT, path), "rb").read())
    rows[key] = [[c.line, c.text, c.amount] for c in charges]   # no dates: the page shows none
json.dump(rows, open(os.path.join(ROOT, "web", "data", "statements.json"), "w"), separators=(",", ":"))
print("web/data updated")
