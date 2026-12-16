"""Generate synthetic bank/card statement CSVs with labelled recurring series.

Run:  python3 gen.py      -> writes s01_*.csv ... and truth.json in this folder.
All people, payees and numbers are invented. Seeded, so output is reproducible.
"""
import calendar
import csv
import io
import json
import os
import random
import re
import string
from datetime import date, timedelta

import merchants as MD

HERE = os.path.dirname(os.path.abspath(__file__))
N_FILES = 34
SEED = 20261213

CITIES = [("PORTLAND", "OR"), ("AUSTIN", "TX"), ("DENVER", "CO"), ("COLUMBUS", "OH"), ("RALEIGH", "NC"),
          ("TUCSON", "AZ"), ("MADISON", "WI"), ("SACRAMENTO", "CA"), ("BOISE", "ID"), ("RICHMOND", "VA"),
          ("OMAHA", "NE"), ("SAVANNAH", "GA"), ("SPOKANE", "WA"), ("ALBANY", "NY"), ("TAMPA", "FL"),
          ("PROVIDENCE", "RI"), ("BURLINGTON", "VT"), ("SAN DIEGO", "CA"), ("CHICAGO", "IL"), ("MESA", "AZ")]
FIRST = ["TAMSIN", "OREN", "BEATRIZ", "CALLUM", "NADIA", "EZRA", "LUCINDA", "MATEO", "INGRID", "DESMOND",
         "PAULINE", "RAFI", "SELMA", "THEO", "ADAEZE", "KASPER", "MIREILLE", "QUINN", "LORCAN", "YASMIN",
         "WREN", "BAPTISTE", "ELODIE", "HOLLIS", "ANIKA", "FENWICK", "ROSALIND", "SORREN", "JUNO", "MAGNUS",
         "ODETTE", "PERRIN", "VALERIA", "ZEKE"]
LAST = ["HALVERSEN", "QUILLAN", "MARCHETTI", "OYELARAN", "BRANNIGAN", "VESELY", "TORRANCE", "DELACROIX",
        "AMSTUTZ", "KORHONEN", "WINTERBOURNE", "PADGETT", "LINDQVIST", "ACHTERBERG", "FAIRWEATHER", "SZABO",
        "MONTALVO", "ROUSSEAU", "TREMAINE", "NAKASHIMA", "OKAFOR", "BALDACCI", "STROMBERG", "IVERSEN",
        "CALLOWAY", "DUNMORE", "HARTIGAN", "ELLSWORTH", "PEMBERTON", "VANTERPOOL", "GRISWALD", "ABERNETHY",
        "LOCKWOOD", "ESPINOSA"]
EMPLOYERS = ["CASCADE LOGISTICS", "BRIGHTWATER HEALTH", "NORTHFIELD SCHOOLS", "SUMMIT ENGINEERING",
             "PELICAN MEDIA GRP", "IRONWOOD CONSTRUCT", "ORCHARD LANE FOODS", "BLUESTEM ANALYTICS",
             "HARBORVIEW MED CTR", "COPPERLEAF INS AGCY", "TRILLIUM SOFTWARE", "MERIDIAN COUNTY"]
FRIENDS = ["Jules", "Marco R", "Tasha", "Benji", "Sofia L", "Kev", "Alana", "Dre", "Nina P", "Omar"]
RESTS = ["PANDA EXPRESS", "SHAKE SHACK", "PHO HOA", "THAI BASIL", "PIZZA PALACE", "SUSHI ZONE", "WINGSTOP",
         "TACO LOCO", "CURRY HOUSE", "BURGER BARN", "NOODLE BAR", "POKE BOWL CO"]
SHOPS = ["WILLOWANDTHREAD", "CLAYMOONSTUDIO", "PRINTSBYMARA", "OAKHOLLOWGOODS", "TINYFOXPRINTS", "BRASSLEAF"]

