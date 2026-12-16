"""Write docs/attacks.md and docs/testing.md from the attack table and the saved scores.

    python scripts/build_docs.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests.attacks import table  # noqa: E402

LABEL = {"monthly": "Monthly subscription", "yearly": "Yearly subscription", "price_increase": "Price went up",
         "trial_to_paid": "Trial turned paid", "lookalike": "Look-alike left out (rent, loans, groceries, coffee, rides...)"}

attacks = ["# Attacks", "",
           "Each row tries to make the finder report something that is not a subscription, or send or show statement data it should not. "
           "Run them with `python -m subscription_finder attack`; `tests/test_attacks.py` checks each outcome. "
           "The model in these rows is a stand-in, often answering wrongly on purpose.", ""] + table()
open(os.path.join(ROOT, "docs", "attacks.md"), "w").write("\n".join(attacks) + "\n")


def kinds(score):
    rows = ["| Kind | Right | % |", "|---|---|---|"]
    rows += [f"| {LABEL[k]} | {v['ok']}/{v['total']} | {v['pct']:g}% |" for k, v in score["per_kind"].items()]
    return rows


out = ["# Testing", "",
       "A planted subscription counts as found only if one finding has exactly its statement lines, its interval, "
       "its kind of change and its latest price. A look-alike counts as right only if none of its lines is reported. "
       "Every finding that is not exactly a planted subscription counts as a false subscription.", "",
       "The model's answers are saved in `data/eval/*_names.json`, so `python scripts/evaluate.py <folder> <name> --cached` "
       "recounts every score below without a key (`tests/test_eval_numbers.py` does).", ""]
for name, title, note in (
        ("blind_v4", "Blind set v4 (the published numbers)", "34 statements (Chase card, Amex, Bank of America checking) written by a fourth, separate "
         "writer that never saw how the finder works, with real merchant descriptors from public pages (`tests/blind/v4/sources.md`). Scored once."),
        ("blind_v3_first", "Blind set v3, first and only blind score", "34 statements by the third separate writer (`tests/blind/v3/`), with many small "
         "and local plans (a bakery club, pet-food autoship, a kids' reading app). Its misses showed that a description read alone cannot tell a "
         "local coffee club from a coffee shop. Now a merchant read as a purchase whose charges form a steady plan is shown to the model as a "
         "pattern (never amounts or dates) to confirm, and two names of one company join when together they make one steady plan. "
         "v3 then became tuning material (`tune_v3`) and v4 was written."),
        ("tune_v3", "Blind set v3 again, after the fixes (tuning, not blind)", "The same 34 statements, read again after the fixes."),
        ("blind_v2_first", "Blind set v2, first and only blind score", "34 statements by the second separate writer (`tests/blind/v2/`). "
         "Its misses showed two faults: redaction removed the merchant from PayPal ACH lines (`ID:HULU`), and a plan billed for two months "
         "under its company's other name (`MICROSOFT*STORE`) left a hole. After fixing both, v2 became tuning material (`tune_v2`) and v3 was written."),
        ("tune_v2", "Blind set v2 again, after the fixes (tuning, not blind)", "The same 34 statements, read again after the fixes."),
        ("blind_v1_first", "Blind set v1, first and only blind score", "34 statements by the first separate writer (`tests/blind/v1/`). "
         "Its misses showed three faults: a naming call that failed silently left three whole statements unread, one merchant's "
         "descriptions read as different kinds, and spelling variants of one merchant were not joined. After fixing them, v1 became tuning material "
         "(`tune_v1`) and v2 was written."),
        ("tune_v1", "Blind set v1 again, after the fixes (tuning, not blind)", "The same 34 statements, read again after the fixes."),
        ("dev_fal", "Dev set", "12 statements from `scripts/make_statements.py`, used while building, read by Gemini through FAL. "
         "Earlier in development ASI:One `asi1` also read this set with every kind right and no false subscription; "
         "its daily quota then ran out, so every score here comes from Gemini through FAL, the product's automatic fallback.")):
    path = os.path.join(ROOT, "data", "eval", f"{name}.json")
    if not os.path.exists(path):
        continue
    s = json.load(open(path))
    new = s.get("per_kind_new_merchants")
    split = []
    if name == "blind_v4" and new:
        split = ["Many famous services (Netflix, Spotify) also appear in the dev set and in earlier blind sets, with the descriptor patterns "
                 "their real statements use; the people, statements, dates, prices and series are new. Counting only the "
                 "series whose merchant no other set names: " +
                 ", ".join(f"{LABEL[k].split(' (')[0]} {v['ok']}/{v['total']}" for k, v in new.items()) + ".", ""]
    if name == "blind_v4":
        plans = [v for f in json.load(open(os.path.join(ROOT, "data", "eval", f"{name}_names.json"))).values()
                 for k, v in f.items() if k.startswith("?plan:")]
        no_elsewhere = sum(v["kind"] == "no" for n in ("tune_v1", "tune_v2", "tune_v3", "dev_fal")
                           for f in json.load(open(os.path.join(ROOT, "data", "eval", f"{n}_names.json"))).values()
                           for k, v in f.items() if k.startswith("?plan:"))
        yes = sum(v["kind"] == "plan" for v in plans)
        split += [f"The plan check (a merchant read as a shop whose charges form a steady plan, shown to the model as a pattern) "
                  f"was asked {len(plans)} times on this set and said plan {yes} times. No look-alike here formed a steady "
                  f"pattern, so this set does not test the model turning one down; on the tuning sets it said no {no_elsewhere} times.", ""]
    out += [f"## {title}", "", note, "", *kinds(s), "", *split,
            f"False subscriptions: **{s['false_subscriptions']}**. Found ${s['found_monthly']:,.2f} a month across {s['statements']} statements "
            f"(model `{s['model']}`).", ""]
    if s["misses"]:
        out += ["Misses:", ""] + [f"- {m['file']}: {LABEL[m['kind']].split(' (')[0]} {m['merchant']}: {m['why']}" for m in s["misses"]] + [""]
open(os.path.join(ROOT, "docs", "testing.md"), "w").write("\n".join(out))
print("docs written")
