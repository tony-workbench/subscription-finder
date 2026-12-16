"""Write synthetic statements in real bank export layouts, with the answers, for the dev set and the samples.

    python scripts/make_statements.py OUT_DIR COUNT SEED

Every transaction is made up. Descriptions copy the shape of real descriptors
(see docs/formats.md for where each came from). truth.json lists, per file, each
planted series with the 1-based lines of its rows, like the blind set.
"""
import csv
import io
import json
import os
import random
import sys
from datetime import date, timedelta

# (merchant, descriptor templates, price, category). {n} = digits, {c} = a reference code.
MONTHLY = [
    ("Netflix", ["NETFLIX.COM", "NETFLIX.COM 866-579-7172 CA", "Netflix.com Los Gatos CA"], 15.49),
    ("Spotify", ["Spotify USA", "SPOTIFY USA 877-778-1161 NY", "Spotify P{c} New York NY"], 11.99),
    ("Hulu", ["HLU*Hulu {n}-U HULU.COM/BILLCA", "HULU 877-8244858 CA"], 7.99),
    ("Disney+", ["DISNEY PLUS 888-905-7888 CA", "DisneyPLUS {c} Burbank CA"], 13.99),
    ("YouTube Premium", ["GOOGLE *YouTubePremium g.co/helppay#CA", "GOOGLE *YouTube Premium"], 13.99),
    ("Planet Fitness", ["PLANET FITNESS {n}", "PLANET FIT CLUB FEES"], 24.99),
    ("Adobe Creative Cloud", ["ADOBE *CREATIVE CLD 408-536-6000 CA", "ADOBE  *CREATIVE CLD ADOBE.LY/ENUS"], 22.99),
    ("Dropbox", ["DROPBOX*{c} DROPBOX.COM CA", "Dropbox {c}"], 11.99),
    ("New York Times", ["NYTIMES*NYTIMES SUBSCR NY", "NYT*NYTimes {c} 800-698-4637"], 4.25),
    ("Microsoft 365", ["MICROSOFT*MICROSOFT 365 P MSBILL.INFO WA", "MSFT * E0{n} MSBILL.INFO WA"], 9.99),
    ("Peacock", ["PEACOCK {c} NEW YORK NY", "PEACOCKTV.COM"], 7.99),
    ("Audible", ["Audible*{c} Amzn.com/bill NJ", "AUDIBLE*{c}"], 14.95),
    ("Paramount+", ["PARAMOUNT+ 888-274-5343 CA", "CBS INTERACTIVE PARAMNT+"], 11.99),
    ("SiriusXM", ["SIRIUS XM RADIO INC 888-635-5144 NY", "SIRIUSXM*{c}"], 10.99),
    ("ChatGPT", ["OPENAI *CHATGPT SUBSCR OPENAI.COM CA", "OPENAI *CHATGPT"], 20.00),
    ("Max", ["MAX.COM 855-442-6629 NY", "HBO MAX {c}"], 16.99),
    ("iCloud", ["APPLE.COM/BILL 866-712-7753 CA", "APPLE.COM/BILL"], 2.99),
    ("DashPass", ["DD *DOORDASH DASHPASS SAN FRANCISCO CA", "DOORDASH DASHPASS"], 9.99),
    ("Patreon", ["Patreon* Membership Internet", "PATREON* MEMBERSHIP {n}"], 5.00),
    ("Crunchyroll", ["CRUNCHYROLL *MEMBERSHI SAN FRANCISCO CA", "Crunchyroll {c}"], 7.99),
]
YEARLY = [
    ("Amazon Prime", ["Amazon Prime*{c} Amzn.com/bill WA", "AMAZON PRIME*{c}"], 139.00),
    ("Costco Membership", ["COSTCO *ANNUAL RENEWAL 800-774-2678 WA", "COSTCO MEMBERSHIP RENEWAL"], 65.00),
    ("Norton", ["NORTON *AP{n} NORTON.COM AZ", "NORTONLIFELOCK {n}"], 99.99),
    ("GoDaddy", ["DNH*GODADDY.COM 480-505-8855 AZ", "GODADDY.COM {n}"], 21.99),
    ("1Password", ["1PASSWORD 1PASSWORD.COM ON", "AgileBits 1Password"], 35.88),
    ("Duolingo", ["DUOLINGO {c} PITTSBURGH PA", "Duolingo Inc"], 83.99),
    ("McAfee", ["MCAFEE.COM 866-622-3911", "MCAFEE *{c}"], 119.99),
    ("Namecheap", ["NAMECHEAP.COM {n} AZ", "NAMECHEAP*{c}"], 15.98),
    ("Walmart+", ["WALMART+ ANNUAL MEMBERSHIP", "Walmart+ {c}"], 98.00),
]
LOOKALIKE = [  # (merchant, templates, low, high, pattern)
    ("Trader Joe's", ["TRADER JOE S #{n} OAKLAND CA", "TRADER JOE'S #{n}"], 38, 140, "weekly"),
    ("Whole Foods", ["WHOLEFDS {c} {n} SEATTLE WA", "WHOLE FOODS MARKET #{n}"], 25, 160, "weekly"),
    ("Safeway", ["SAFEWAY #{n} DENVER CO", "SAFEWAY {n}"], 30, 120, "weekly"),
    ("Starbucks", ["STARBUCKS STORE {n} SEATTLE WA", "SQ *STARBUCKS {n}"], 4.25, 6.95, "often"),
    ("Blue Bottle Coffee", ["SQ *BLUEBOTTLE {n} OAKLAND CA", "BLUE BOTTLE COFFEE {n}"], 5.0, 9.5, "often"),
    ("Shell", ["SHELL OIL {n} AUSTIN TX", "SHELL SERVICE STATION {n}"], 28, 72, "often"),
    ("Uber Rides", ["UBER *TRIP HELP.UBER.COM CA", "UBER   *TRIP {c}"], 9, 48, "often"),
    ("Amazon Marketplace", ["AMZN Mktp US*{c} Amzn.com/bill WA", "Amazon.com*{c}"], 12, 90, "often"),
    ("Rent", ["AVALON COMMUNITIES DES:RENT PMT ID:{n}", "ZELLE TRANSFER TO GREENLEAF PROPERTY MGMT"], 1850, 1850, "monthly_fixed"),
    ("Car loan", ["TOYOTA FINANCIAL DES:AUTO PAY ID:{n}", "TOYOTA MOTOR CREDIT PAYMENT"], 389.12, 389.12, "monthly_fixed"),
    ("Student loan", ["NELNET DES:LOAN PMT ID:{n}", "DEPT EDUCATION STUDENT LN"], 212.45, 212.45, "monthly_fixed"),
    ("Venmo to roommate", ["VENMO *JORDAN PAYMENT {n}", "VENMO PAYMENT {n}"], 600, 600, "monthly_fixed"),
]
NOISE = ["TARGET {n}", "CVS/PHARMACY #{n}", "CHIPOTLE {n}", "HOME DEPOT #{n}", "SWEETGREEN {c}",
         "TST* LUCKY NOODLE {n}", "PAYPAL *EBAY {c}", "BEST BUY {n}", "WALGREENS #{n}", "IKEA {n}",
         "DELTA AIR {n}", "MARRIOTT {n}", "SQ *FARMERS MKT", "REI #{n}", "APLPAY TRADER VIC'S"]