# one-off noise merchants: (template, category, lo, hi)
NOISE_BRANDS = [
    ("HOME DEPOT #{S4}", "Home", 12, 260), ("LOWE'S #{S4}", "Home", 9, 310), ("BEST BUY 00{S5}", "Shopping", 15, 480),
    ("CVS/PHARMACY #{S5}", "Health & Wellness", 4, 60), ("WALGREENS #{S5}", "Health & Wellness", 3, 55),
    ("IKEA {CITY}", "Home", 25, 420), ("NORDSTROM #{S4}", "Shopping", 30, 260), ("REI #{S}", "Shopping", 20, 340),
    ("MACY'S #{S4}", "Shopping", 18, 190), ("SEPHORA {S4}", "Personal", 15, 140), ("PETCO {S4}", "Shopping", 9, 120),
    ("BARNES & NOBLE #{S4}", "Shopping", 8, 75), ("DELTA AIR 006{N7}", "Travel", 120, 640),
    ("MARRIOTT {CITY}", "Travel", 140, 720), ("AIRBNB * HM{R8}", "Travel", 160, 980), ("HOTELS.COM {N9}", "Travel", 110, 560),
    ("TICKETMASTER", "Entertainment", 45, 320), ("AMC {S4} ONLINE", "Entertainment", 14, 52),
    ("UNITED {N10}", "Travel", 140, 700), ("SOUTHWES {N10}", "Travel", 90, 420), ("ENTERPRISE RENT-A-CAR", "Travel", 80, 390),
    ("OLD NAVY {S4}", "Shopping", 15, 110), ("TJ MAXX #{S4}", "Shopping", 12, 130), ("MARSHALLS #{S4}", "Shopping", 10, 120),
    ("ULTA BEAUTY #{S4}", "Personal", 12, 95), ("DICK'S SPORTING #{S4}", "Shopping", 20, 210), ("STAPLES {S5}", "Shopping", 6, 90),
    ("ACE HARDWARE {S5}", "Home", 6, 80), ("USPS PO {N10}", "Shopping", 4, 38), ("UPS STORE {S4}", "Shopping", 8, 60),
    ("JIFFY LUBE #{S4}", "Auto & Transport", 45, 140), ("DISCOUNT TIRE {S4}", "Auto & Transport", 90, 780),
    ("CITY OF {CITY} DMV", "Auto & Transport", 25, 220), ("QUEST DIAGNOSTICS", "Health & Wellness", 20, 210),
    ("LABCORP {N6}", "Health & Wellness", 15, 180), ("PANERA BREAD #{S6}", "Food & Drink", 9, 38),
    ("OLIVE GARDEN {S4}", "Food & Drink", 28, 110), ("CHEESECAKE FACTORY", "Food & Drink", 35, 160),
    ("CRUMBL {CITY}", "Food & Drink", 6, 30), ("FIVE GUYS {S4}", "Food & Drink", 12, 45), ("IN-N-OUT {CITY}", "Food & Drink", 8, 32),
    ("APPLEBEES {S4}", "Food & Drink", 22, 85), ("SHAKE SHACK {S4}", "Food & Drink", 12, 48), ("MICHAELS STORES {S4}", "Shopping", 8, 95),
    ("JOANN STORES #{S4}", "Shopping", 9, 80), ("HOBBY LOBBY #{S4}", "Shopping", 10, 120), ("BATH & BODY WORKS", "Personal", 10, 70),
    ("GAMESTOP #{S4}", "Entertainment", 15, 80), ("DAVE & BUSTERS #{S}", "Entertainment", 25, 140), ("SPIRIT HALLOWEEN", "Shopping", 15, 90),
    ("BOOT BARN #{S}", "Shopping", 40, 260), ("CRATE & BARREL", "Home", 25, 380), ("WILLIAMS-SONOMA", "Home", 30, 290),
    ("POTTERY BARN", "Home", 40, 450), ("WAYFAIR*{R6}", "Home", 35, 520), ("ZARA USA {S4}", "Shopping", 25, 180),
    ("UNIQLO {CITY}", "Shopping", 20, 150), ("LULULEMON {CITY}", "Shopping", 48, 240), ("NIKE.COM", "Shopping", 40, 210),
    ("KOHL'S #{S4}", "Shopping", 15, 170), ("BIG 5 SPORTING GOODS", "Shopping", 12, 120), ("PARTY CITY {S4}", "Shopping", 8, 75),
    ("BEVMO #{S}", "Food & Drink", 15, 95), ("TOTAL WINE {S4}", "Food & Drink", 18, 150), ("GREAT CLIPS {S4}", "Personal", 18, 35),
    ("SUPERCUTS {S4}", "Personal", 20, 40), ("VALVOLINE {S}", "Auto & Transport", 40, 120), ("AUTOZONE {S4}", "Auto & Transport", 9, 160),
    ("O'REILLY AUTO {S4}", "Auto & Transport", 8, 140), ("HARBOR FREIGHT {S}", "Home", 8, 180), ("BURLINGTON #{S4}", "Shopping", 12, 110),
]
ADJ = ["COPPER", "HARBOR", "SILVER", "MAPLE", "CRESCENT", "JUNIPER", "OAKTOWN", "REDWING", "FOXGLOVE", "BRAMBLE",
       "TIDEWATER", "HIGHLINE", "SAGEBRUSH", "LANTERN", "MOSSY", "GRANITE", "WILLOW", "SUNDIAL", "PRAIRIE", "ORCHID"]
NOUN = ["KETTLE", "ANCHOR", "SPOON", "FERN", "OTTER", "MILL", "HOLLOW", "TABLE", "GATE", "LARK", "BRIDGE", "STONE",
        "COVE", "PINE", "ROOST", "WHEEL", "GARDEN", "PIER", "TRAIL", "FORGE"]
