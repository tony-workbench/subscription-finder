"""Re-read every statement CSV and verify truth.json.

Uses _meta.json only for the per-series match keywords (which descriptor
substrings identify that merchant). Exit code 1 if any problem is found.
"""
import csv
import datetime as dt
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
truth = json.load(open(os.path.join(HERE, "truth.json")))
meta = json.load(open(os.path.join(HERE, "_meta.json")))
problems = []
kind_counts = Counter()
fmt_counts = Counter()
TRIAL_SET = {0.00, 0.99, 1.00, 1.99}


def P(fname, msg):
    problems.append(f"{fname}: {msg}")


def d(s):
    return dt.datetime.strptime(s, "%m/%d/%Y").date()


def num(s):
    return float(s.replace(",", ""))


def parse(fname, fmt):
    """Return dict line_no -> row dict(date, desc, charge, is_charge), plus file-level checks."""
    with open(os.path.join(HERE, fname), newline="") as f:
        raw = f.read()
    lines = raw.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    rows = {}
    if fmt in ("chase_card", "amex"):
        recs = list(csv.reader(lines))
        hdr = ["Transaction Date", "Post Date", "Description", "Category", "Type", "Amount", "Memo"] if fmt == "chase_card" else ["Date", "Description", "Amount"]
        if recs[0] != hdr:
            P(fname, f"bad header {recs[0]}")
        prev = None
        for i, r in enumerate(recs[1:], start=2):
            if len(r) != len(hdr):
                P(fname, f"line {i}: {len(r)} fields")
                continue
            amt_s = r[5] if fmt == "chase_card" else r[2]
            if "$" in amt_s or "," in amt_s or len(amt_s.split(".")[-1]) != 2:
                P(fname, f"line {i}: bad amount {amt_s}")
            amt = float(amt_s)
            date = d(r[0])
            if prev and date > prev:
                P(fname, f"line {i}: not newest-first")
            prev = date
            if fmt == "chase_card":
                post = d(r[1])
                if not 0 <= (post - date).days <= 3:
                    P(fname, f"line {i}: post date gap {(post - date).days}")
                typ = r[4]
                if typ == "Sale" and amt > 0 or typ in ("Payment", "Return") and amt < 0:
                    P(fname, f"line {i}: sign/type mismatch {typ} {amt}")
                is_charge = typ == "Sale" and amt <= 0
                charge = -amt
                desc = r[2]
            else:
                is_charge = amt >= 0 and "PAYMENT - THANK" not in r[1]
                charge = amt
                desc = r[1]
            rows[i] = dict(date=date, desc=desc, charge=round(charge, 2), is_charge=is_charge)
    else:
        if lines[0] != "Description,,Summary Amt." or lines[5] != "" or lines[6] != "Date,Description,Amount,Running Bal.":
            P(fname, "bad bofa preamble layout")
        pre = list(csv.reader(lines[1:5]))
        begin, cred, deb, endb = (num(p[2]) for p in pre)
        recs = list(csv.reader(lines[7:]))
        if not recs[0][1].startswith("Beginning balance as of") or abs(num(recs[0][3]) - begin) > 0.005:
            P(fname, "beginning row mismatch")
        bal = begin
        c_sum = d_sum = 0.0
        prev = None
        for j, r in enumerate(recs[1:]):
            i = j + 9
            if len(r) != 4:
                P(fname, f"line {i}: {len(r)} fields")
                continue
            if "," in r[2] or "$" in r[2]:
                P(fname, f"line {i}: bad amount {r[2]}")
            amt = float(r[2])
            date = d(r[0])
            if prev and date < prev:
                P(fname, f"line {i}: not oldest-first")
            prev = date
            bal = round(bal + amt, 2)
            if abs(bal - num(r[3])) > 0.005:
                P(fname, f"line {i}: running balance {r[3]} != {bal:.2f}")
                bal = num(r[3])
            if amt > 0:
                c_sum += amt
            else:
                d_sum += amt
            rows[i] = dict(date=date, desc=r[1], charge=round(-amt, 2), is_charge=amt <= 0)
        if abs(c_sum - cred) > 0.01 or abs(d_sum - deb) > 0.01 or abs(begin + cred + deb - endb) > 0.01 or abs(bal - endb) > 0.01:
            P(fname, f"summary mismatch credits {c_sum:.2f}/{cred} debits {d_sum:.2f}/{deb} end {bal:.2f}/{endb}")
    return rows, len(lines)


def monthly_gaps_ok(dates, lo=25, hi=36):
    return all(lo <= (b - a).days <= hi for a, b in zip(dates, dates[1:]))