FORMATS = ("chase_card", "amex", "bofa_checking")


def fill(r, t):
    t = t.replace("{n}", str(r.randint(1000, 99999)))
    return t.replace("{c}", "".join(r.choice("ABCDEFGHJKLMNPQRSTUVWXYZ0123456789") for _ in range(5)))


def add_months(d, k):
    m = d.month - 1 + k
    y, m = d.year + m // 12, m % 12 + 1
    return date(y, m, min(d.day, 28))


def statement(r, fmt):
    months = r.randint(13, 24)
    start = date(r.choice([2023, 2024]), r.randint(1, 12), 1)
    end = add_months(start, months)
    tx, series = [], []

    def put(day, text, amount, sid=None):
        tx.append({"day": day, "text": text, "amount": round(amount, 2), "sid": sid})

    def plan(merchant, temps, price, kind, cad="monthly"):
        sid = len(series)
        s = {"kind": kind, "merchant": merchant, "cadence": cad}
        bill = r.randint(1, 27)
        first = add_months(date(start.year, start.month, min(bill, 28)), r.randint(0, 2))
        step = 12 if cad == "yearly" else 1
        n = 0
        d = first
        trial_n = r.randint(1, 3)
        trial = r.choice([0.0, 0.99, 1.0, 1.99, round(price * 0.3, 2)])
        bump_at = r.randint(2, 6)
        new = round(price * r.uniform(1.08, 1.45), 2)
        while d < end:
            p = price
            if kind == "trial_to_paid" and n < trial_n:
                p = trial
            if kind == "price_increase" and n >= bump_at:
                p = new
            drift = r.choice([0, 0, 0, 0.01, -0.01]) if p > 0 else 0
            put(d + timedelta(days=r.choice([0, 0, 1, -1, 2])), fill(r, r.choice(temps)), p + drift, sid)
            n += 1
            d = add_months(first, n * step).replace(day=min(bill, 28))
        if kind == "price_increase" and n <= bump_at:
            return
        s["current_price"] = round(tx[-1]["amount"], 2)
        if kind == "trial_to_paid":
            s["trial_price"] = trial
        if kind == "price_increase":
            s["old_price"] = price
        series.append(s)

    picks = r.sample(MONTHLY, 8)
    for m, t, p in picks[:3]:
        plan(m, t, p, "monthly")
    plan(*picks[3], "price_increase")
    plan(*picks[4], "price_increase")
    plan(*picks[5], "trial_to_paid")
    plan(*picks[6], "trial_to_paid")
    for m, t, p in r.sample(YEARLY, 2):
        if months >= 13:
            plan(m, t, p, "yearly", "yearly")
    looks = [x for x in LOOKALIKE if fmt == "bofa_checking" or x[4] != "monthly_fixed"]
    for m, temps, lo, hi, pat in r.sample(looks, 4):
        sid = len(series)
        series.append({"kind": "lookalike", "merchant": m})
        d = start + timedelta(days=r.randint(0, 6))
        while d < end:
            put(d, fill(r, r.choice(temps)), r.uniform(lo, hi))
            tx[-1]["sid"] = sid
            if pat == "weekly":
                d += timedelta(days=7)
            elif pat == "monthly_fixed":
                d = add_months(d, 1)
            else:
                d += timedelta(days=r.randint(2, 12))
    d = start
    while d < end:
        d += timedelta(days=r.randint(1, 5))
        put(d, fill(r, r.choice(NOISE)), r.uniform(6, 180))
    tx = [t for t in tx if start <= t["day"] < end]
    return fmt, tx, series