TYPE = [("BAKERY", "Food & Drink", 5, 40), ("TAPROOM", "Food & Drink", 14, 70), ("BISTRO", "Food & Drink", 22, 120),
        ("BOOKSHOP", "Shopping", 9, 60), ("FLORIST", "Shopping", 25, 110), ("HARDWARE", "Home", 6, 90),
        ("BOUTIQUE", "Shopping", 20, 160), ("NOODLE BAR", "Food & Drink", 12, 55), ("PIZZERIA", "Food & Drink", 14, 60),
        ("TOY CO", "Shopping", 10, 85), ("FRAME SHOP", "Shopping", 30, 220), ("BIKE WORKS", "Shopping", 15, 380),
        ("DINER", "Food & Drink", 11, 48), ("GALLERY", "Entertainment", 15, 260), ("CYCLERY", "Shopping", 20, 300),
        ("VET CLINIC", "Health & Wellness", 60, 420), ("DENTAL", "Health & Wellness", 40, 350), ("TAILOR", "Personal", 15, 90),
        ("WINE BAR", "Food & Drink", 25, 110), ("KITCHEN", "Food & Drink", 15, 70)]
PREFIX = ["", "", "", "SQ *", "TST* ", "SP ", "PAYPAL *", "PP*", "APLPAY ", "SQ *"]


def months_add(y, m, k):
    t = y * 12 + (m - 1) + k
    return t // 12, t % 12 + 1


def mkdate(y, m, d):
    return date(y, m, min(d, calendar.monthrange(y, m)[1]))


def money(x):
    v = round(x + 1e-9, 2)
    return 0.0 if abs(v) < 0.005 else v


def fmt_amt(v):
    return "0.00" if abs(v) < 0.005 else f"{v:.2f}"


