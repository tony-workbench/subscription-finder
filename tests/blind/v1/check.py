#!/usr/bin/env python3
"""Re-read every statement CSV and verify truth.json against it. Exit 1 on any problem."""
import csv
import json
import os
import re
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
AMT_RE = re.compile(r"^-?\d+\.\d{2}$")
HEADERS = {
    "chase_card": ["Transaction Date", "Post Date", "Description", "Category", "Type", "Amount", "Memo"],
    "amex": ["Date", "Description", "Amount"],
    "bofa_checking": ["Date", "Description", "Amount", "Running Bal."],
}
TRIAL_OK = {0.00, 0.99, 1.00, 1.99}

# Substrings (upper case) that identify each merchant on a descriptor.
TOKENS = {
    "YouTube Premium": ["YOUTUBE"], "Google One": ["GOOGLE ONE"], "Apple iCloud+": ["APPLE.COM/BILL"],
    "Adobe Creative Cloud": ["ADOBE CREATIVE", "ADOBE *CREATIVE"], "Adobe Photography Plan": ["PHOTOGPHY"],
    "Microsoft 365": ["MICROSOFT 365", "MSFT * E0"], "Xbox Game Pass": ["XBOX"],
    "ChatGPT Plus": ["OPENAI", "CHATGPT"], "Planet Fitness": ["PLANET FIT"],
    "DoorDash DashPass": ["DASHPASS"], "NordVPN": ["NORDVPN"], "Disney+": ["DISNEY"],
    "Max": ["MAX.COM", "HBO MAX"], "Paramount+": ["PARAMOUNT"], "SiriusXM": ["SIRIUSXM"],
    "Kindle Unlimited": ["KINDLE"], "Amazon Prime": ["AMAZON PRIME", "AMAZONPRIME"],
    "Costco Membership": ["COSTCO *ANNUAL RENEWAL"], "Sam's Club Membership": ["SAMSCLUB", "SAMS CLUB"],
    "BJ's Membership": ["BJS MEMBERSHIP", "BJ'S WHOLESALE"], "Walmart+": ["WALMART+", "WAL-MART+", "WALMART.COM+"],
    "Uber One": ["UBER *ONE", "UBER ONE"], "Instacart+": ["INSTACART+"], "LinkedIn Premium": ["LINKEDIN"],
    "Peloton App": ["PELOTON"], "PlayStation Plus": ["PLAYSTATION", "SONY INTERACTIVE"],
    "Ironside Strength Club": ["IRONSIDE"], "Vertex Climbing": ["VERTEX CLIMBING"],
    "Wall Street Journal": ["WSJ"], "Washington Post": ["WP DIGITAL", "WASHINGTON POST"],
    "AAA Membership": ["AAA MEMBERSHIP", "AAA CLUB"], "Sweet Sprout Meal Plan": ["SWEETSPROUT"],
    "Calm": ["CALM.COM", "CALM APP"], "Proton": ["PROTON"],
    "Whole Foods": ["WHOLEFDS"], "Trader Joe's": ["TRADER JOE"], "H-E-B": ["H-E-B", "HEB FOOD"],
    "Walmart": ["WM SUPERCENTER", "WAL-MART #"], "Costco Warehouse": ["COSTCO WHSE"],
    "Dunkin'": ["DUNKIN", "DD/BR"], "Little Ember Coffee": ["LITTLE EMBER"], "Bluebird Bakehouse": ["BLUEBIRD"],
    "ExxonMobil": ["EXXON"], "Saffron Table": ["SAFFRON TABLE"], "Uber": ["*TRIP"], "Lyft": ["LYFT"],
    "DoorDash": ["DD *DOORDASH ", "DOORDASH*"], "Amazon Marketplace": ["AMZN MKTP", "AMAZON.COM*"],
    "PG&E": ["PGANDE", "PG&E"], "Duke Energy": ["DUKE"], "City Water Utility": ["CITY OF ", "WATER UTIL"],
    "Toyota Financial Services": ["TOYOTA MOTOR CR"], "Capstone Auto Finance": ["CAPSTONE AUTO"],
    "Rocket Mortgage": ["ROCKET MORTGAGE"], "Venmo": ["VENMO"], "Chase Card Payment": ["CHASE CREDIT CRD"],
    "American Express Payment": ["AMERICAN EXPRESS"], "Citi Card Payment": ["CITI CARD"],
}


def tokens(merchant):
    if merchant in TOKENS:
        return TOKENS[merchant]
    if merchant.startswith("Zelle to "):
        who = merchant[len("Zelle to "):].replace(" (rent)", "").upper()
        return ["ZELLE PAYMENT TO " + who]
    if merchant.endswith(" (rent)"):
        return [merchant[:-7].upper()]
    return [re.sub(r"[^A-Z0-9]", "", merchant.upper().split()[0])]


def matches(merchant, desc):
    d = desc.upper()
    return any(t in d for t in tokens(merchant))


def pdate(s):
    return datetime.strptime(s, "%m/%d/%Y").date()


