#!/usr/bin/env python3
"""Re-read every CSV and validate truth.json. Exit 1 on any problem."""
import csv, json, os, re, sys
import datetime as dt
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
truth = json.load(open(os.path.join(HERE, "truth.json")))
toks = json.load(open(os.path.join(HERE, "merchant_tokens.json")))
errs = []
kind_counts = Counter()
fmt_counts = Counter()
PROMO = {0.0, 0.99, 1.0, 1.99}
HEADERS = {"chase_card": ["Transaction Date", "Post Date", "Description", "Category", "Type", "Amount", "Memo"],
           "amex": ["Date", "Description", "Amount"]}


def E(f, msg):
    errs.append("%s: %s" % (f, msg))


def pd(s):
    return dt.datetime.strptime(s, "%m/%d/%Y").date()


def num(s):
    return float(s.replace(",", ""))


def tok_match(tok, desc):
    t, d = tok.upper(), " ".join(desc.upper().split())
    pat = "(?<![A-Z0-9])" + re.escape(t)
    if t[-1].isalnum() and len(t) <= 4:
        pat += "(?![A-Z0-9])"
    return re.search(pat, d) is not None


def parse(fname, fmt):
    """Return {line_no: dict(date, desc, charge(float, positive = money out), is_charge)} and n_lines."""
    path = os.path.join(HERE, fname)
    raw = open(path, newline="").read()
    lines = raw.split("\n")
    if lines[-1] == "":
        lines = lines[:-1]
    n = len(lines)
    rows = {}
    if fmt in HEADERS:
        recs = list(csv.reader(lines))
        if recs[0] != HEADERS[fmt]:
            E(fname, "bad header %r" % recs[0])
        prev = None
        for i, r in enumerate(recs[1:], start=2):
            if fmt == "chase_card":
                if len(r) != 7:
                    E(fname, "line %d has %d fields" % (i, len(r))); continue
                td, pdate, desc, cat, typ, amt, memo = r
                a = float(amt)
                d = pd(td)
                lag = (pd(pdate) - d).days
                if not 0 <= lag <= 3:
                    E(fname, "line %d post date lag %d" % (i, lag))
                if typ == "Sale" and a > 0: E(fname, "line %d Sale positive" % i)
                if typ in ("Payment", "Return") and a <= 0: E(fname, "line %d %s not positive" % (i, typ))
                if typ not in ("Sale", "Payment", "Return"): E(fname, "line %d type %s" % (i, typ))
                is_charge = typ == "Sale"
                charge = -a
            else:
                if len(r) != 3:
                    E(fname, "line %d has %d fields" % (i, len(r))); continue
                ds, desc, amt = r
                a = float(amt)
                d = pd(ds)
                low = desc.upper()
                is_charge = a >= 0 and "PAYMENT" not in low.split("-")[0] or (a >= 0 and "THANK YOU" not in low)
                is_charge = a >= 0
                charge = a
            if not re.fullmatch(r"-?\d+\.\d\d", amt):
                E(fname, "line %d amount format %r" % (i, amt))
            if prev and d > prev:
                E(fname, "line %d not newest-first" % i)
            prev = d
            rows[i] = dict(date=d, desc=desc, charge=charge, is_charge=is_charge)
    else:  # bofa_checking
        pre = list(csv.reader(lines[:5]))
        if pre[0] != ["Description", "", "Summary Amt."]: E(fname, "bad preamble header")
        begin = num(pre[1][2]); credits = num(pre[2][2]); debits = num(pre[3][2]); ending = num(pre[4][2])
        if lines[5] != "": E(fname, "line 6 not blank")
        if lines[6] != "Date,Description,Amount,Running Bal.": E(fname, "bad table header")
        recs = list(csv.reader(lines[7:]))
        if recs[0][1] != pre[1][0] or num(recs[0][3]) != begin:
            E(fname, "beginning balance row mismatch")
        bal = begin; c_sum = 0.0; d_sum = 0.0; prev = None
        for i, r in enumerate(recs[1:], start=9):
            ds, desc, amt, rb = r
            if not re.fullmatch(r"-?\d+\.\d\d", amt): E(fname, "line %d amount format %r" % (i, amt))
            a = float(amt)
            bal = round(bal + a, 2)
            if abs(bal - num(rb)) > 0.005: E(fname, "line %d running balance %s vs %.2f" % (i, rb, bal))
            if a > 0: c_sum += a
            else: d_sum += a
            d = pd(ds)
            if prev and d < prev: E(fname, "line %d not oldest-first" % i)
            prev = d
            rows[i] = dict(date=d, desc=desc, charge=-a, is_charge=a <= 0)
        if abs(c_sum - credits) > 0.01: E(fname, "total credits mismatch")
        if abs(d_sum - debits) > 0.01: E(fname, "total debits mismatch")
        if abs(bal - ending) > 0.01: E(fname, "ending balance mismatch")
    return rows, n


def close(a, b, tol=0.005):
    return abs(a - b) <= tol


