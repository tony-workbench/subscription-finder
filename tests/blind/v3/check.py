"""Re-read every CSV and check it against truth.json. Exit code 1 on any error."""
import csv
import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime

import merchants as MD

HERE = os.path.dirname(os.path.abspath(__file__))
KINDS = ["monthly", "yearly", "price_increase", "trial_to_paid", "lookalike"]
errors = []


def err(f, msg):
    errors.append(f"{f}: {msg}")


def norm(s):
    return re.sub(r"\s+", " ", s.upper())


KEYS, FAMOUS = {}, {}
for m in MD.SUBS + MD.YEARLY_ONLY:
    KEYS[m.name] = m.keys
    FAMOUS[m.name] = m.fam
for tbl in (MD.LOOK_CARD, MD.LOOK_BANK):
    for ents in tbl.values():
        for e in ents:
            KEYS[e[0]] = [k.upper() for k in e[1]]


def pdate(s):
    return datetime.strptime(s, "%m/%d/%Y").date()


def pnum(s):
    return float(s.replace(",", ""))


def months_span(d0, d1):
    return (d1.year - d0.year) * 12 + d1.month - d0.month + 1


def core(desc):
    s = norm(desc)
    s = re.sub(r"^(CHECKCARD|PURCHASE) \d{4} ", "", s)
    s = re.sub(r"^(SQ \*|TST\* ?|SP |PAYPAL \*|PP\*|APLPAY )", "", s)
    s = re.sub(r"[^A-Z ]", " ", s)
    return " ".join(s.split()[:2])


def parse_file(fname, fmt):
    lines = open(os.path.join(HERE, fname), newline="").read().split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    rows = {}  # line number -> dict(date, amount_out (positive = charge), desc, charge)
    n = len(lines)
    if not 80 <= n <= 400:
        err(fname, f"line count {n} outside 80..400")
    if fmt == "chase_card":
        if lines[0] != "Transaction Date,Post Date,Description,Category,Type,Amount,Memo":
            err(fname, "bad chase header")
        prev = None
        for i in range(1, n):
            f = next(csv.reader([lines[i]]))
            if len(f) != 7:
                err(fname, f"line {i + 1}: {len(f)} fields")
                continue
            td, pd, desc, cat, typ, amt = pdate(f[0]), pdate(f[1]), f[2], f[3], f[4], float(f[5])
            if not 0 <= (pd - td).days <= 3:
                err(fname, f"line {i + 1}: post date gap {(pd - td).days}")
            if typ == "Sale" and amt > 0 or typ in ("Payment", "Return") and amt <= 0 or typ not in ("Sale", "Payment", "Return"):
                err(fname, f"line {i + 1}: type/sign mismatch {typ} {amt}")
            if prev and td > prev:
                err(fname, f"line {i + 1}: not newest first")
            prev = td
            rows[i + 1] = dict(date=td, out=-amt, desc=desc, charge=(typ == "Sale"))
    elif fmt == "amex":
        if lines[0] != "Date,Description,Amount":
            err(fname, "bad amex header")
        prev = None
        for i in range(1, n):
            f = next(csv.reader([lines[i]]))
            if len(f) != 3:
                err(fname, f"line {i + 1}: {len(f)} fields")
                continue
            d, desc, amt = pdate(f[0]), f[1], float(f[2])
            if prev and d > prev:
                err(fname, f"line {i + 1}: not newest first")
            prev = d
            charge = amt >= 0 and "THANK YOU" not in desc
            rows[i + 1] = dict(date=d, out=amt, desc=desc, charge=charge)
    else:
        pre = [next(csv.reader([lines[i]])) for i in range(5)]
        if pre[0] != ["Description", "", "Summary Amt."] or lines[5] != "" or \
                lines[6] != "Date,Description,Amount,Running Bal.":
            err(fname, "bad bofa preamble/header")
        begin, tcr, tdb, endb = (pnum(pre[k][2]) for k in (1, 2, 3, 4))
        f8 = next(csv.reader([lines[7]]))
        if not f8[1].startswith("Beginning balance") or pnum(f8[3]) != begin:
            err(fname, "bad beginning balance row")
        bal, cr, db, prev = begin, 0.0, 0.0, None
        for i in range(8, n):
            f = next(csv.reader([lines[i]]))
            if len(f) != 4:
                err(fname, f"line {i + 1}: {len(f)} fields")
                continue
            d, desc, amt, rb = pdate(f[0]), f[1], float(f[2]), pnum(f[3])
            if "," in f[2] or "$" in f[2]:
                err(fname, f"line {i + 1}: amount formatting")
            bal = round(bal + amt, 2)
            if abs(bal - rb) > 0.005:
                err(fname, f"line {i + 1}: running balance {rb} != {bal}")
            if amt > 0:
                cr += amt
            else:
                db += amt
            if prev and d < prev:
                err(fname, f"line {i + 1}: not oldest first")
            prev = d
            rows[i + 1] = dict(date=d, out=-amt, desc=desc, charge=amt <= 0)
        if abs(cr - tcr) > 0.01 or abs(db - tdb) > 0.01 or abs(bal - endb) > 0.01:
            err(fname, "preamble totals do not match rows")
        ps = pdate(re.search(r"\d\d/\d\d/\d{4}", pre[1][0]).group())
        pe = pdate(re.search(r"\d\d/\d\d/\d{4}", pre[4][0]).group())
        if not 13 <= months_span(ps, pe) <= 26:
            err(fname, f"statement span {months_span(ps, pe)} months")
    for r in rows.values():
        if not re.fullmatch(r"-?\d+\.\d\d", f"{r['out']:.2f}".lstrip("-") if True else ""):
            pass
    ds = [r["date"] for r in rows.values()]
    if fmt != "bofa_checking" and ds and not 12 <= months_span(min(ds), max(ds)) <= 26:
        err(fname, f"row date span {months_span(min(ds), max(ds))} months")
    return rows


