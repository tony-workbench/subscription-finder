"""Generate synthetic labelled bank / card statements.

Writes s01..s34 CSV files, truth.json and _meta.json (match keywords used by check.py)
into this folder. Everything is synthetic; seeded so reruns are identical.
"""
import calendar
import csv
import datetime as dt
import io
import json
import os
import random
import re
import string

from catalog import SUBS, LOOK, NOISE, RWORDS1, RWORDS2, SWORDS2, PWORDS, BWORDS, DD_REST, MEMOS, FIRST, LAST, CITIES, TRAVEL_CITIES, EMPLOYERS

HERE = os.path.dirname(os.path.abspath(__file__))
R = random.Random(20261213)
N_FILES = 34
LATEST_END = dt.date(2026, 11, 30)
FORMATS = (["chase_card"] * 12) + (["amex"] * 11) + (["bofa_checking"] * 11)


# ------------------------------------------------------------------ helpers
def add_months(y, m, k):
    t = y * 12 + (m - 1) + k
    return t // 12, t % 12 + 1


def clamp_day(y, m, d):
    return dt.date(y, m, min(d, calendar.monthrange(y, m)[1]))


def money(x):
    return round(x + 1e-9, 2)


def weekend_shift(d):
    while d.weekday() >= 5:
        d += dt.timedelta(days=1)
    return d


def rdigits(n):
    return "".join(R.choice(string.digits) for _ in range(n))


def ralnum(n, lower=False):
    chars = (string.ascii_lowercase if lower else string.ascii_uppercase) + string.digits
    return "".join(R.choice(chars) for _ in range(n))


