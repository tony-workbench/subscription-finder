"""Write the sample statements: one made-up person's card, exported twice a year apart, as CSV and as PDF.

    python scripts/make_samples.py

samples/card_2024.csv   Chase card export layout, 14 months
samples/card_2025.csv   the same card, the next 12 months (overlapping 2 months)
samples/card_2025.pdf   card_2025.csv printed as a PDF statement
samples/truth.json      planted series for card_2024.csv
"""
import copy
import os
import random
import sys
from datetime import date

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import make_statements as ms  # noqa: E402

OUT = os.path.join(ROOT, "samples")


def pdf(path, tx, start, end):
    c = canvas.Canvas(path, pagesize=letter)
    rows = sorted(tx, key=lambda t: t["day"])
    y = 0

    def page():
        nonlocal y
        c.setFont("Helvetica-Bold", 13)
        c.drawString(50, 750, "Sample Card Statement (synthetic data)")
        c.setFont("Helvetica", 10)
        c.drawString(50, 734, f"Statement period {start:%m/%d/%Y} through {end:%m/%d/%Y}")
        c.drawString(50, 712, "Date        Description                                            Amount")
        y = 696

    page()
    c.setFont("Courier", 9)
    for t in rows:
        if y < 50:
            c.showPage()
            page()
            c.setFont("Courier", 9)
        c.drawString(50, y, f"{t['day']:%m/%d/%Y}  {t['text'][:48]:<48}  {t['amount']:>9.2f}")
        y -= 13
    c.save()


def main():
    r = random.Random(20251)
    while True:
        fmt, tx, series = ms.statement(r, "chase_card")
        days = sorted(t["day"] for t in tx)
        if (days[-1] - days[0]).days > 700:
            break
    first = days[0]
    cut1 = ms.add_months(date(first.year, first.month, 1), 14)
    cut0 = ms.add_months(cut1, -2)
    os.makedirs(OUT, exist_ok=True)
    truth = {}
    for name, lo, hi in (("card_2024.csv", first, cut1), ("card_2025.csv", cut0, ms.add_months(cut0, 12))):
        part = [t for t in tx if lo <= t["day"] < hi]
        text, s = ms.write("chase_card", part, copy.deepcopy(series))
        open(os.path.join(OUT, name), "w").write(text)
        if name == "card_2024.csv":   # labels hold for the first export; the second only repeats them
            truth[name] = {"format": "chase_card", "series": s}
        if name == "card_2025.csv":
            pdf(os.path.join(OUT, "card_2025.pdf"), part, lo, hi)
    import json
    json.dump(truth, open(os.path.join(OUT, "truth.json"), "w"), indent=1)
    print("samples written")


if __name__ == "__main__":
    main()
