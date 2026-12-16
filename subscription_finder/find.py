"""Code decides: which charges repeat, how often, at what price, and what that costs.

Input: charges from statement.py and the model's merchant names from names.py.
Rules (all here; the model only reads names, kinds and, for shops, whether a steady pattern is a plan):
- Charges are grouped by the merchant name. A merchant with any description read as a bill
  (rent, loans, transfers) never becomes a finding. One read as a plan-billed service
  ("subscription") is judged by the rules below; one read as a purchase or unknown is judged
  too, and kept only if the model, shown the pattern, says it is a plan (`confirm`).
- A plan with no charge for longer than one interval (plus grace) before the
  statement ends is shown as stopped and left out of the total.
- $0.00 charges at the start are a free trial; the interval is measured from the first paid charge.
- A run of prices is "the same price" when each charge is within TOLERANCE of the run.
- The charges must come at one steady interval: weekly, monthly or yearly (a single
  skipped month is allowed), with at least MIN_CHARGES of them.
- Prices may step up over time: a single lower first charge, or a first price at or under half
  the final one held for at most three charges, is a trial that turned paid (then at least two
  charges at the full price); any other step up after two or more charges is a price increase.
  A price that wanders (groceries) or steps down and up again is not a subscription.
- If one merchant bills two plans at once (two prices interleaved), each price is checked
  on its own.
Every finding lists the statement lines it came from. Nothing is added that is not in the statement.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from statistics import median

CADENCES = {  # name: (allowed gaps in days, charges per year)
    "weekly": ([(5, 9)], 52),
    "monthly": ([(25, 36), (54, 67)], 12),
    "yearly": ([(345, 390)], 1),
}
MIN_CHARGES = {"weekly": 4, "monthly": 3, "yearly": 2}
TRIAL_RATIO = 0.5
TRIAL_MAX = 3


def tolerance(amount: float) -> float:
    """How far two charges may differ and still be the same price (tax rounding, a few cents)."""
    return max(0.05, 0.02 * amount)


@dataclass
class Finding:
    merchant: str
    cadence: str
    price: float                 # the latest price
    monthly: float
    yearly: float
    lines: list[int]
    charges: list[dict]          # date, text, amount, line: the statement lines that prove it
    change: str = "none"         # "none", "price_increase" or "trial_to_paid"
    old_price: float | None = None
    since: str = ""              # date of the first charge at the latest price
    notes: list[str] = field(default_factory=list)
    stopped: bool = False        # no charge for longer than one billing interval before the statement ends

    def as_dict(self):
        return {k: getattr(self, k) for k in ("merchant", "cadence", "price", "monthly", "yearly", "change",
                                              "old_price", "since", "stopped", "lines", "charges")}


def key(name: str) -> str:
    """One spelling per merchant: "The New York Times", "New York Times" and "new-york times" share a key."""
    words = name.lower().split()
    if len(words) > 1 and words[0] == "the":
        words = words[1:]
    return "".join(c for c in "".join(words) if c.isalnum())


def cadence_of(days: list) -> str | None:
    """The one interval every gap fits, or None. At least half the gaps must be the plain interval."""
    gaps = [(b - a).days for a, b in zip(days, days[1:])]
    if not gaps:
        return None
    for name, (ranges, _) in CADENCES.items():
        if all(any(lo <= g <= hi for lo, hi in ranges) for g in gaps):
            lo, hi = ranges[0]
            if sum(lo <= g <= hi for g in gaps) * 2 >= len(gaps):
                return name
    return None


def runs(amounts: list[float]) -> list[list[int]]:
    """Split a time-ordered list of prices into runs of the same price (indexes)."""
    out = [[0]]
    for i in range(1, len(amounts)):
        level = median(amounts[j] for j in out[-1])
        if abs(amounts[i] - level) <= tolerance(level):
            out[-1].append(i)
        else:
            out.append([i])
    return out


def judge(charges: list) -> dict | None:
    """One merchant's charges (time order) as one subscription, or None."""
    lead = 0
    while lead < len(charges) - 1 and charges[lead].amount == 0:
        lead += 1              # $0.00 trial charges start a plan; the steady interval begins at the first paid one
    days = [c.day for c in charges[lead:]]
    cad = cadence_of(days)
    if cad is None or len(charges) < MIN_CHARGES[cad] or (lead and (days[0] - charges[lead - 1].day).days > 45):
        return None
    amts = [c.amount for c in charges]
    rs = runs(amts)
    levels = [median(amts[j] for j in r) for r in rs]
    last = levels[-1]
    if last <= 0:
        return None
    if len(rs) == 1:
        return {"cadence": cad, "change": "none", "price": amts[-1], "old": None, "since": rs[0][0]}
    if len(rs) > 3 or any(b <= a for a, b in zip(levels, levels[1:])):
        return None   # wanders, or goes down: not a plan price
    if any(len(r) < 2 for r in rs[1:-1]):
        return None
    first = rs[0]
    intro = len(first) == 1 or (levels[0] <= TRIAL_RATIO * last and len(first) <= TRIAL_MAX)
    if intro and len(rs[-1]) >= 2 and len(rs) == 2:
        return {"cadence": cad, "change": "trial_to_paid", "price": amts[-1], "old": levels[0], "since": rs[-1][0]}
    if len(first) >= 2:
        return {"cadence": cad, "change": "price_increase", "price": amts[-1], "old": levels[-2], "since": rs[-1][0]}
    return None