def gaps(ds):
    return [(b - a).days for a, b in zip(ds, ds[1:])]


def close(a, b, tol=0.065):
    return abs(a - b) <= tol


def check_series(fname, s, rows):
    kind, lines = s["kind"], s["lines"]
    name = s["merchant"]
    if name not in KEYS:
        err(fname, f"{name}: unknown merchant")
        return
    keys = KEYS[name]
    pts = []
    for ln in lines:
        r = rows.get(ln)
        if r is None:
            err(fname, f"{name}: line {ln} is not a data row")
            return
        if not r["charge"]:
            err(fname, f"{name}: line {ln} is not a charge")
        if not any(k in norm(r["desc"]) for k in keys):
            err(fname, f"{name}: line {ln} descriptor '{r['desc']}' lacks merchant key")
        pts.append((r["date"], round(r["out"], 2)))
    pts.sort()
    ds = [p[0] for p in pts]
    ps = [p[1] for p in pts]
    if kind == "lookalike":
        if len(pts) < 3:
            err(fname, f"{name}: lookalike with {len(pts)} lines")
        return
    if s.get("cadence") != ("yearly" if kind == "yearly" else "monthly"):
        err(fname, f"{name}: cadence {s.get('cadence')}")
    if not close(s["current_price"], ps[-1], 0.001):
        err(fname, f"{name}: current_price {s['current_price']} != last {ps[-1]}")
    g = gaps(ds)
    if kind == "yearly":
        if len(pts) < 2:
            err(fname, f"{name}: yearly with {len(pts)} charges")
        if any(not 350 <= x <= 380 for x in g):
            err(fname, f"{name}: yearly gaps {g}")
        if max(ps) - min(ps) > 0.001:
            err(fname, f"{name}: yearly prices vary {ps}")
        return
    if any(not 24 <= x <= 36 for x in g):
        err(fname, f"{name}: monthly gaps {g}")
    if len(pts) < 3:
        err(fname, f"{name}: monthly-type with {len(pts)} charges")
    if kind == "monthly":
        if max(ps) - min(ps) > 0.065:
            err(fname, f"{name}: monthly prices vary {ps}")
    elif kind == "price_increase":
        old, new = s["old_price"], s["current_price"]
        if not 1.05 <= new / old <= 1.60:
            err(fname, f"{name}: increase ratio {new / old:.2f}")
        k = 0
        while k < len(ps) and close(ps[k], old):
            k += 1
        if k < 2 or k == len(ps) or not all(close(p, new) for p in ps[k:]):
            err(fname, f"{name}: price_increase pattern {ps}")
    elif kind == "trial_to_paid":
        t, full = s["trial_price"], s["current_price"]
        k = 0
        while k < len(ps) and close(ps[k], t, 0.001):
            k += 1
        if not 1 <= k <= 3 or len(ps) - k < 2 or not all(close(p, full) for p in ps[k:]):
            err(fname, f"{name}: trial pattern {ps}")
        if not (t in (0.0, 0.99, 1.0, 1.99) or t < full / 2):
            err(fname, f"{name}: trial price {t} vs full {full}")