class Ctx:
    """Per-file context: person, city, used names."""

    def __init__(self, idx, fmt):
        self.idx = idx
        self.fmt = fmt
        self.first = R.choice(FIRST)
        self.last = R.choice(LAST)
        self.city, self.st = R.choice(CITIES)
        months = R.randint(13, 26)
        latest_start_idx = (LATEST_END.year * 12 + LATEST_END.month - 1) - (months - 1)
        earliest_idx = 2023 * 12 + 0
        s_idx = R.randint(earliest_idx, latest_start_idx)
        self.start = dt.date(s_idx // 12, s_idx % 12 + 1, 1)
        ey, em = add_months(self.start.year, self.start.month, months - 1)
        self.end = dt.date(ey, em, calendar.monthrange(ey, em)[1])
        self.months = months
        self.used_fams = set()
        self.used_people = {f"{self.first} {self.last}"}
        self.kws = []  # all labelled keywords in this file

    @property
    def indn(self):
        return f"{self.first} {self.last}".upper()

    def new_person(self):
        while True:
            p = f"{R.choice(FIRST)} {R.choice(LAST)}"
            if p not in self.used_people and p.split()[0] != self.first and p.split()[1] != self.last:
                self.used_people.add(p)
                return p


def fill(tmpl, ctx, st, date):
    """Fill a descriptor template. st = per-series state dict (may be empty)."""

    def rep(mo):
        k = mo.group(1)
        if re.fullmatch(r"d\d+", k):
            return rdigits(int(k[1:]))
        if re.fullmatch(r"A\d+", k):
            return ralnum(int(k[1:]))
        if k == "a10":
            return ralnum(10, lower=True)
        if re.fullmatch(r"[FG]\d+", k):
            if k not in st:
                st[k] = rdigits(int(k[1:]))
            return st[k]
        if k in ("S3", "S4", "S5", "S6"):
            if k not in st:
                st[k] = rdigits(int(k[1]))
                st[k + "alt"] = rdigits(int(k[1]))
            return st[k + "alt"] if R.random() < 0.12 else st[k]
        if k == "AB3":
            if "AB3" not in st:
                st["AB3"] = (ctx.city.replace(" ", "")[:3]).upper() if R.random() < 0.6 else ralnum(3)
            return st["AB3"]
        if k == "CITY":
            return ctx.city.upper()
        if k == "City":
            return ctx.city
        if k == "ST":
            return ctx.st
        if k in ("CITY2", "ST2"):
            if "tc" not in st:
                st["tc"] = R.choice(TRAVEL_CITIES)
            return st["tc"][0] if k == "CITY2" else st["tc"][1]
        if k == "MON":
            return date.strftime("%b")
        if k == "YYYY":
            return str(date.year)
        if k == "MM":
            return date.strftime("%m")
        if k == "DD":
            return date.strftime("%d")
        if k == "DAY":
            return date.strftime("%a").upper()
        if k == "HR":
            return str(R.randint(1, 11))
        if k == "INDN":
            return ctx.indn
        if k == "PERSON":
            return st["person"]
        if k == "PFIRST":
            return st["person"].split()[0].upper()
        if k == "PFirst":
            return st["person"].split()[0]
        if k == "PINIT":
            return st["person"].split()[1][0].upper()
        if k == "MEMO":
            return R.choice(MEMOS)
        if k == "REST":
            return R.choice(DD_REST)
        if k in ("RNAME", "RNAME2", "SNAME", "PNAME", "BNAME"):
            return st[k]
        raise KeyError(k)

    return re.sub(r"\{(\w+)\}", rep, tmpl)


def pick_tmpl(tmpls):
    # first template dominates, the rest appear now and then
    if len(tmpls) == 1 or R.random() < 0.62:
        return tmpls[0]
    return R.choice(tmpls[1:])


# ------------------------------------------------------------------ date series
def monthly_dates(ctx, start_offset, n, base_day, bank_ach=False):
    out = []
    for k in range(n):
        y, m = add_months(ctx.start.year, ctx.start.month, start_offset + k)
        d = clamp_day(y, m, base_day)
        drift = R.choices([0, 1, 2, -1], [72, 14, 6, 8])[0]
        d += dt.timedelta(days=drift)
        if bank_ach:
            d = weekend_shift(d)
        if d < ctx.start:
            d = ctx.start
        if d > ctx.end:
            break
        out.append(d)
    return out


def yearly_dates(ctx, n):
    span_days = (ctx.end - ctx.start).days
    need = 366 * (n - 1) + 4
    if span_days < need:
        return None
    a = ctx.start + dt.timedelta(days=R.randint(0, span_days - need))
    out = []
    for k in range(n):
        y = a.year + k
        d = clamp_day(y, a.month, a.day)
        if k:
            d += dt.timedelta(days=R.choice([0, 0, 0, 1, -1, 2, 3]))
        out.append(d)
    return out if out[-1] <= ctx.end else None


# ------------------------------------------------------------------ series builders
def choose_sub(ctx, need):
    cands = [s for s in SUBS if s.get(need) and s["fam"] not in ctx.used_fams]
    s = R.choice(cands)
    ctx.used_fams.add(s["fam"])
    return s


def sub_mode(ctx, s):
    if ctx.fmt == "bofa_checking" and s.get("ach") and R.random() < 0.7:
        return "ach"
    return "card"


def build_monthly(ctx):
    s = choose_sub(ctx, "m")
    price = R.choice(s["m"])
    mode = sub_mode(ctx, s)
    for _ in range(50):
        start_off = R.randint(0, max(0, ctx.months - 4))
        n = ctx.months - start_off
        if R.random() < 0.25:
            n = R.randint(3, n)
        dates = monthly_dates(ctx, start_off, n, R.randint(1, 31), mode == "ach")
        if len(dates) >= 3:
            break
    amts = [price] * len(dates)
    if R.random() < 0.15 and len(dates) >= 4:  # tax-like drift of a few cents
        k = R.randint(1, len(dates) - 1)
        delta = R.choice([0.01, 0.02, 0.03, 0.05, 0.06, 0.08])
        amts = [price] * k + [money(price + delta)] * (len(dates) - k)
    ev = list(zip(dates, amts))
    return dict(kind="monthly", sub=s, mode=mode, events=ev,
                truth=dict(kind="monthly", merchant=s["name"], cadence="monthly", current_price=amts[-1]))


def build_yearly(ctx):
    s = choose_sub(ctx, "y")
    price = R.choice(s["y"])
    mode = "card"
    n = 3 if (ctx.end - ctx.start).days > 2 * 366 + 30 and R.random() < 0.7 else 2
    dates = yearly_dates(ctx, n) or yearly_dates(ctx, 2)
    ev = [(d, price) for d in dates]
    return dict(kind="yearly", sub=s, mode=mode, events=ev, yearly=True,
                truth=dict(kind="yearly", merchant=s["name"], cadence="yearly", current_price=price))


def build_pi(ctx):
    s = choose_sub(ctx, "pi")
    old, new = R.choice(s["pi"])
    mode = sub_mode(ctx, s)
    for _ in range(100):
        start_off = R.randint(0, max(0, ctx.months - 4))
        dates = monthly_dates(ctx, start_off, ctx.months - start_off, R.randint(1, 31), mode == "ach")
        if len(dates) >= 3:
            break
    n_old = R.randint(2, len(dates) - 1)
    amts = [old] * n_old + [new] * (len(dates) - n_old)
    return dict(kind="price_increase", sub=s, mode=mode, events=list(zip(dates, amts)),
                truth=dict(kind="price_increase", merchant=s["name"], cadence="monthly", old_price=old, current_price=new))


def build_trial(ctx):
    s = choose_sub(ctx, "trial")
    tp, full = R.choice(s["trial"])
    mode = sub_mode(ctx, s)
    for _ in range(200):
        n_t = R.choice([1, 1, 2, 3]) if tp > 0 else R.choice([1, 1, 1, 2])
        start_off = R.randint(0, max(0, ctx.months - n_t - 3))
        base = R.randint(1, 28)
        tdates = monthly_dates(ctx, start_off, n_t, base, mode == "ach")
        if len(tdates) < n_t:
            continue
        if tp == 0 and n_t == 1 and R.random() < 0.5:
            first_full = tdates[-1] + dt.timedelta(days=R.choice([7, 14]))
        else:
            y, m = add_months(tdates[-1].year, tdates[-1].month, 1)
            first_full = clamp_day(y, m, base)
        # remaining full-price months anchored on first_full's day
        fdates = [first_full]
        k = 1
        while True:
            y, m = add_months(first_full.year, first_full.month, k)
            d = clamp_day(y, m, first_full.day) + dt.timedelta(days=R.choices([0, 1, 2, -1], [72, 14, 6, 8])[0])
            if mode == "ach":
                d = weekend_shift(d)
            if d > ctx.end:
                break
            fdates.append(d)
            k += 1
        if fdates[0] > ctx.end:
            continue
        if R.random() < 0.2 and len(fdates) > 3:
            fdates = fdates[:R.randint(2, len(fdates))]  # cancelled later
        if len(fdates) >= 2:
            break
    ev = [(d, tp) for d in tdates] + [(d, full) for d in fdates]
    return dict(kind="trial_to_paid", sub=s, mode=mode, events=ev,
                truth=dict(kind="trial_to_paid", merchant=s["name"], cadence="monthly", trial_price=tp, current_price=full))


def build_look(ctx, allow_bank):
    cands = [l for l in LOOK if l["fam"] not in ctx.used_fams and (l["where"] != "bank" or allow_bank)]
    if allow_bank and R.random() < 0.55:
        bank_c = [l for l in cands if l["where"] == "bank"]
        if bank_c:
            cands = bank_c
    l = R.choice(cands)
    ctx.used_fams.add(l["fam"])
    st = {}
    name = l["name"]
    kw = list(l["kw"])
    if l.get("person"):
        st["person"] = ctx.new_person()
        kw = [st["person"].upper()]
        if l["mode"] == "transfers" and l["fam"] == "cashapp":
            p = st["person"].split()
            kw = [f"{p[0].upper()} {p[1][0].upper()}"]
        if l["fam"] == "rentzelle":
            name = f"{st['person']} (rent)"
        elif l["fam"] == "zellefriend":
            name = st["person"]
        else:
            name = f"Cash App to {st['person'].split()[0]} {st['person'].split()[1][0]}"
    ev = []
    mode = l["mode"]
    if mode in ("visits", "transfers", "topup"):
        span = (ctx.end - ctx.start).days
        wlen = R.randint(min(60, span), span)
        w0 = ctx.start + dt.timedelta(days=R.randint(0, span - wlen))
        target = R.randint(4, 38 if mode == "visits" else 12)
        d = w0 + dt.timedelta(days=R.randint(0, 6))
        while d <= min(ctx.end, w0 + dt.timedelta(days=wlen)) and len(ev) < target:
            if mode == "topup":
                amt = R.choice(l["amts"])
            elif mode == "transfers":
                amt = R.choice([20, 25, 30, 35, 40, 45, 50, 60, 75, 80, 100, 120, 150, 200, 250]) if R.random() < 0.6 else money(R.uniform(l["lo"], l["hi"]))
                amt = min(amt, l["hi"] * 1.2)
            else:
                lo, hi = l["lo"], l["hi"]
                amt = money(lo + (hi - lo) * (R.random() ** 1.6))
            ev.append((d, money(amt)))
            d += dt.timedelta(days=R.randint(*l["gap"]))
        if len(ev) < 3:
            # pad with a few more visits after the window
            while len(ev) < 3:
                d = ev[-1][0] + dt.timedelta(days=R.randint(2, 9)) if ev else ctx.start + dt.timedelta(days=3)
                if d > ctx.end:
                    d = ctx.start + dt.timedelta(days=R.randint(0, 20))
                ev.append((d, money(R.uniform(l.get("lo", 10), l.get("hi", 40)))))
            ev.sort()
    elif mode == "monthly_fixed":
        amt = float(R.choice([round(R.uniform(l["lo"], l["hi"]) / 25) * 25, money(R.uniform(l["lo"], l["hi"]))]))
        if l["fam"] in ("rentzelle", "brightwater"):
            amt = float(round(R.uniform(l["lo"], l["hi"]) / 25) * 25)
        base = R.choice([1, 1, 1, 2, 3, 28]) if l["fam"] in ("rentzelle", "brightwater") else R.randint(1, 28)
        start_off = R.randint(0, max(0, ctx.months - 6))
        dates = monthly_dates(ctx, start_off, ctx.months - start_off, base, True)
        ev = [(d, amt) for d in dates]
    elif mode == "monthly_var":
        base = R.randint(5, 26)
        start_off = R.randint(0, max(0, ctx.months - 5))
        dates = monthly_dates(ctx, start_off, ctx.months - start_off, base, True)
        for d in dates:
            season = 1.0 + 0.45 * abs(((d.month + 5) % 12) - 6) / 6.0
            amt = money(R.uniform(l["lo"], l["hi"] * 0.75) * season)
            ev.append((d, amt))
    # template set
    if ctx.fmt == "bofa_checking":
        if l.get("bank"):
            mode_t = "bank"
        elif l.get("ach") and R.random() < 0.7:
            mode_t = "ach"
        else:
            mode_t = "card"
    else:
        mode_t = "card"
    return dict(kind="lookalike", look=l, mode=mode_t, events=ev, st=st, kw=kw,
                truth=dict(kind="lookalike", merchant=name))


# ------------------------------------------------------------------ rendering descriptors
def bank_wrap(desc, date, recurring=False):
    t = date - dt.timedelta(days=R.choice([0, 1, 1, 2]))
    mmdd = t.strftime("%m%d")
    r = R.random()
    if r < 0.55:
        s = f"CHECKCARD {mmdd} {desc} {rdigits(23)}"
        if recurring and R.random() < 0.5:
            s += " RECURRING"
        return s
    if r < 0.85:
        return f"PURCHASE {mmdd} {desc}"
    return f"CHECKCARD {mmdd} {desc}"


def card_trunc(desc):
    return desc[:40].rstrip() if len(desc) > 40 else desc


def series_desc(ctx, ser, date):
    st = ser.setdefault("st", {})
    if ser["kind"] == "lookalike":
        l = ser["look"]
        if ser["mode"] == "bank":
            return fill(pick_tmpl(l["bank"]), ctx, st, date)
        if ser["mode"] == "ach":
            return fill(pick_tmpl(l["ach"]), ctx, st, date)
        d = fill(pick_tmpl(l["card"]), ctx, st, date)
        return bank_wrap(d, date) if ctx.fmt == "bofa_checking" else card_trunc(d)
    s = ser["sub"]
    if ser["mode"] == "ach":
        return fill(pick_tmpl(s["ach"]), ctx, st, date)
    tm = s.get("ycard") if ser.get("yearly") and s.get("ycard") else s["card"]
    d = fill(pick_tmpl(tm), ctx, st, date)
    return bank_wrap(d, date, recurring=True) if ctx.fmt == "bofa_checking" else card_trunc(d)


# ------------------------------------------------------------------ noise
def noise_events(ctx, n, banned_kws):
    out = []
    fam_count = {}
    tries = 0
    span = (ctx.end - ctx.start).days
    while len(out) < n and tries < n * 50:
        tries += 1
        tmpl, fam, cat, lo, hi = R.choice(NOISE)
        st = {
            "RNAME": f"{R.choice(RWORDS1)} {R.choice(RWORDS2)}".upper() if R.random() < 0.7 else f"{R.choice(RWORDS1)} {R.choice(RWORDS2)}",
            "RNAME2": f"{R.choice(RWORDS1)} {R.choice(RWORDS2)}".upper(),
            "SNAME": f"{R.choice(RWORDS1)} {R.choice(SWORDS2)}".upper(),
            "PNAME": R.choice(PWORDS),
            "BNAME": R.choice(BWORDS),
        }
        date = ctx.start + dt.timedelta(days=R.randint(0, span))
        desc = fill(tmpl, ctx, st, date)
        famkey = fam or re.sub(r"[^A-Z]", "", desc.upper())[:14]
        if fam and fam in ctx.used_fams:
            continue
        if fam_count.get(famkey, 0) >= 2:
            continue
        up = desc.upper()
        if any(k.upper() in up for k in banned_kws):
            continue
        fam_count[famkey] = fam_count.get(famkey, 0) + 1
        amt = money(lo + (hi - lo) * (R.random() ** 1.8))
        if ctx.fmt == "bofa_checking":
            desc = bank_wrap(desc, date)
        else:
            desc = card_trunc(desc)
        out.append(dict(date=date, desc=desc, amt=amt, cat=cat, typ="Sale", sid=None))
    # refunds on a few noise purchases
    for e in R.sample(out, k=min(len(out), R.randint(1, 4))):
        rd = e["date"] + dt.timedelta(days=R.randint(3, 25))
        if rd <= ctx.end:
            ramt = e["amt"] if R.random() < 0.6 else money(e["amt"] * R.uniform(0.2, 0.9))
            out.append(dict(date=rd, desc=e["desc"] if ctx.fmt != "bofa_checking" else e["desc"].replace("CHECKCARD", "REFUND", 1).replace("PURCHASE", "REFUND", 1), amt=-ramt, cat=e["cat"], typ="Return", sid=None))
    return out


def bank_extras(ctx, banned_kws):
    """Payroll, ATM, checks, misc credits for checking accounts."""
    out = []
    emp = R.choice(EMPLOYERS)
    coid = rdigits(10)
    pid = rdigits(6)
    pay = money(R.uniform(1650, 3900))
    d = ctx.start + dt.timedelta(days=(4 - ctx.start.weekday()) % 7 + R.choice([0, 7]))
    while d <= ctx.end:
        if R.random() < 0.06:
            pay = money(pay * R.uniform(1.01, 1.06))
        amt = pay if R.random() < 0.8 else money(pay + R.uniform(-60, 140))
        out.append(dict(date=d, desc=f"{emp} DES:PAYROLL ID:{pid} INDN:{ctx.indn} CO ID:{coid} PPD", amt=-amt, cat="", typ="Credit", sid=None))
        d += dt.timedelta(days=14)
    span = (ctx.end - ctx.start).days
    for _ in range(R.randint(2, 7)):
        dd = ctx.start + dt.timedelta(days=R.randint(0, span))
        out.append(dict(date=dd, desc=f"BKOFAMERICA ATM {dd.strftime('%m/%d')} #{rdigits(9)} WITHDRWL {ctx.city.upper()} {ctx.st}", amt=float(R.choice([20, 40, 60, 80, 100, 120, 200])), cat="", typ="Sale", sid=None))
    chk = R.randint(1001, 2400)
    for _ in range(R.randint(1, 3)):
        dd = ctx.start + dt.timedelta(days=R.randint(0, span))
        chk += R.randint(1, 4)
        out.append(dict(date=dd, desc=f"Check {chk}", amt=money(R.uniform(35, 650)), cat="", typ="Sale", sid=None))
    for _ in range(R.randint(1, 3)):
        dd = ctx.start + dt.timedelta(days=R.randint(0, span))
        p = ctx.new_person()
        out.append(dict(date=dd, desc=f"Zelle payment from {p} Conf# {ralnum(10, True)}", amt=-float(R.choice([25, 40, 60, 85, 120, 300])), cat="", typ="Credit", sid=None))
    if R.random() < 0.7:
        dd = ctx.start + dt.timedelta(days=R.randint(0, span))
        out.append(dict(date=dd, desc=f"IRS TREAS 310 DES:TAX REF ID:{rdigits(10)} INDN:{ctx.indn} CO ID:3101036151 PPD", amt=-money(R.uniform(200, 2400)), cat="", typ="Credit", sid=None))
    for _ in range(R.randint(1, 2)):
        dd = ctx.start + dt.timedelta(days=R.randint(0, span))
        out.append(dict(date=dd, desc=f"Online Banking transfer to SAV {rdigits(4)} Confirmation# {rdigits(10)}", amt=float(R.choice([250, 500, 750, 1000, 1500])), cat="", typ="Sale", sid=None))
    if R.random() < 0.5:
        dd = ctx.start + dt.timedelta(days=R.randint(0, span))
        out.append(dict(date=dd, desc="Interest Earned", amt=-money(R.uniform(0.05, 3.2)), cat="", typ="Credit", sid=None))
    return out


def card_payments(ctx, events):
    """Monthly card payments roughly equal to last month's purchases."""
    out = []
    y, m = ctx.start.year, ctx.start.month
    for k in range(1, ctx.months + 1):
        py, pm = add_months(ctx.start.year, ctx.start.month, k - 1)
        tot = sum(e["amt"] for e in events if e["date"].year == py and e["date"].month == pm)
        ny, nm = add_months(ctx.start.year, ctx.start.month, k)
        d = clamp_day(ny, nm, R.randint(3, 22)) if k < ctx.months else ctx.end - dt.timedelta(days=R.randint(0, 5))
        if d > ctx.end or tot <= 0:
            continue
        amt = money(tot if R.random() < 0.8 else tot * R.uniform(0.3, 0.9))
        if ctx.fmt == "chase_card":
            desc = R.choice(["Payment Thank You-Mobile", "Payment Thank You - Web", "AUTOMATIC PAYMENT - THANK"])
        else:
            desc = R.choice(["AUTOPAY PAYMENT - THANK YOU", "ONLINE PAYMENT - THANK YOU", "MOBILE PAYMENT - THANK YOU"])
        out.append(dict(date=d, desc=desc, amt=-amt, cat="", typ="Payment", sid=None))
    return out


# ------------------------------------------------------------------ build one file
def build_file(idx, fmt):
    ctx = Ctx(idx, fmt)
    series = []
    plan = (["monthly"] * R.choice([1, 1, 2]) + ["yearly"] * R.choice([1, 1, 2]) +
            ["price_increase"] * R.choice([1, 1, 2]) + ["trial_to_paid"] * R.choice([1, 1, 2]) +
            ["lookalike"] * R.choice([2, 2, 3]))
    for kind in plan:
        if kind == "monthly":
            series.append(build_monthly(ctx))
        elif kind == "yearly":
            series.append(build_yearly(ctx))
        elif kind == "price_increase":
            series.append(build_pi(ctx))
        elif kind == "trial_to_paid":
            series.append(build_trial(ctx))
        else:
            series.append(build_look(ctx, fmt == "bofa_checking"))
    banned = []
    for s in series:
        s["kw"] = s.get("kw") or s["sub"]["kw"]
        banned += s["kw"]
    events = []
    for sid, s in enumerate(series):
        cat = s["sub"]["cat"] if "sub" in s else (s["look"]["cat"] or "Bills & Utilities")
        for d, a in s["events"]:
            events.append(dict(date=d, desc=series_desc(ctx, s, d), amt=a, cat=cat, typ="Sale", sid=sid))
    extras = bank_extras(ctx, banned) if fmt == "bofa_checking" else []
    S = len(events)
    P_est = len(extras) if fmt == "bofa_checking" else ctx.months
    lo = max(88, S + P_est + 25)
    hi = max(lo + 5, min(385, S + P_est + 240))
    total = R.randint(lo, hi)
    events += noise_events(ctx, total - S - P_est, banned)
    events += extras
    if fmt != "bofa_checking":
        events += card_payments(ctx, events)
    else:
        # scale payroll so the account roughly breaks even over the period
        pay = [e for e in events if "DES:PAYROLL" in e["desc"]]
        debits = sum(e["amt"] for e in events if e["amt"] > 0)
        other_cr = -sum(e["amt"] for e in events if e["amt"] < 0 and e not in pay)
        old = -sum(e["amt"] for e in pay)
        want = max(debits * R.uniform(1.0, 1.07) - other_cr, 320 * len(pay))
        f = want / old
        for e in pay:
            e["amt"] = money(e["amt"] * f)
    return ctx, series, events


def fmt_amt(x):
    s = f"{x:.2f}"
    return "0.00" if s == "-0.00" else s


def render(ctx, events):
    """Return (list of csv lines as strings, list of event ids per physical line)."""
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    line_of = {}
    for i, e in enumerate(events):
        e["seq"] = i
    if ctx.fmt == "chase_card":
        w.writerow(["Transaction Date", "Post Date", "Description", "Category", "Type", "Amount", "Memo"])
        rows = sorted(events, key=lambda e: (e["date"], e["seq"]), reverse=True)
        for n, e in enumerate(rows):
            post = e["date"] + dt.timedelta(days=R.choice([0, 1, 1, 1, 2, 2, 3]) if e["typ"] != "Payment" else 0)
            if e["typ"] == "Sale":
                amt, typ, cat = -e["amt"], "Sale", e["cat"]
            elif e["typ"] == "Return":
                amt, typ, cat = -e["amt"], "Return", e["cat"]
            else:
                amt, typ, cat = -e["amt"], "Payment", ""
            memo = ""
            w.writerow([e["date"].strftime("%m/%d/%Y"), post.strftime("%m/%d/%Y"), e["desc"], cat, typ, fmt_amt(amt), memo])
            line_of[e["seq"]] = n + 2
    elif ctx.fmt == "amex":
        w.writerow(["Date", "Description", "Amount"])
        rows = sorted(events, key=lambda e: (e["date"], e["seq"]), reverse=True)
        for n, e in enumerate(rows):
            w.writerow([e["date"].strftime("%m/%d/%Y"), e["desc"], fmt_amt(e["amt"])])
            line_of[e["seq"]] = n + 2
    else:
        rows = sorted(events, key=lambda e: (e["date"], 0 if e["amt"] < 0 else 1, e["seq"]))
        # bank amounts: debit negative, credit positive
        signed = [-e["amt"] for e in rows]
        bal = 0.0
        mn = 0.0
        for s in signed:
            bal += s
            mn = min(mn, bal)
        begin = money(-mn + R.uniform(350, 4200))
        credits = money(sum(s for s in signed if s > 0))
        debits = money(sum(s for s in signed if s < 0))
        end_bal = money(begin + credits + debits)
        sd = ctx.start.strftime("%m/%d/%Y")
        ed = ctx.end.strftime("%m/%d/%Y")
        w.writerow(["Description", "", "Summary Amt."])
        w.writerow([f"Beginning balance as of {sd}", "", f"{begin:,.2f}"])
        w.writerow(["Total credits", "", f"{credits:,.2f}"])
        w.writerow(["Total debits", "", f"{debits:,.2f}"])
        w.writerow([f"Ending balance as of {ed}", "", f"{end_bal:,.2f}"])
        buf.write("\n")
        w.writerow(["Date", "Description", "Amount", "Running Bal."])
        w.writerow([sd, f"Beginning balance as of {sd}", "", f"{begin:,.2f}"])
        bal = begin
        for n, (e, s) in enumerate(zip(rows, signed)):
            bal = money(bal + s)
            w.writerow([e["date"].strftime("%m/%d/%Y"), e["desc"], fmt_amt(s), f"{bal:,.2f}"])
            line_of[e["seq"]] = n + 9
    return buf.getvalue(), line_of


def main():
    truth, meta = {}, {}
    used_sources = {}
    for i in range(N_FILES):
        fmt = FORMATS[i]
        ctx, series, events = build_file(i, fmt)
        text, line_of = render(ctx, events)
        name = f"s{i + 1:02d}_{fmt}.csv"
        with open(os.path.join(HERE, name), "w", newline="") as f:
            f.write(text)
        ser_out, meta_out = [], []
        for sid, s in enumerate(series):
            lines = sorted(line_of[e["seq"]] for e in events if e["sid"] == sid)
            t = dict(s["truth"])
            t["lines"] = lines
            ser_out.append(t)
            meta_out.append(dict(merchant=t["merchant"], kw=s["kw"]))
            src = (s.get("sub") or s.get("look"))
            used_sources.setdefault(src["name"], src)
        truth[name] = dict(format=fmt, series=ser_out)
        meta[name] = dict(series=meta_out, start=ctx.start.isoformat(), end=ctx.end.isoformat(), person="synthetic")
    with open(os.path.join(HERE, "truth.json"), "w") as f:
        json.dump(truth, f, indent=1)
    with open(os.path.join(HERE, "_meta.json"), "w") as f:
        json.dump(meta, f, indent=1)
    with open(os.path.join(HERE, "_used_merchants.json"), "w") as f:
        json.dump({k: dict(card=v.get("card", []) + v.get("ycard", []), ach=v.get("ach", []), bank=v.get("bank", []), src=v.get("src", [])) for k, v in sorted(used_sources.items())}, f, indent=1)
    print("wrote", N_FILES, "files")


if __name__ == "__main__":
    main()
