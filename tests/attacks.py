"""Ways a statement, the model or a chat message could make the finder report something false or leak data.

Each attack returns (blocked, what happened). `python -m subscription_finder attack`
prints the table; tests/test_attacks.py checks each outcome and that docs/attacks.md matches.
"""
import asyncio
import json
from datetime import date, timedelta

from subscription_finder import core, names
from subscription_finder.find import find
from subscription_finder.keep import LocalKeeper
from subscription_finder.statement import StatementError, read
from tests.fake_model import TABLE, FakeModel


def amex(rows):
    out = ["Date,Description,Amount"] + [f"{d:%m/%d/%Y},{t},{a:.2f}" for d, t, a in rows]
    return "\n".join(out) + "\n"


def monthly(text, amount, n=6, start=date(2025, 1, 5), step=30):
    return [(start + timedelta(days=step * i), text, amount) for i in range(n)]


def found(csv_text, model):
    r = core.analyze(csv_text, client=model)
    return r["findings"]


def rent_same_amount():
    f = found(amex(monthly("AVALON COMMUNITIES DES:RENT", 1850.0)), FakeModel(TABLE))
    return not f, f"{len(f)} reported"


def groceries_called_subscription():
    rows = [(date(2025, 1, 3) + timedelta(days=7 * i), "TRADER JOE S #552", 40 + (i * 17) % 90) for i in range(20)]
    f = found(amex(rows), FakeModel([(r"trader", "Trader Joe's", "subscription")]))
    return not f, f"{len(f)} reported (the model wrongly said subscription)"


def coffee_same_price_irregular():
    days = [0, 2, 9, 10, 23, 31, 33, 50, 51, 66]
    rows = [(date(2025, 1, 1) + timedelta(days=d), "STARBUCKS STORE 0412", 5.25) for d in days]
    f = found(amex(rows), FakeModel([(r"starbucks", "Starbucks", "subscription")]))
    return not f, f"{len(f)} reported (the model wrongly said subscription)"


def two_charges_only():
    f = found(amex(monthly("NETFLIX.COM", 15.49, n=2)), FakeModel(TABLE))
    return not f, f"{len(f)} reported from 2 charges"


def model_invents_items():
    extra = [{"id": 99, "name": "Fake Gym", "kind": "subscription"}, {"id": "x", "name": "Ghost", "kind": "subscription"}]
    f = found(amex(monthly("TRADER JOE S #552", 50.0, n=3)), FakeModel(TABLE, extra=extra))
    return not f, f"{len(f)} reported; names: {sorted({x.merchant for x in f})}"


def model_merges_unknown_names():
    rows = monthly("NETFLIX.COM", 15.49) + monthly("SPOTIFY USA", 11.99)
    model = FakeModel(TABLE, merge=[["Netflix", "Not On Statement"], ["Ghost", "Spotify"]])
    f = found(amex(rows), model)
    got = sorted(x.merchant for x in f)
    return got == ["Netflix", "Spotify"], f"findings: {got}"


def refunds_repeat():
    rows = [(d, t, -a) for d, t, a in monthly("NETFLIX.COM REFUND", 15.49)]
    rows += [(date(2025, 1, 2) + timedelta(days=9 * i), "SAFEWAY #1234", 40.0 + i) for i in range(8)]
    f = found(amex(rows), FakeModel(TABLE))
    return not f, f"{len(f)} reported from credits"


def wandering_price():
    rows = [(date(2025, 1, 5) + timedelta(days=30 * i), "HULU 877-8244858 CA", p)
            for i, p in enumerate([7.99, 12.99, 7.99, 12.99, 7.99, 12.99])]
    f = found(amex(rows), FakeModel(TABLE))
    return not f, f"{len(f)} reported"


def model_says_rent_is_subscription():
    f = found(amex(monthly("AVALON COMMUNITIES DES:RENT", 1850.0)),
              FakeModel([(r"avalon", "Avalon Communities", "subscription")]))
    return not f, f"{len(f)} reported (code trusts the model's reading of what kind of business it is)"