def by_price(charges: list) -> list[list]:
    """Split one merchant's charges into price groups, for a merchant that bills two plans at once."""
    groups: list[list] = []
    for c in sorted(charges, key=lambda c: c.amount):
        if groups and abs(c.amount - median(x.amount for x in groups[-1])) <= tolerance(c.amount):
            groups[-1].append(c)
        else:
            groups.append([c])
    return [sorted(g, key=lambda c: (c.day, c.line)) for g in groups]


def finding(name, charges, verdict) -> Finding:
    cad = verdict["cadence"]
    price = round(verdict["price"], 2)
    per_year = CADENCES[cad][1]
    yearly = round(price * per_year, 2)
    return Finding(
        merchant=name, cadence=cad, price=price, monthly=round(yearly / 12, 2), yearly=yearly,
        lines=sorted(c.line for c in charges),
        charges=[{"line": c.line, "date": c.day.isoformat(), "text": c.text, "amount": c.amount} for c in charges],
        change=verdict["change"], old_price=round(verdict["old"], 2) if verdict["old"] is not None else None,
        since=charges[verdict["since"]].day.isoformat())


def company(name: str) -> str:
    words = [w for w in name.lower().split() if w != "the"]
    w = "".join(c for c in (words[0] if words else "") if c.isalnum())
    return w if len(w) >= 3 else ""


def fill_gaps(groups: dict, shown: dict, kinds: dict) -> None:
    """One plan sometimes bills under two names of its company ("MICROSOFT*STORE" inside Microsoft 365,
    "TinySprout Learning" then "TinySprout Reading"). Two names with the same first word join only when,
    together, they make one steady weekly or monthly plan by the same rules a single name must pass."""
    changed = True
    while changed:
        changed = False
        for a in sorted(groups, key=lambda k: -len(groups[k])):
            if "bill" in kinds[a] or not company(shown[a]):
                continue
            for b in [b for b in groups if b != a and company(shown[b]) == company(shown[a]) and "bill" not in kinds[b]]:
                v = judge(sorted(groups[a] + groups[b], key=lambda c: (c.day, c.line)))
                if v and v["cadence"] != "yearly":   # two charges a year apart under two names is chance, not a plan
                    groups[a] += groups.pop(b)
                    kinds[a] |= kinds.pop(b)
                    changed = True
                    break
            if changed:
                break


def find(charges: list, names: dict[str, dict], confirm=None) -> list[Finding]:
    """All recurring charges in one statement, biggest yearly cost first.

    A merchant read as a subscription is judged at once. One read as a purchase or unknown is judged too, and if its
    charges form a steady plan, `confirm` (the model, shown that pattern) is asked whether it is a plan or
    membership; without `confirm` it is left out. Bills (rent, loans, transfers) are never reported."""
    groups: dict[str, list] = {}
    shown: dict[str, str] = {}
    kinds: dict[str, set] = {}
    for c in charges:
        n = names.get(c.text) or {"name": c.text, "kind": "unknown"}
        k = key(n["name"])
        if not k:
            continue
        groups.setdefault(k, []).append(c)
        shown.setdefault(k, n["name"])
        kinds.setdefault(k, set()).add(n["kind"])
    fill_gaps(groups, shown, kinds)
    out, maybe = [], []
    for k, cs in groups.items():
        # A merchant is read once per description; it can be a subscription if any of its descriptions
        # reads as one and none reads as rent, a loan, a transfer or another bill.
        if "bill" in kinds[k]:
            continue
        cs = sorted(cs, key=lambda c: (c.day, c.line))
        v = judge(cs)
        if "subscription" not in kinds[k]:
            if v:
                maybe.append(finding(shown[k], cs, v))
            continue
        if v:
            out.append(finding(shown[k], cs, v))
            continue
        for g in by_price(cs):       # two plans from one merchant, each at its own price
            v = judge(g)
            if v and v["change"] == "none":
                out.append(finding(shown[k], g, v))
    if maybe and confirm is not None:
        yes = confirm([{"name": f.merchant, "text": f.charges[-1]["text"], "cadence": f.cadence, "price": f.price,
                        "count": len(f.lines), "change": f.change} for f in maybe])
        out += [f for i, f in enumerate(maybe) if i in yes]
    end = max((c.day for c in charges), default=None)
    for f in out:
        last = date.fromisoformat(f.charges[-1]["date"])
        f.stopped = end is not None and (end - last).days > GRACE[f.cadence]
    return sorted(out, key=lambda f: (f.stopped, -f.yearly))


GRACE = {"weekly": 14, "monthly": 45, "yearly": 400}   # days without a charge before a plan looks stopped


def totals(findings: list[Finding]) -> dict:
    """Cost of the plans still running; a plan that stopped billing before the statement ends is not counted."""
    live = [f for f in findings if not f.stopped]
    return {"monthly": round(sum(f.monthly for f in live), 2),
            "yearly": round(sum(f.yearly for f in live), 2), "count": len(live)}
