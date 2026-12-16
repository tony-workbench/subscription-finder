"""Read a bank or card statement into charges, on this machine only.

Understands the CSV layouts banks export (Chase card, Amex, Bank of America
checking; see docs/formats.md for the sources) and any CSV with a date, a
description and an amount column, plus text PDF statements whose lines read
"date  description  amount". Every charge keeps the line of the file it came
from, so each finding can point back at it.
"""
from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True)
class Charge:
    line: int            # 1-based physical line in the file (PDF: line of the extracted text)
    day: date
    text: str            # the description exactly as the statement shows it
    amount: float        # money that left the account, positive


class StatementError(ValueError):
    """The file could not be read as a statement. The message never quotes the file."""


# Header layouts: which column holds what, and whether a charge is written negative.
LAYOUTS = {
    "chase_card": {"date": "transaction date", "text": "description", "amount": "amount", "charge_sign": -1},
    "chase_checking": {"date": "posting date", "text": "description", "amount": "amount", "charge_sign": -1},
    "amex": {"date": "date", "text": "description", "amount": "amount", "charge_sign": 1},
    "bofa_checking": {"date": "date", "text": "description", "amount": "amount", "charge_sign": -1},
    "bofa_card": {"date": "posted date", "text": "payee", "amount": "amount", "charge_sign": -1},
}
DATE_WORDS = ("transaction date", "posting date", "posted date", "date", "trans date")
TEXT_WORDS = ("description", "payee", "merchant", "name", "details")


def layout_of(header: list[str]) -> str | None:
    h = [c.strip().lower() for c in header]
    s = set(h)
    if {"transaction date", "post date", "description", "amount"} <= s:
        return "chase_card"
    if {"details", "posting date", "description", "amount"} <= s:
        return "chase_checking"
    if {"date", "description", "amount", "running bal."} <= s:
        return "bofa_checking"
    if {"posted date", "payee", "amount"} <= s:
        return "bofa_card"
    if {"date", "description", "amount"} <= s:
        return "amex"
    return None