def months_between(a, b):
    return (b.year - a.year) * 12 + b.month - a.month


def load(path, fmt, errs):
    """Return dict line_no -> row info, plus row list in file order."""
    with open(path, newline="") as f:
        raw = f.read()
    lines = raw.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    n_lines = len(lines)
    if not (80 <= n_lines <= 400):
        errs.append(f"line count {n_lines} outside 80..400")
    reader = list(csv.reader(lines))
    rows = {}
    if fmt == "bofa_checking":
        pre = reader[:5]
        if pre[0] != ["Description", "", "Summary Amt."]:
            errs.append("bad preamble header")
        if lines[5] != "":
            errs.append("line 6 not blank")
        if reader[6] != HEADERS[fmt]:
            errs.append("bad table header")
        def num(s):
            return float(s.replace(",", ""))
        begin = num(pre[1][2]); credits = num(pre[2][2]); debits = num(pre[3][2]); endb = num(pre[4][2])
        if not pre[1][0].startswith("Beginning balance as of ") or pre[2][0] != "Total credits" \
                or pre[3][0] != "Total debits" or not pre[4][0].startswith("Ending balance as of "):
            errs.append("preamble labels wrong")
        bb = reader[7]
        if not bb[1].startswith("Beginning balance as of ") or bb[2] != "" or abs(num(bb[3]) - begin) > 0.005:
            errs.append("beginning balance row wrong")
        bal = begin; c = 0.0; d = 0.0
        prev = None
        for i in range(8, len(reader)):
            r = reader[i]
            ln = i + 1
            if len(r) != 4 or not AMT_RE.match(r[2]):
                errs.append(f"line {ln}: bad row {r}")
                continue
            amt = float(r[2])
            bal = round(bal + amt, 2)
            if abs(num(r[3]) - bal) > 0.005:
                errs.append(f"line {ln}: running balance {r[3]} != {bal:.2f}")
                bal = num(r[3])
            if amt > 0:
                c += amt
            else:
                d += amt
            dt = pdate(r[0])
            if prev and dt < prev:
                errs.append(f"line {ln}: not oldest-first")
            prev = dt
            rows[ln] = dict(date=dt, desc=r[1], out=-amt, raw=r)
        if abs(c - credits) > 0.01 or abs(d - debits) > 0.01 or abs(begin + c + d - endb) > 0.01:
            errs.append(f"summary totals mismatch credits {c:.2f}/{credits} debits {d:.2f}/{debits}")
    else:
        if reader[0] != HEADERS[fmt]:
            errs.append("bad header")
        prev = None
        for i in range(1, len(reader)):
            r = reader[i]
            ln = i + 1
            if len(r) != len(HEADERS[fmt]):
                errs.append(f"line {ln}: wrong field count")
                continue
            if fmt == "chase_card":
                amt_s = r[5]
                dt = pdate(r[0])
                post = pdate(r[1])
                if not 0 <= (post - dt).days <= 3:
                    errs.append(f"line {ln}: post date gap")
                typ = r[4]
                if typ not in ("Sale", "Payment", "Return"):
                    errs.append(f"line {ln}: bad type {typ}")
                amt = float(amt_s) if AMT_RE.match(amt_s) else None
                if amt is None:
                    errs.append(f"line {ln}: bad amount {amt_s}")
                    continue
                if (typ == "Sale" and amt > 0) or (typ in ("Payment", "Return") and amt < 0):
                    errs.append(f"line {ln}: sign/type mismatch")
                out = -amt
                rows[ln] = dict(date=dt, desc=r[2], out=out, typ=typ, raw=r)
            else:
                if not AMT_RE.match(r[2]):
                    errs.append(f"line {ln}: bad amount {r[2]}")
                    continue
                dt = pdate(r[0])
                rows[ln] = dict(date=dt, desc=r[1], out=float(r[2]), raw=r)
            if prev and dt > prev:
                errs.append(f"line {ln}: not newest-first")
            prev = dt
    if rows:
        ds = [r["date"] for r in rows.values()]
        span = months_between(min(ds), max(ds)) + 1
        if not 13 <= span <= 27:
            errs.append(f"date span {span} months")
    return rows


def monthly_gaps_ok(dates):
    return all(25 <= (b - a).days <= 36 for a, b in zip(dates, dates[1:]))


