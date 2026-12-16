"""Paid use: free reads, offers, and which payments count (the ledger lookup is faked; no network)."""
from subscription_finder import billing

RECIPIENT = "fetch1seller"


def ledger(tmp_path):
    return billing.Ledger(str(tmp_path / "b.db"))


def tx_reply(memo, recipient=RECIPIENT, afet="5000000000000000000", code=0, txhash="abc"):
    s = billing.settings()
    return {"tx_response": {"code": code, "txhash": txhash, "events": [{"type": "transfer", "attributes": [
        {"key": "recipient", "value": recipient}, {"key": "amount", "value": f"{afet}{s['denom']}"}]}]},
            "tx": {"body": {"memo": memo}}}


class FakeHttp:
    def __init__(self, body, status=200):
        self.body, self.status_code = body, status

    def json(self):
        return self.body


def pay(monkeypatch, body):
    monkeypatch.setattr(billing.httpx, "get", lambda *a, **k: FakeHttp(body))


def funds():
    s = billing.settings()
    return {"amount": s["price"], "currency": s["currency"]}


def test_free_reads_then_count_and_refund(tmp_path):
    lg = ledger(tmp_path)
    start = billing.left(lg, "a")
    lg.count("a")
    assert billing.left(lg, "a") == start - 1
    lg.count("a", -1)
    assert billing.left(lg, "a") == start


def test_payment_for_the_offer_adds_a_pack_once(tmp_path, monkeypatch):
    lg = ledger(tmp_path)
    ref, _, _ = billing.offer(lg, "a")
    pay(monkeypatch, tx_reply(ref))
    before = billing.left(lg, "a")
    ok, _ = billing.accept(lg, "a", ref, "ABC", funds(), RECIPIENT)
    assert ok and billing.left(lg, "a") == before + billing.settings()["pack"]
    ref2, _, _ = billing.offer(lg, "a")
    pay(monkeypatch, tx_reply(ref2))
    ok, why = billing.accept(lg, "a", ref2, "abc", funds(), RECIPIENT)
    assert not ok and "already used" in why


def test_payments_that_do_not_count(tmp_path, monkeypatch):
    lg = ledger(tmp_path)
    ref, _, _ = billing.offer(lg, "a")
    cases = [tx_reply("another memo"), tx_reply(ref, recipient="fetch1someoneelse"), tx_reply(ref, afet="1"),
             tx_reply(ref, code=5)]
    for body in cases:
        pay(monkeypatch, body)
        assert not billing.accept(lg, "a", ref, "abc", funds(), RECIPIENT)[0]
    assert not billing.accept(lg, "b", ref, "abc", funds(), RECIPIENT)[0]          # someone else's offer
    wrong = {**funds(), "currency": "USD"}
    pay(monkeypatch, tx_reply(ref))
    assert not billing.accept(lg, "a", ref, "abc", wrong, RECIPIENT)[0]
