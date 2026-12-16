"""Collect every published number into data/proof.json from the files that produced it.

    python scripts/build_proof.py      (no key needed; reads data/eval and the attack table)
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests.attacks import ATTACKS  # noqa: E402

BLIND = os.environ.get("BLIND_SET", "blind_v4")
blind = json.load(open(os.path.join(ROOT, "data", "eval", f"{BLIND}.json")))
dev = json.load(open(os.path.join(ROOT, "data", "eval", "dev_fal.json")))
earlier = {n: json.load(open(os.path.join(ROOT, "data", "eval", f"{n}_first.json"))) for n in ("blind_v1", "blind_v2", "blind_v3")}
run = json.load(open(os.path.join(ROOT, "data", "run.json")))
blocked = sum(fn()[0] for _, fn in ATTACKS)
low = min(v["pct"] for v in blind["per_kind"].values())
items = sum(v["total"] for v in blind["per_kind"].values())
first = run["steps"][0]["findings"]

proof = {
    "blind_set": BLIND,
    "headline": f"Found ${blind['found_monthly']:,.2f} a month across {blind['statements']} blind test statements, "
                f"{blind['false_subscriptions']} false subscriptions.",
    "found_monthly": blind["found_monthly"],
    "statements": blind["statements"],
    "false_subscriptions": blind["false_subscriptions"],
    "per_kind": blind["per_kind"],
    "blind_items": items,
    "blind_lowest_pct": low,
    "dev_per_kind": dev["per_kind"],
    "dev_false": dev["false_subscriptions"],
    "earlier_blind_sets": {n: {"per_kind": e["per_kind"], "false_subscriptions": e["false_subscriptions"]} for n, e in earlier.items()},
    "new_merchants_per_kind": blind.get("per_kind_new_merchants"),
    "attacks": len(ATTACKS),
    "attacks_blocked": blocked,
    "model": blind["model"],
    "run_findings": len(first),
    "run_monthly": round(sum(f["monthly"] for f in first), 2),
}
json.dump(proof, open(os.path.join(ROOT, "data", "proof.json"), "w"), indent=1)
print(proof["headline"], f"lowest kind {low}%")