def check_series(s, rows, fmt, errs, tag):
    kind = s["kind"]
    lines = s["lines"]
    srows = []
    for ln in lines:
        if ln not in rows:
            errs.append(f"{tag}: line {ln} is not a transaction row")
            return
        r = rows[ln]
        if not matches(s["merchant"], r["desc"]):
            errs.append(f"{tag}: line {ln} '{r['desc']}' does not match merchant")
        srows.append(r)
    srows.sort(key=lambda r: r["date"])
    dates = [r["date"] for r in srows]
    prices = [round(r["out"], 2) for r in srows]
    if kind == "lookalike":
        if len(srows) < 3:
            errs.append(f"{tag}: fewer than 3 lines")
        return
    for ln in lines:
        r = rows[ln]
        if r["out"] < 0 or (fmt == "chase_card" and r["typ"] != "Sale"):
            errs.append(f"{tag}: line {ln} is not a charge")
    if s.get("cadence") != ("yearly" if kind == "yearly" else "monthly"):
        errs.append(f"{tag}: cadence field wrong")
    if abs(s["current_price"] - prices[-1]) > 0.001:
        errs.append(f"{tag}: current_price {s['current_price']} != last charge {prices[-1]}")
    if kind == "monthly":
        if len(prices) < 3:
            errs.append(f"{tag}: monthly with <3 charges")
        if not monthly_gaps_ok(dates):
            errs.append(f"{tag}: monthly gaps {[(b - a).days for a, b in zip(dates, dates[1:])]}")
        if max(prices) - min(prices) > 0.10:
            errs.append(f"{tag}: monthly price spread {min(prices)}..{max(prices)}")
    elif kind == "yearly":
        if len(prices) < 2:
            errs.append(f"{tag}: yearly with <2 charges")
        if not all(355 <= (b - a).days <= 375 for a, b in zip(dates, dates[1:])):
            errs.append(f"{tag}: yearly gaps wrong")
        if len(set(prices)) != 1:
            errs.append(f"{tag}: yearly prices differ {prices}")
    elif kind == "price_increase":
        old = s["old_price"]
        k = 0
        while k < len(prices) and abs(prices[k] - old) < 0.001:
            k += 1
        new = prices[k:]
        if k < 2 or not new or len(set(new)) != 1:
            errs.append(f"{tag}: price_increase pattern wrong {prices}")
        elif not (old * 1.04 <= new[0] <= old * 1.61):
            errs.append(f"{tag}: increase step {old}->{new[0]} outside 5-60%")
        if not monthly_gaps_ok(dates):
            errs.append(f"{tag}: monthly gaps wrong")
    elif kind == "trial_to_paid":
        tp = s["trial_price"]
        k = 0
        while k < len(prices) and abs(prices[k] - tp) < 0.001:
            k += 1
        full = prices[k:]
        if not 1 <= k <= 3 or len(full) < 2 or len(set(full)) != 1:
            errs.append(f"{tag}: trial pattern wrong {prices}")
        elif not (tp in TRIAL_OK or tp < full[0] / 2):
            errs.append(f"{tag}: trial price {tp} not promotional vs {full[0]}")
        if not monthly_gaps_ok(dates):
            errs.append(f"{tag}: monthly gaps wrong")
    else:
        errs.append(f"{tag}: unknown kind {kind}")


def main():
    truth = json.load(open(os.path.join(HERE, "truth.json")))
    csvs = sorted(f for f in os.listdir(HERE) if f.endswith(".csv"))
    problems = []
    if sorted(truth) != csvs:
        problems.append(f"truth keys {sorted(truth)} != csv files {csvs}")
    totals = {}
    fmts = {}
    for fname in csvs:
        info = truth.get(fname)
        if not info:
            continue
        fmt = info["format"]
        fmts[fmt] = fmts.get(fmt, 0) + 1
        errs = []
        rows = load(os.path.join(HERE, fname), fmt, errs)
        seen_lines = {}
        merchants = set()
        for i, s in enumerate(info["series"]):
            tag = f"series {i} {s['kind']} {s['merchant']}"
            totals[s["kind"]] = totals.get(s["kind"], 0) + 1
            if s["merchant"] in merchants:
                errs.append(f"{tag}: merchant used twice in file")
            merchants.add(s["merchant"])
            if len(set(s["lines"])) != len(s["lines"]):
                errs.append(f"{tag}: duplicate line numbers")
            for ln in s["lines"]:
                if ln in seen_lines:
                    errs.append(f"{tag}: line {ln} also in {seen_lines[ln]}")
                seen_lines[ln] = tag
            check_series(s, rows, fmt, errs, tag)
        # a series row must not also match another series' merchant; noise must not match any
        for ln, r in rows.items():
            hits = [m for m in merchants if matches(m, r["desc"])]
            own = seen_lines.get(ln)
            if own is None and hits:
                errs.append(f"unlabelled line {ln} '{r['desc']}' matches series merchant {hits}")
            if own is not None and len(hits) > 1:
                errs.append(f"line {ln} '{r['desc']}' matches several merchants {hits}")
        for e in errs:
            problems.append(f"{fname}: {e}")
    for k in ("monthly", "yearly", "price_increase", "trial_to_paid", "lookalike"):
        if totals.get(k, 0) < 30:
            problems.append(f"kind {k}: only {totals.get(k, 0)} series (<30)")
    print("files:", len(csvs), "formats:", fmts)
    print("series per kind:", totals)
    if problems:
        print(f"{len(problems)} PROBLEMS")
        for p in problems[:80]:
            print(" -", p)
        sys.exit(1)
    print("CLEAN")


if __name__ == "__main__":
    main()