class FileGen:
    def __init__(self, idx, fmt, rng):
        self.idx, self.fmt, self.r = idx, fmt, rng
        r = rng
        self.span = r.randint(13, 26)
        ey, em = r.choice([(2025, m) for m in range(3, 13)] + [(2026, m) for m in range(1, 12)])
        self.end = mkdate(ey, em, calendar.monthrange(ey, em)[1])
        sy, sm = months_add(ey, em, -self.span + 1)
        self.start = date(sy, sm, 1)
        self.first = FIRST[idx % len(FIRST)]
        self.last = LAST[(idx * 7) % len(LAST)]
        self.indn = f"{self.first} {self.last}"
        self.city = CITIES[r.randrange(len(CITIES))]
        self.rows = []      # dicts: d, amt (negative = money out), desc, cat, sid, typ
        self.series = []    # truth entries (with sid)
        self.used_names = set()
        self.used_groups = set()
        self.keys_used = []

    # ------------------------------------------------------------ helpers
    def rnd(self, kind, n):
        if kind == "R":
            return "".join(self.r.choice(string.ascii_uppercase + string.digits) for _ in range(n))
        if kind == "r":
            return "".join(self.r.choice(string.ascii_lowercase + string.digits) for _ in range(n))
        return "".join(self.r.choice(string.digits) for _ in range(n))

    def fill(self, t, fixed=None, d=None):
        fixed = fixed or {}

        def rep(mo):
            tok = mo.group(1)
            if tok in fixed:
                return fixed[tok]
            if tok == "INDN":
                return self.indn
            if tok == "CITY":
                return f"{self.city[0]} {self.city[1]}"
            if tok == "MMDD":
                return (d - timedelta(days=self.r.randint(0, 2))).strftime("%m%d")
            if tok == "DOW":
                return d.strftime("%a").upper()
            if tok == "HR":
                return f"{self.r.randint(1, 12)}{self.r.choice(['AM', 'PM'])}"
            if tok == "REST":
                return self.r.choice(RESTS)
            if tok == "SHOP":
                return self.r.choice(SHOPS)
            if tok == "FRIEND":
                return self.r.choice(FRIENDS)
            if tok == "S":
                return self.rnd("N", self.r.randint(3, 4))
            mo2 = re.fullmatch(r"([RNrS])(\d+)", tok)
            if mo2:
                k, n = mo2.group(1), int(mo2.group(2))
                return self.rnd("N" if k == "S" else k, n)
            if tok == "CO":
                return self.rnd("N", 10)
            raise KeyError(tok)
        return re.sub(r"\{([A-Za-z0-9]+)\}", rep, t)

    def fixed_tokens(self):
        f = {"S": self.rnd("N", self.r.randint(3, 4))}
        for n in (4, 5, 6, 7, 11):
            f[f"S{n}"] = self.rnd("N", n)
        f["CO"] = self.rnd("N", 10)
        return f

    def style(self, desc, sub=False):
        r = self.r
        if self.fmt == "amex" and r.random() < 0.35:
            parts = desc.rsplit(" ", 2)
            if len(parts) == 3:
                desc = parts[0] + " " * r.randint(2, 8) + parts[1] + " " * r.randint(2, 6) + parts[2]
        return desc

    def truncate(self, desc, keys):
        if self.fmt in ("chase_card", "amex") and len(desc) > 24 and self.r.random() < 0.18:
            cut = desc[: self.r.randint(22, 30)].rstrip()
            if any(k in cut.upper() for k in keys):
                return cut
        return desc

    def bank_wrap(self, desc, d, sub=False):
        r = self.r
        mmdd = (d - timedelta(days=r.randint(0, 2))).strftime("%m%d")
        head = r.choices(["CHECKCARD", "PURCHASE"], [0.85, 0.15])[0]
        s = f"{head} {mmdd} {desc}"
        if r.random() < 0.35:
            s += " " + self.rnd("N", 23)
        if sub and r.random() < 0.12:
            s += " RECURRING CKCD"
        return s

    def add(self, d, amt, desc, cat, sid=None, typ=None):
        if typ is None:
            typ = "sale" if amt < 0 else "credit"
        self.rows.append(dict(d=d, amt=money(amt), desc=desc, cat=cat, sid=sid, typ=typ))

    # ------------------------------------------------------------ dates
    def monthly_dates(self, n_min):
        """Consecutive monthly dates inside the file window, length >= n_min."""
        r = self.r
        total = self.span
        n = r.randint(n_min, total) if r.random() < 0.35 else total
        n = max(n_min, min(n, total))
        start_off = r.randint(0, total - n)
        anchor = r.randint(1, 28)
        out = []
        for k in range(n):
            y, m = months_add(self.start.year, self.start.month, start_off + k)
            dd = anchor
            if r.random() < 0.25:
                dd += r.choice([-1, 1, 2])
            dd = max(1, dd)
            dt = mkdate(y, m, dd)
            if self.start <= dt <= self.end:
                out.append(dt)
        return out

    # ------------------------------------------------------------ series pickers
    def pick(self, pool, need):
        cands = [m for m in pool if need(m) and m.name not in self.used_names and m.grp not in self.used_groups]
        m = self.r.choice(cands)
        self.used_names.add(m.name)
        self.used_groups.add(m.grp)
        self.keys_used.append(m.keys)
        return m

    def sub_desc_fn(self, m):
        """Return a function date->descriptor for this subscription series."""
        r = self.r
        fixed = {}
        if self.fmt == "bofa_checking":
            if m.ach:
                tmpl = m.ach[0]
                fixed = {"N10": self.rnd("N", 10), "N8": self.rnd("N", 8)}
                return lambda d: self.fill(tmpl, fixed, d)
            if r.random() < 0.3:
                pp = m.pp or m.keys[0]
                return lambda d: f"PAYPAL DES:INST XFER ID:{pp} INDN:{self.indn} CO ID:PAYPALSI77 WEB"
        weights = [0.68] + [0.32 / (len(m.card) - 1)] * (len(m.card) - 1)

        def fn(d):
            t = r.choices(m.card, weights)[0]
            s = self.fill(t, fixed, d)
            if self.fmt == "bofa_checking":
                return self.bank_wrap(s, d, sub=True)
            return self.style(self.truncate(s, m.keys))
        return fn

    def add_series(self, kind, m, dates, prices, extra):
        sid = len(self.series)
        fn = self.sub_desc_fn(m)
        for d, p in zip(dates, prices):
            self.add(d, -p, fn(d), m.cat, sid, typ="sale")
        e = dict(kind=kind, merchant=m.name, cadence="yearly" if kind == "yearly" else "monthly",
                 current_price=money(prices[-1]))
        e.update(extra)
        e["sid"] = sid
        self.series.append(e)

    def gen_monthly(self):
        m = self.pick(MD.SUBS, lambda m: m.m)
        p = self.r.choice(m.m)
        dates = self.monthly_dates(3)
        prices = [p] * len(dates)
        if p > 8 and self.r.random() < 0.18:   # tax-like drift of a few cents
            prices = [money(p + self.r.choice([0, 0, 0.01, 0.02, -0.01])) for _ in dates]
        self.add_series("monthly", m, dates, prices, {})

    def gen_yearly(self):
        m = self.pick(MD.SUBS + MD.YEARLY_ONLY, lambda m: m.y)
        p = self.r.choice(m.y)
        r = self.r
        # first charge within the first (span-12) months, then +12 months each
        last_first = (self.end - timedelta(days=372))
        span_days = (last_first - self.start).days
        d0 = self.start + timedelta(days=r.randint(0, max(0, span_days)))
        dates = [d0]
        while True:
            nd = mkdate(dates[-1].year + 1, d0.month, d0.day) + timedelta(days=r.choice([0, 0, 0, 1, -1, 2]))
            if nd > self.end:
                break
            dates.append(nd)
        assert len(dates) >= 2
        self.add_series("yearly", m, dates, [p] * len(dates), {})

    def gen_price_increase(self):
        r = self.r
        m = self.pick(MD.SUBS, lambda m: m.m and max(m.m) >= 4)
        old = r.choice([x for x in m.m if x >= 4])
        f = r.uniform(1.07, 1.5)
        new = money(int(old * f) + (old - int(old)))
        if new / old < 1.05 or new / old > 1.6:
            new = money(old * 1.2)
        dates = self.monthly_dates(4)
        n = len(dates)
        n_old = r.randint(2, n - 1) if r.random() < 0.3 else r.randint(max(2, n // 3), max(2, n - 2))
        n_old = min(n_old, n - 1)
        prices = [old] * n_old + [new] * (n - n_old)
        self.add_series("price_increase", m, dates, prices, {"old_price": old})

    def gen_trial(self):
        r = self.r
        m = self.pick(MD.SUBS, lambda m: m.m and max(m.m) >= 5)
        full = r.choice([x for x in m.m if x >= 5])
        opts = [0.00, 0.99, 1.00, 1.99, money(int(full * r.uniform(0.2, 0.42)) + 0.99)]
        trial = r.choice(opts)
        if not (trial <= 1.99 or trial < full / 2):
            trial = 0.99
        k = r.choice([1, 1, 2, 3])
        dates = self.monthly_dates(k + 2)
        prices = [trial] * k + [full] * (len(dates) - k)
        self.add_series("trial_to_paid", m, dates, prices, {"trial_price": trial})

    # ------------------------------------------------------------ lookalikes
    def gen_lookalike(self, typ):
        r = self.r
        bank = typ in MD.LOOK_BANK
        table = MD.LOOK_BANK[typ] if bank else MD.LOOK_CARD[typ]
        cands = [x for x in table if x[0] not in self.used_names and (bank or (x[4] or x[0]) not in self.used_groups)]
        if not cands:
            return False
        ent = r.choice(cands)
        name, keys, tmpls = ent[0], [k.upper() for k in ent[1]], ent[2]
        cat = "Bills & Utilities" if bank else ent[3]
        self.used_names.add(name)
        if not bank:
            self.used_groups.add(ent[4] or name)
        self.keys_used.append(keys)
        fixed = self.fixed_tokens()
        fixed["N10"] = self.rnd("N", 10)
        sid = len(self.series)
        pts = self.look_points(typ)
        w = [0.7] + [0.3 / (len(tmpls) - 1)] * (len(tmpls) - 1) if len(tmpls) > 1 else [1]
        for d, a in pts:
            t = r.choices(tmpls, w)[0]
            if bank:
                fx = dict(fixed)
                fx.pop("N10") if "Zelle" in t else None
                desc = self.fill(t, fx, d)
            else:
                desc = self.fill(t, fixed, d)
                desc = self.bank_wrap(desc, d) if self.fmt == "bofa_checking" else self.style(self.truncate(desc, keys))
            self.add(d, -a, desc, cat, sid, typ="sale")
        self.series.append(dict(kind="lookalike", merchant=name, sid=sid))
        return True

    def window(self, months_lo, months_hi):
        r = self.r
        length = r.randint(months_lo * 30, months_hi * 30)
        total = (self.end - self.start).days
        length = min(length, total)
        s = self.start + timedelta(days=r.randint(0, total - length))
        return s, s + timedelta(days=length)

    def look_points(self, typ):
        r = self.r
        pts = []
        if typ == "grocery":
            s, e = self.window(2, 8)
            d = s
            while d <= e:
                if r.random() > 0.15:
                    pts.append((d + timedelta(days=r.randint(-1, 1)), money(r.uniform(24, 210))))
                d += timedelta(days=7)
        elif typ == "coffee":
            s, e = self.window(2, 6)
            menu = [money(r.uniform(3.5, 7.5)) for _ in range(3)] + [money(r.uniform(8, 16))]
            d = s
            while d <= e:
                if r.random() < 0.32:
                    pts.append((d, r.choices(menu, [4, 3, 2, 1])[0]))
                d += timedelta(days=1)
        elif typ == "gas":
            s, e = self.window(3, 10)
            d = s
            while d <= e:
                pts.append((d, money(r.uniform(28, 86))))
                d += timedelta(days=r.randint(7, 17))
        elif typ in ("rideshare", "marketplace", "restaurant"):
            n = r.randint(4, 14)
            lo, hi = {"rideshare": (7.5, 48), "marketplace": (6, 185), "restaurant": (11, 78)}[typ]
            total = (self.end - self.start).days
            for _ in range(n):
                pts.append((self.start + timedelta(days=r.randint(0, total)), money(r.uniform(lo, hi))))
        elif typ == "transit":
            base = r.choice([20.00, 25.00, 40.00, 50.00])
            s, e = self.window(4, 14)
            d = s
            while d <= e:
                pts.append((d, base if r.random() < 0.8 else money(r.choice([10.00, 15.00, 30.00]) + 0)))
                d += timedelta(days=r.randint(6, 45))
        elif typ in ("utility", "utility_ach"):
            base = r.uniform(55, 230)
            day = r.randint(3, 26)
            for k in range(self.span):
                y, m = months_add(self.start.year, self.start.month, k)
                dt = mkdate(y, m, day + r.randint(-2, 2))
                season = 1 + 0.35 * (1 if m in (12, 1, 2, 7, 8) else (-0.6 if m in (4, 5, 10) else 0))
                pts.append((dt, money(base * season * r.uniform(0.85, 1.15))))
        elif typ in ("rent", "mortgage", "loan", "cardpay"):
            amt = {"rent": r.choice([1250.00, 1475.00, 1690.00, 1850.00, 2100.00, 2395.00, 2750.00, 3150.00]),
                   "mortgage": money(r.uniform(1400, 3800)),
                   "loan": money(r.uniform(160, 640)),
                   "cardpay": 0}[typ]
            day = 1 if typ == "rent" else r.randint(2, 27)
            bump_at = r.randint(4, self.span - 2) if (typ == "rent" and r.random() < 0.35 and self.span > 8) else None
            for k in range(self.span):
                y, m = months_add(self.start.year, self.start.month, k)
                dt = mkdate(y, m, day) + timedelta(days=r.choice([0, 0, 0, -1, 1, 2]) if typ != "rent" else r.choice([0, 0, -1, -2, 1]))
                if dt < self.start or dt > self.end:
                    continue
                a = amt
                if typ == "cardpay":
                    a = money(r.uniform(280, 3400))
                if bump_at is not None and k >= bump_at:
                    a = money(amt + r.choice([50, 75, 100, 125]))
                pts.append((dt, a))
        elif typ == "childcare":
            amt = money(r.choice([450.00, 525.00, 600.00, 680.00]))
            d = self.start + timedelta(days=r.randint(0, 13))
            biweekly = r.random() < 0.6
            if not biweekly:
                amt = money(amt * 2.1)
            while d <= self.end:
                if not (d.month in (7,) and r.random() < 0.5):
                    pts.append((d, amt))
                d += timedelta(days=14) if biweekly else timedelta(days=r.randint(28, 31))
        elif typ == "p2p":
            n = r.randint(5, 22)
            total = (self.end - self.start).days
            for _ in range(n):
                pts.append((self.start + timedelta(days=r.randint(0, total)),
                            money(r.choice([r.uniform(8, 60), r.uniform(20, 160), r.uniform(100, 450)]))))
        pts = [(d, a) for d, a in pts if self.start <= d <= self.end]
        if len(pts) < 3:
            total = (self.end - self.start).days
            while len(pts) < 3:
                pts.append((self.start + timedelta(days=r.randint(0, total)), money(r.uniform(15, 90))))
        return pts

    # ------------------------------------------------------------ noise
    def noise_merchants(self):
        """Yield (desc, cat, lo, hi) one-off merchants, each name used at most twice."""
        r = self.r
        pool = []
        for t, c, lo, hi in NOISE_BRANDS:
            pool.append((self.fill(t, self.fixed_tokens()), c, lo, hi))
        for _ in range(260):
            ty = r.choice(TYPE)
            name = f"{r.choice(ADJ)} {r.choice(NOUN)} {ty[0]}"
            pre = r.choice(PREFIX)
            if ty[1] == "Health & Wellness":
                pre = ""
            elif pre == "TST* " and ty[1] != "Food & Drink":
                pre = "SQ *"
            desc = f"{pre}{name}"
            if r.random() < 0.5:
                desc += " %s %s" % (self.city if r.random() < 0.6 else r.choice(CITIES))
            pool.append((desc, ty[1], ty[2], ty[3]))
        r.shuffle(pool)
        allkeys = [k for ks in self.keys_used for k in ks]
        seen = set()
        out = []
        for p in pool:
            nm = " ".join(re.sub(r"[^A-Z ]", " ", re.sub(r"^(SQ \*|TST\* |SP |PAYPAL \*|PP\*|APLPAY )", "", p[0].upper())).split()[:2])
            if nm in seen or any(k in p[0].upper() for k in allkeys):
                continue
            seen.add(nm)
            out.append(p)
        return out

    def add_noise(self, n_target):
        r = self.r
        total = (self.end - self.start).days
        pool = self.noise_merchants()
        uses = {}
        i = 0
        added = 0
        while added < n_target and i < len(pool) * 2:
            p = pool[i % len(pool)]
            i += 1
            if uses.get(p[0], 0) >= (1 if r.random() < 0.7 else 2):
                continue
            uses[p[0]] = uses.get(p[0], 0) + 1
            d = self.start + timedelta(days=r.randint(0, total))
            a = money(r.uniform(p[2], p[3]))
            desc = p[0]
            if self.fmt == "bofa_checking":
                desc = self.bank_wrap(desc, d)
            else:
                desc = self.style(desc)
            self.add(d, -a, desc, p[1])
            added += 1
            # occasional refund of the same purchase
            if self.fmt != "bofa_checking" and r.random() < 0.03 and uses[p[0]] == 1:
                uses[p[0]] = 2
                rd = d + timedelta(days=r.randint(3, 20))
                if rd <= self.end:
                    self.add(rd, a if r.random() < 0.6 else money(a * r.uniform(0.2, 0.9)), desc, p[1], typ="return")
                    added += 1
        return added

    def add_card_payments(self):
        r = self.r
        day = r.randint(3, 25)
        for k in range(self.span):
            y, m = months_add(self.start.year, self.start.month, k)
            dt = mkdate(y, m, day)
            if not (self.start <= dt <= self.end):
                continue
            spent = -sum(x["amt"] for x in self.rows if x["typ"] == "sale" and (dt - timedelta(days=31)) <= x["d"] < dt)
            amt = money(max(25.0, spent * r.uniform(0.85, 1.05)))
            if self.fmt == "chase_card":
                desc = r.choice(["AUTOMATIC PAYMENT - THANK", "Payment Thank You-Mobile", "Payment Thank You - Web"])
            else:
                desc = r.choice(["AUTOPAY PAYMENT RECEIVED - THANK YOU", "ONLINE PAYMENT - THANK YOU", "MOBILE PAYMENT - THANK YOU"])
            self.add(dt, amt, desc, "", typ="payment")

    def add_checking_income(self):
        r = self.r
        debits = -sum(x["amt"] for x in self.rows if x["amt"] < 0)
        emp = r.choice(EMPLOYERS)
        co, pid = self.rnd("N", 10), self.rnd("N", 9)
        d = self.start + timedelta(days=r.randint(2, 13))
        paydays = []
        while d <= self.end:
            paydays.append(d)
            d += timedelta(days=14)
        per = money(debits / max(1, len(paydays)) * r.uniform(1.03, 1.12))
        for d in paydays:
            self.add(d, money(per * r.uniform(0.97, 1.03)),
                     f"{emp} DES:PAYROLL ID:{pid} INDN:{self.indn} CO ID:{co} PPD", "Income")
        # a few one-off credits and ATM
        total = (self.end - self.start).days
        for _ in range(r.randint(1, 3)):
            dd = self.start + timedelta(days=r.randint(0, total))
            self.add(dd, money(r.uniform(40, 900)), "BKOFAMERICA MOBILE " + dd.strftime("%m/%d") + f" {self.rnd('N', 10)} DEPOSIT", "Income")
        if r.random() < 0.6:
            dd = self.start + timedelta(days=r.randint(0, total))
            self.add(dd, money(r.uniform(150, 2400)), f"IRS TREAS 310 DES:TAX REF ID:{self.rnd('N', 15)} INDN:{self.indn} CO ID:3101036151 PPD", "Income")
        for _ in range(r.randint(0, 2)):
            dd = self.start + timedelta(days=r.randint(0, total))
            self.add(dd, -float(r.choice([40, 60, 100, 200, 300])),
                     f"BKOFAMERICA ATM {dd.strftime('%m/%d')} #{self.rnd('N', 9)} WITHDRWL {self.city[0]} {self.city[1]}", "Cash")

    def fix_balance(self, begin):
        """Insert savings transfers so the running balance stays positive."""
        r = self.r
        self.rows.sort(key=lambda x: (x["d"], 0 if x["amt"] > 0 else 1))
        bal = begin
        out = []
        for x in self.rows:
            if bal + x["amt"] < 50:
                t = money(r.choice([500, 1000, 1500, 2000, 2500, 3000]) + max(0, -(bal + x["amt"])) // 500 * 500)
                out.append(dict(d=x["d"], amt=t, desc=f"Online Banking transfer from SAV {self.sav} Confirmation# {self.rnd('N', 10)}",
                                cat="Transfer", sid=None, typ="credit"))
                bal += t
            out.append(x)
            bal += x["amt"]
        self.rows = out

    # ------------------------------------------------------------ build
    def build(self):
        r = self.r
        counts = dict(monthly=r.randint(2, 4), yearly=r.randint(1, 2), price_increase=r.randint(1, 2),
                      trial_to_paid=r.randint(1, 2))
        for _ in range(counts["monthly"]):
            self.gen_monthly()
        for _ in range(counts["yearly"]):
            self.gen_yearly()
        for _ in range(counts["price_increase"]):
            self.gen_price_increase()
        for _ in range(counts["trial_to_paid"]):
            self.gen_trial()
        if self.fmt == "bofa_checking":
            types = r.sample(["rent", "mortgage", "loan", "childcare", "p2p", "cardpay", "utility_ach"], r.randint(2, 3))
            if "rent" in types and "mortgage" in types:
                types.remove("mortgage")
            types += r.sample(["grocery", "coffee", "gas", "transit", "restaurant", "marketplace"], r.randint(1, 2))
        else:
            types = r.sample(list(MD.LOOK_CARD.keys()), r.randint(2, 4))
        for t in types:
            self.gen_lookalike(t)
        hdr = 8 if self.fmt == "bofa_checking" else 1
        series_rows = len(self.rows)
        lo = max(80 - hdr + 15, series_rows + 25)
        hi = 385 - hdr - (self.span + 10 if self.fmt != "bofa_checking" else self.span * 3 + 12)
        if lo > hi:
            return False
        target = r.randint(lo, hi)
        self.add_noise(target - series_rows)
        if self.fmt == "bofa_checking":
            self.sav = self.rnd("N", 4)
            self.add_checking_income()
            self.begin = money(r.uniform(800, 6500))
            self.fix_balance(self.begin)
        else:
            self.add_card_payments()
        return True

    # ------------------------------------------------------------ write
    def render(self):
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        line_of = {}
        if self.fmt == "chase_card":
            for x in self.rows:
                x["pd"] = x["d"] + timedelta(days=self.r.choice([0, 1, 1, 1, 2, 2, 3]))
            rows = sorted(self.rows, key=lambda x: (x["d"], x["pd"], x["desc"]), reverse=True)
            w.writerow(["Transaction Date", "Post Date", "Description", "Category", "Type", "Amount", "Memo"])
            for i, x in enumerate(rows):
                typ = {"sale": "Sale", "payment": "Payment", "return": "Return"}[x["typ"]]
                cat = x["cat"] if x["typ"] != "payment" else ""
                w.writerow([x["d"].strftime("%m/%d/%Y"), x["pd"].strftime("%m/%d/%Y"), x["desc"], cat, typ,
                            fmt_amt(x['amt']), ""])
                line_of[id(x)] = i + 2
        elif self.fmt == "amex":
            rows = sorted(self.rows, key=lambda x: (x["d"], x["desc"]), reverse=True)
            w.writerow(["Date", "Description", "Amount"])
            for i, x in enumerate(rows):
                w.writerow([x["d"].strftime("%m/%d/%Y"), x["desc"], fmt_amt(-x['amt'])])
                line_of[id(x)] = i + 2
        else:
            rows = self.rows  # already sorted oldest first by fix_balance
            cr = sum(x["amt"] for x in rows if x["amt"] > 0)
            db = sum(x["amt"] for x in rows if x["amt"] < 0)
            endb = money(self.begin + cr + db)
            c = lambda v: f"{v:,.2f}"
            s0 = self.start.strftime("%m/%d/%Y")
            w.writerow(["Description", "", "Summary Amt."])
            w.writerow([f"Beginning balance as of {s0}", "", c(self.begin)])
            w.writerow(["Total credits", "", c(cr)])
            w.writerow(["Total debits", "", c(db)])
            w.writerow([f"Ending balance as of {self.end.strftime('%m/%d/%Y')}", "", c(endb)])
            buf.write("\n")
            w.writerow(["Date", "Description", "Amount", "Running Bal."])
            w.writerow([s0, f"Beginning balance as of {s0}", "", c(self.begin)])
            bal = self.begin
            for i, x in enumerate(rows):
                bal = money(bal + x["amt"])
                w.writerow([x["d"].strftime("%m/%d/%Y"), x["desc"], fmt_amt(x['amt']), c(bal)])
                line_of[id(x)] = i + 9
        by_sid = {}
        for x in self.rows:
            if x["sid"] is not None:
                by_sid.setdefault(x["sid"], []).append(line_of[id(x)])
        series = []
        for e in self.series:
            e = dict(e)
            sid = e.pop("sid")
            e["lines"] = sorted(by_sid[sid])
            series.append(e)
        return buf.getvalue(), series


def main():
    master = random.Random(SEED)
    fmts = (["chase_card"] * 12 + ["amex"] * 11 + ["bofa_checking"] * 11)
    master.shuffle(fmts)
    truth = {}
    for i in range(N_FILES):
        fmt = fmts[i]
        attempt = 0
        while True:
            g = FileGen(i, fmt, random.Random(SEED * 100 + i * 17 + attempt))
            if g.build():
                break
            attempt += 1
        text, series = g.render()
        fname = f"s{i + 1:02d}_{fmt}.csv"
        with open(os.path.join(HERE, fname), "w", newline="") as f:
            f.write(text)
        truth[fname] = {"format": fmt, "series": series}
    with open(os.path.join(HERE, "truth.json"), "w") as f:
        json.dump(truth, f, indent=1)
    print("wrote", len(truth), "files")


if __name__ == "__main__":
    main()