for fname, info in truth.items():
    fmt = info["format"]
    fmt_counts[fmt] += 1
    if not fname.endswith(fmt + ".csv"): E(fname, "format/name mismatch")
    rows, n = parse(fname, fmt)
    if not 80 <= n <= 400: E(fname, "line count %d outside 80-400" % n)
    tokmap = {t["merchant"]: t["tokens"] for t in toks[fname]}
    seen_lines = {}
    names = [s["merchant"] for s in info["series"]]
    if len(set(names)) != len(names): E(fname, "duplicate merchant names")
    # dates span
    alld = sorted(r["date"] for r in rows.values())
    months = (alld[-1].year - alld[0].year) * 12 + alld[-1].month - alld[0].month + 1
    if not 13 <= months <= 26: E(fname, "span %d months" % months)
    for s in info["series"]:
        k = s["kind"]; kind_counts[k] += 1
        mtoks = tokmap[s["merchant"]]
        L = s["lines"]
        if L != sorted(L) or len(set(L)) != len(L): E(fname, "%s lines not sorted/unique" % s["merchant"])
        for ln in L:
            if ln in seen_lines: E(fname, "line %d in two series (%s, %s)" % (ln, seen_lines[ln], s["merchant"]))
            seen_lines[ln] = s["merchant"]
            r = rows.get(ln)
            if r is None: E(fname, "%s line %d is not a transaction row" % (s["merchant"], ln)); continue
            if not r["is_charge"]: E(fname, "%s line %d is not a charge" % (s["merchant"], ln))
            if not any(tok_match(t, r["desc"]) for t in mtoks):
                E(fname, "%s line %d desc %r lacks merchant token" % (s["merchant"], ln, r["desc"]))
        srows = sorted((rows[ln] for ln in L if ln in rows), key=lambda r: r["date"])
        amts = [round(r["charge"], 2) for r in srows]
        dates = [r["date"] for r in srows]
        gaps = [(b - a).days for a, b in zip(dates, dates[1:])]
        if k == "lookalike":
            if len(L) < 3: E(fname, "lookalike %s has %d lines" % (s["merchant"], len(L)))
            continue
        cad = s.get("cadence")
        if k == "yearly":
            if cad != "yearly": E(fname, "%s cadence" % s["merchant"])
            if len(L) < 2: E(fname, "yearly %s has %d charges" % (s["merchant"], len(L)))
            if any(not 350 <= g <= 380 for g in gaps): E(fname, "yearly %s gaps %s" % (s["merchant"], gaps))
            if len(set(amts)) != 1: E(fname, "yearly %s prices %s" % (s["merchant"], amts))
        else:
            if cad != "monthly": E(fname, "%s cadence" % s["merchant"])
            if len(L) < 3: E(fname, "%s %s has %d charges" % (k, s["merchant"], len(L)))
            if any(not 23 <= g <= 38 for g in gaps): E(fname, "%s %s gaps %s" % (k, s["merchant"], gaps))
        if not close(amts[-1], s["current_price"]): E(fname, "%s current_price %s vs last %s" % (s["merchant"], s["current_price"], amts[-1]))
        if k == "yearly":
            pass
        elif k == "monthly":
            if max(amts) - min(amts) > 0.10: E(fname, "monthly %s prices vary %s" % (s["merchant"], amts))
        elif k == "price_increase":
            old, new = s["old_price"], s["current_price"]
            n_old = sum(1 for a in amts if close(a, old)); n_new = sum(1 for a in amts if close(a, new))
            first_new = next(i for i, a in enumerate(amts) if close(a, new)) if n_new else None
            if n_old < 2 or n_new < 1 or n_old + n_new != len(amts) or first_new != n_old:
                E(fname, "price_increase %s sequence %s" % (s["merchant"], amts))
            if not 1.05 <= new / old <= 1.60: E(fname, "price_increase %s ratio %.3f" % (s["merchant"], new / old))
        elif k == "trial_to_paid":
            tp, full = s["trial_price"], s["current_price"]
            n_t = 0
            while n_t < len(amts) and close(amts[n_t], tp): n_t += 1
            rest = amts[n_t:]
            if not 1 <= n_t <= 3 or len(rest) < 2 or any(not close(a, full) for a in rest):
                E(fname, "trial %s sequence %s" % (s["merchant"], amts))
            if not (tp in PROMO or tp < 0.5 * full) or tp >= 0.5 * full and tp not in PROMO:
                E(fname, "trial %s price %s vs full %s" % (s["merchant"], tp, full))
            if tp >= full: E(fname, "trial price not below full")
        else:
            E(fname, "unknown kind %s" % k)
    # no merchant reused: tokens of one series must not appear in any other row
    for s in info["series"]:
        own = set(s["lines"])
        for ln, r in rows.items():
            if ln in own: continue
            if any(tok_match(t, r["desc"]) for t in tokmap[s["merchant"]]):
                E(fname, "token of %s appears in unlabelled/other row %d: %r" % (s["merchant"], ln, r["desc"]))

for k in ["monthly", "yearly", "price_increase", "trial_to_paid", "lookalike"]:
    if kind_counts[k] < 30: errs.append("TOTAL %s only %d" % (k, kind_counts[k]))

print("files:", len(truth), dict(fmt_counts))
print("series per kind:", dict(kind_counts))
if errs:
    print("%d PROBLEMS" % len(errs))
    for e in errs[:80]: print("  " + e)
    sys.exit(1)
print("CLEAN")