def parse_day(s: str) -> date | None:
    s = s.strip()
    for fmt in ("%m/%d/%Y", "%m/%d/%y", "%Y-%m-%d", "%d %b %Y", "%b %d, %Y", "%m-%d-%Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None


def parse_money(s: str) -> float | None:
    s = s.strip().replace("$", "").replace(",", "").replace(" ", "")
    neg = s.startswith("(") and s.endswith(")")
    s = s.strip("()")
    if s.endswith("-"):
        neg, s = True, s[:-1]
    if not re.fullmatch(r"[-+]?\d+(\.\d+)?", s or "x"):
        return None
    v = float(s)
    return -v if neg else v


def read_csv(text: str) -> tuple[str, list[Charge]]:
    reader = csv.reader(io.StringIO(text, newline=""))
    rows, starts, end = [], [], 0
    for row in reader:              # a quoted field may span lines; keep the line each row starts on
        rows.append(row)
        starts.append(end + 1)
        end = reader.line_num
    for i, row in enumerate(rows):
        name = layout_of(row)
        lay = LAYOUTS.get(name) if name else _generic_layout(row)
        if lay:
            # A bare "Date,Description,Amount" export is Amex's, but other banks use it with charges negative.
            return name or "generic", _rows(rows, i, lay, starts, generic=name is None, plain=name == "amex")
    raise StatementError("no header with a date, a description and an amount column")


def _generic_layout(row):
    h = [c.strip().lower() for c in row]
    d = next((w for w in DATE_WORDS if w in h), None)
    t = next((w for w in TEXT_WORDS if w in h), None)
    if d and t and ("amount" in h or ("debit" in h)):
        return {"date": d, "text": t, "amount": "amount" if "amount" in h else None,
                "debit": "debit" if "debit" in h else None, "charge_sign": -1}
    return None


def _rows(rows, header_at, lay, starts, generic=False, plain=False):
    h = [c.strip().lower() for c in rows[header_at]]
    di, ti = h.index(lay["date"]), h.index(lay["text"])
    ai = h.index(lay["amount"]) if lay.get("amount") else None
    bi = h.index(lay["debit"]) if lay.get("debit") else None
    ty = h.index("type") if "type" in h else None
    sign = lay["charge_sign"]
    if generic and ai is not None:
        sign = _guess_sign(rows[header_at + 1:], ai, sign)
    elif plain and ai is not None:
        # "Date,Description,Amount" is Amex's export (charges positive), but some banks use it with charges
        # negative. Flip only when a whole statement is clearly that way, not for a month heavy with refunds.
        vals = [v for v in (parse_money(r[ai]) for r in rows[header_at + 1:] if len(r) > ai and r[ai].strip()) if v]
        if len(vals) >= 10 and sum(v < 0 for v in vals) >= 0.75 * len(vals):
            sign = -1
    out = []
    for k, row in enumerate(rows[header_at + 1:], start=header_at + 1):
        n = starts[k]
        if len(row) <= max(di, ti, ai if ai is not None else 0, bi if bi is not None else 0):
            continue
        day = parse_day(row[di])
        if day is None:
            continue
        if bi is not None and row[bi].strip():
            v = parse_money(row[bi])
            amt = abs(v) if v is not None else None
        elif ai is not None:
            v = parse_money(row[ai]) if row[ai].strip() else None
            amt = None if v is None else v * sign
        else:
            amt = None
        if amt is None or amt < 0:
            continue   # credits, payments, refunds and balance lines are not charges
        if amt == 0 and ty is not None and row[ty].strip().lower() not in ("sale", ""):
            continue
        text = row[ti].strip()
        if not text:
            continue
        out.append(Charge(n, day, text, round(amt, 2)))
    return out


def _guess_sign(rows, ai, default):
    """A generic export: charges are usually the more common sign; a tie keeps the layout's usual sign."""
    vals = [parse_money(r[ai]) for r in rows if len(r) > ai and r[ai].strip()]
    vals = [v for v in vals if v]
    neg = sum(v < 0 for v in vals)
    pos = len(vals) - neg
    return default if neg == pos else (-1 if neg > pos else 1)


# A PDF line: a date at the start, an amount at the end, the description between.
PDF_LINE = re.compile(r"^\s*(\d{1,2}/\d{1,2}(?:/\d{2,4})?)\s+(.+?)\s+(-?\$?\(?[\d,]+\.\d{2}\)?-?)\s*$")


def read_pdf(data: bytes) -> tuple[str, list[Charge]]:
    from pypdf import PdfReader

    try:
        reader = PdfReader(io.BytesIO(data))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception as e:
        raise StatementError(f"could not open the PDF ({type(e).__name__})") from None
    return read_pdf_text(text)


def read_pdf_text(text: str) -> tuple[str, list[Charge]]:
    year = closing = None
    m = re.search(r"\b(?:statement|period|through|closing)[^\n]*?\d{1,2}/\d{1,2}/\d{2,4}\b[^\n]*", text, re.I)
    if m:   # the last date on the statement-period line is the closing date
        closing = max(filter(None, map(parse_day, re.findall(r"\d{1,2}/\d{1,2}/\d{2,4}\b", m.group(0)))), default=None)
        year = closing.year if closing else None
    out = []
    for n, line in enumerate(text.splitlines(), start=1):
        m = PDF_LINE.match(line)
        if not m:
            continue
        d = m.group(1)
        if d.count("/") == 1:
            if year is None:
                continue
            d = f"{d}/{year}"
        day = parse_day(d)
        if day and closing and m.group(1).count("/") == 1 and day > closing:
            day = day.replace(year=day.year - 1)   # a December line on a January statement
        amt = parse_money(m.group(3))
        if day is None or amt is None or amt <= 0:
            continue   # PDF statements print charges positive and credits negative
        out.append(Charge(n, day, m.group(2).strip(), round(amt, 2)))
    if not out:
        raise StatementError("no transaction lines found in the PDF")
    return "pdf", out


def read(data: bytes | str, name: str = "") -> tuple[str, list[Charge]]:
    """Return (layout, charges) for a CSV or PDF statement given as bytes or text."""
    if isinstance(data, bytes) and data[:5] == b"%PDF-":
        return read_pdf(data)
    text = data.decode("utf-8-sig", errors="replace") if isinstance(data, bytes) else data.lstrip("﻿")
    return read_csv(text)