def write(fmt, tx, series):
    newest_first = fmt != "bofa_checking"
    tx = sorted(tx, key=lambda t: t["day"], reverse=newest_first)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    lines_before = 1
    if fmt == "chase_card":
        w.writerow(["Transaction Date", "Post Date", "Description", "Category", "Type", "Amount", "Memo"])
    elif fmt == "amex":
        w.writerow(["Date", "Description", "Amount"])
    else:
        total = sum(t["amount"] for t in tx)
        first, last = tx[0]["day"], tx[-1]["day"]
        w.writerow(["Description", "", "Summary Amt."])
        w.writerow([f"Beginning balance as of {first:%m/%d/%Y}", "", "25,000.00"])
        w.writerow(["Total credits", "", "0.00"])
        w.writerow(["Total debits", "", f"-{total:,.2f}"])
        w.writerow([f"Ending balance as of {last:%m/%d/%Y}", "", f"{25000 - total:,.2f}"])
        buf.write("\n")
        w.writerow(["Date", "Description", "Amount", "Running Bal."])
        lines_before = 7
    bal = 25000.0
    lines = {i: [] for i in range(len(series))}
    for n, t in enumerate(tx, start=lines_before + 1):
        a = t["amount"]
        if fmt == "chase_card":
            w.writerow([f"{t['day']:%m/%d/%Y}", f"{t['day'] + timedelta(days=1):%m/%d/%Y}", t["text"], "Shopping", "Sale", f"{-a:.2f}", ""])
        elif fmt == "amex":
            w.writerow([f"{t['day']:%m/%d/%Y}", t["text"], f"{a:.2f}"])
        else:
            bal -= a
            w.writerow([f"{t['day']:%m/%d/%Y}", t["text"], f"{-a:.2f}", f"{bal:,.2f}"])
        if t["sid"] is not None:
            lines[t["sid"]].append(n)
    for i, s in enumerate(series):
        s["lines"] = sorted(lines[i])
    need = lambda s: 2 if s.get("cadence") == "yearly" else 3
    return buf.getvalue(), [s for s in series if len(s["lines"]) >= need(s)]


def main(out, count, seed):
    r = random.Random(seed)
    os.makedirs(out, exist_ok=True)
    truth = {}
    for i in range(count):
        fmt = FORMATS[i % 3]
        f, tx, series = statement(r, fmt)
        text, series = write(f, tx, series)
        name = f"d{i + 1:02d}_{fmt}.csv"
        open(os.path.join(out, name), "w").write(text)
        truth[name] = {"format": fmt, "series": series}
    json.dump(truth, open(os.path.join(out, "truth.json"), "w"), indent=1)
    print(f"{count} statements in {out}")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