def main():
    truth = json.load(open(os.path.join(HERE, "truth.json")))
    csvs = sorted(f for f in os.listdir(HERE) if f.endswith(".csv"))
    if sorted(truth) != csvs:
        err("truth.json", "file list mismatch with CSVs on disk")
    totals, fmts, subs_total, subs_famous = Counter(), Counter(), 0, 0
    for fname in csvs:
        t = truth.get(fname)
        if not t:
            continue
        fmt = t["format"]
        if not fname.endswith(fmt + ".csv"):
            err(fname, "format/name mismatch")
        fmts[fmt] += 1
        rows = parse_file(fname, fmt)
        names, seen_lines = set(), {}
        file_kinds = Counter()
        for s in t["series"]:
            if s["merchant"] in names:
                err(fname, f"merchant {s['merchant']} in two series")
            names.add(s["merchant"])
            for ln in s["lines"]:
                if ln in seen_lines:
                    err(fname, f"line {ln} in two series")
                seen_lines[ln] = s["merchant"]
            check_series(fname, s, rows)
            totals[s["kind"]] += 1
            file_kinds[s["kind"]] += 1
            if s["kind"] != "lookalike":
                subs_total += 1
                subs_famous += FAMOUS.get(s["merchant"], False)
        if len(file_kinds) < 4:
            err(fname, f"poor kind mix {dict(file_kinds)}")
        # keys of labelled merchants must not show up on unlabelled or other-series rows
        allkeys = {s["merchant"]: KEYS.get(s["merchant"], []) for s in t["series"]}
        for ln, r in rows.items():
            owner = seen_lines.get(ln)
            for nm, ks in allkeys.items():
                if nm != owner and any(k in norm(r["desc"]) for k in ks):
                    err(fname, f"line {ln} '{r['desc']}' contains key of {nm} but labelled {owner}")
        # unlabelled debits must not hide a repeated merchant (>= 3 rows)
        c = Counter(core(r["desc"]) for ln, r in rows.items()
                    if ln not in seen_lines and r["charge"] and r["out"] > 0)
        for k, v in c.items():
            if v >= 3 and not k.startswith(("BKOFAMERICA ATM",)):
                err(fname, f"unlabelled merchant '{k}' appears {v} times")
    for k in KINDS:
        if totals[k] < 30:
            err("TOTAL", f"{k}: only {totals[k]} series")
    if subs_total and (subs_total - subs_famous) / subs_total < 1 / 3:
        err("TOTAL", "fewer than a third of subscription series are non-famous merchants")
    print("per-kind series:", dict(totals))
    print("formats:", dict(fmts))
    print(f"subscription series: {subs_total}, non-famous: {subs_total - subs_famous}")
    if errors:
        print(f"\n{len(errors)} ERRORS")
        for e in errors[:80]:
            print(" ", e)
        sys.exit(1)
    print("ALL CHECKS PASSED")


if __name__ == "__main__":
    main()
