from tests.attacks import ATTACKS, NOT_BLOCKED, table
from tests.fake_model import FakeModel


def test_each_attack_has_its_expected_outcome():
    for what, fn in ATTACKS:
        ok, note = fn()
        assert ok == (what not in NOT_BLOCKED), (what, note)


def test_docs_table_matches():
    doc = open("docs/attacks.md").read()
    for row in table()[2:]:
        assert row in doc, row


def test_unknown_small_plan_needs_the_model_to_say_plan():
    from datetime import date, timedelta

    from subscription_finder import core
    from tests.attacks import amex
    rows = [(date(2024, 1, 12) + timedelta(days=30 * i), "TST* KETTLE & CRUMB CLUB", 36.0) for i in range(8)]
    text = amex(rows)
    fake = FakeModel([(r"kettle", "Kettle & Crumb", "purchase")], plans=("Kettle & Crumb",))
    assert [f.merchant for f in core.analyze(text, client=fake)["findings"]] == ["Kettle & Crumb"]
    shown = fake.seen[-1]
    assert "36" not in shown and "2024" not in shown        # the pattern, never amounts or dates
    fake = FakeModel([(r"kettle", "Kettle & Crumb", "purchase")])
    assert core.analyze(text, client=fake)["findings"] == []