for fname, info in sorted(truth.items()):
    fmt = info["format"]
    fmt_counts[fmt] += 1
    if not os.path.exists(os.path.join(HERE, fname)):
        P(fname, "missing file")
        continue
    rows, nlines = parse(fname, fmt)
    if not 80 <= nlines <= 400:
        P(fname, f"{nlines} lines (want 80-400)")
    dates_all = [r["date"] for r in rows.values()]
    span_days = (max(dates_all) - min(dates_all)).days
    m = meta[fname]
    fs, fe = dt.date.fromisoformat(m["start"]), dt.date.fromisoformat(m["end"])
    months = (fe.year - fs.year) * 12 + fe.month - fs.month + 1
    if not 13 <= months <= 26:
        P(fname, f"span {months} months")
    if min(dates_all) < fs or max(dates_all) > fe:
        P(fname, "rows outside declared period")
    seen_lines = {}
    names = Counter(s["merchant"].lower() for s in info["series"])
    for n, c in names.items():
        if c > 1:
            P(fname, f"merchant {n} used by {c} series")
    kws = [[k.upper() for k in ms["kw"]] for ms in m["series"]]
    for si, s in enumerate(info["series"]):
        kind = s["kind"]
        kind_counts[kind] += 1
        tag = f"{s['merchant']} ({kind})"
        L = s["lines"]
        if L != sorted(L) or len(set(L)) != len(L):
            P(fname, f"{tag}: lines not sorted/unique")
        for ln in L:
            if ln in seen_lines:
                P(fname, f"line {ln} in two series ({seen_lines[ln]} / {tag})")
            seen_lines[ln] = tag
            if ln not in rows:
                P(fname, f"{tag}: line {ln} is not a transaction row")
                continue
            r = rows[ln]
            if not r["is_charge"]:
                P(fname, f"{tag}: line {ln} is not a charge")
            up = r["desc"].upper()
            if not any(k in up for k in kws[si]):
                P(fname, f"{tag}: line {ln} descriptor '{r['desc']}' lacks keywords {kws[si]}")
            for sj, other in enumerate(kws):
                if sj != si and any(k in up for k in other):
                    P(fname, f"{tag}: line {ln} also matches series {info['series'][sj]['merchant']}")
        ch = sorted((rows[ln] for ln in L if ln in rows), key=lambda r: r["date"])
        dates = [r["date"] for r in ch]
        amts = [r["charge"] for r in ch]
        if not ch:
            continue
        if kind != "lookalike":
            if s.get("cadence") != ("yearly" if kind == "yearly" else "monthly"):
                P(fname, f"{tag}: cadence {s.get('cadence')}")
            if abs(s["current_price"] - amts[-1]) > 0.001:
                P(fname, f"{tag}: current_price {s['current_price']} != last charge {amts[-1]}")
        if kind == "monthly":
            if len(ch) < 3:
                P(fname, f"{tag}: only {len(ch)} charges")
            if not monthly_gaps_ok(dates):
                P(fname, f"{tag}: gaps {[(b - a).days for a, b in zip(dates, dates[1:])]}")
            if max(amts) - min(amts) > 0.10 or min(amts) <= 0:
                P(fname, f"{tag}: prices vary {sorted(set(amts))}")
        elif kind == "yearly":
            if len(ch) < 2:
                P(fname, f"{tag}: only {len(ch)} charges")
            if not all(358 <= (b - a).days <= 372 for a, b in zip(dates, dates[1:])):
                P(fname, f"{tag}: yearly gaps {[(b - a).days for a, b in zip(dates, dates[1:])]}")
            if max(amts) - min(amts) > 0.10:
                P(fname, f"{tag}: prices vary {amts}")
        elif kind == "price_increase":
            if not monthly_gaps_ok(dates):
                P(fname, f"{tag}: gaps {[(b - a).days for a, b in zip(dates, dates[1:])]}")
            steps = [i for i in range(1, len(amts)) if amts[i] != amts[i - 1]]
            if len(steps) != 1:
                P(fname, f"{tag}: {len(steps)} price changes {amts}")
            else:
                k = steps[0]
                old, new = amts[0], amts[-1]
                if k < 2 or len(amts) - k < 1:
                    P(fname, f"{tag}: old charges {k}, new {len(amts) - k}")
                if not 1.05 <= new / old <= 1.60:
                    P(fname, f"{tag}: step ratio {new / old:.3f}")
                if abs(s["old_price"] - old) > 0.001:
                    P(fname, f"{tag}: old_price {s['old_price']} != {old}")
        elif kind == "trial_to_paid":
            tp, full = s["trial_price"], s["current_price"]
            k = 0
            while k < len(amts) and abs(amts[k] - tp) < 0.001:
                k += 1
            rest = amts[k:]
            if not 1 <= k <= 3:
                P(fname, f"{tag}: {k} trial charges")
            if len(rest) < 2 or any(abs(a - full) > 0.001 for a in rest):
                P(fname, f"{tag}: full-price part {rest}")
            if not (round(tp, 2) in TRIAL_SET or tp < 0.5 * full):
                P(fname, f"{tag}: trial price {tp} vs full {full}")
            g = [(b - a).days for a, b in zip(dates, dates[1:])]
            for i, gap in enumerate(g):
                lo = 6 if i == k - 1 else 25
                if not lo <= gap <= 36:
                    P(fname, f"{tag}: gaps {g}")
                    break
        elif kind == "lookalike":
            if len(ch) < 3:
                P(fname, f"{tag}: only {len(ch)} lines")
        else:
            P(fname, f"unknown kind {kind}")
    # unlabelled rows must not reuse a labelled merchant
    allk = [k for ks in kws for k in ks]
    for ln, r in rows.items():
        if ln in seen_lines:
            continue
        up = r["desc"].upper()
        hit = [k for k in allk if k in up]
        if hit:
            P(fname, f"unlabelled line {ln} '{r['desc']}' matches labelled keyword {hit}")
    kinds_here = Counter(s["kind"] for s in info["series"])
    if len(kinds_here) < 4:
        P(fname, f"poor mix {dict(kinds_here)}")

for k in ["monthly", "yearly", "price_increase", "trial_to_paid", "lookalike"]:
    if kind_counts[k] < 30:
        problems.append(f"TOTAL: only {kind_counts[k]} {k} series")

print("files:", len(truth), dict(fmt_counts))
print("series per kind:", dict(kind_counts))
if problems:
    print(f"{len(problems)} PROBLEMS")
    for p in problems[:200]:
        print(" -", p)
    sys.exit(1)
print("ALL CHECKS PASSED")