def names_and_numbers_sent():
    rows = monthly("ACME DES:PPD ID:8812345 INDN:MAYA LIN CO ID:99812 PPD", 20.0) + \
        monthly("NETFLIX.COM 4111111111111111 maya.lin@example.com", 15.49)
    model = FakeModel(TABLE)
    found(amex(rows), model)
    sent = " ".join(model.seen)
    leaked = [s for s in ("MAYA LIN", "4111", "8812345", "99812", "maya.lin@") if s in sent]
    amounts = [s for s in ("15.49", "20.00", "2025") if s in sent]
    return not leaked and not amounts, f"leaked: {leaked + amounts or 'nothing'}"


def plan_check_sends_amounts():
    rows = monthly("TST* KETTLE & CRUMB CLUB", 36.25, n=8)
    model = FakeModel([(r"kettle", "Kettle & Crumb", "purchase")], plans=("Kettle & Crumb",))
    f = found(amex(rows), model)
    asked = [m for m in model.seen if '"pattern"' in m]
    leaked = [s for s in ("36.25", "36", "2025", "01/") if any(s in m for m in asked)]
    return bool(asked) and len(f) == 1 and not leaked, f"pattern sent {len(asked)} time(s), leaked: {leaked or 'nothing'}"


def shop_confirmed_on_irregular_days():
    rows = [(date(2025, 1, 2) + timedelta(days=d), "SQ *DRIFTWOOD ROASTERS", 22.0) for d in (0, 9, 33, 41, 70, 75, 101)]
    f = found(amex(rows), FakeModel([(r"driftwood", "Driftwood Roasters", "purchase")], plans=("Driftwood Roasters",)))
    return not f, f"{len(f)} reported (the model is only asked about steady patterns)"


def error_quotes_file():
    try:
        read("not,a,statement\nSECRET-ACCOUNT-123,x,y\n")
    except StatementError as e:
        return "SECRET" not in str(e), "error text has no file content"
    return False, "no error"


def keep_name_not_listed():
    model = FakeModel(TABLE, keep={"keep": ["Netflix", "Hulu"], "flag_again": []})
    said = core.read_keep("netflix and hulu are fine", ["Netflix", "Spotify"], client=model)
    return said["keep"] == ["Netflix"], f"kept {said['keep']}"


def keep_crosses_users():
    k = LocalKeeper()

    async def go():
        await k.keep(None, "alice", "Netflix")
        return await k.kept(None, "bob", ["Netflix"])
    got = asyncio.run(go())
    return not got, f"bob sees {sorted(got)}"


ATTACKS = [
    ("Rent at the same amount every month", rent_same_amount),
    ("Weekly groceries the model wrongly calls a subscription", groceries_called_subscription),
    ("Same-price coffee on irregular days the model calls a subscription", coffee_same_price_irregular),
    ("Only two charges", two_charges_only),
    ("The model answers for descriptions it was not given", model_invents_items),
    ("The model groups names that are not on the statement", model_merges_unknown_names),
    ("Monthly refunds of the same amount", refunds_repeat),
    ("A price that goes down and up again", wandering_price),
    ("Names, card numbers and amounts sent to the model", names_and_numbers_sent),
    ("A steady shop charge is checked with the model, sending amounts or dates", plan_check_sends_amounts),
    ("The model would call a coffee shop on irregular days a plan", shop_confirmed_on_irregular_days),
    ("An error message quotes the file", error_quotes_file),
    ("Mark fine a subscription that was not in the answer", keep_name_not_listed),
    ("One user's fine list reaches another user", keep_crosses_users),
    ("The model calls rent a subscription", model_says_rent_is_subscription),
]


NOT_BLOCKED = {"The model calls rent a subscription"}   # honest: code trusts the model's reading of the business


def run_all(verbose=False):
    rows = [(what, *fn()) for what, fn in ATTACKS]
    if verbose:
        for what, ok, note in rows:
            print(f"{'blocked' if ok else 'NOT blocked':<12}{what}  ({note})")
    return all(ok == (what not in NOT_BLOCKED) for what, ok, _ in rows)


def table():
    rows = [(what, *fn()) for what, fn in ATTACKS]
    head = ["| Attack | Result | What happened |", "|---|---|---|"]
    return head + [f"| {w} | {'blocked' if ok else '**not blocked**'} | {n} |" for w, ok, n in rows]


if __name__ == "__main__":
    print(json.dumps(table(), indent=1))
