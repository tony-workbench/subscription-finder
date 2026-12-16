"""The recorded run is internally consistent and the page uses it unchanged."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = json.load(open(os.path.join(ROOT, "data", "run.json")))


def test_three_steps_and_findings_point_at_real_lines():
    from subscription_finder.statement import read
    ids = [s["id"] for s in RUN["steps"]]
    assert ids == ["first", "fine", "next"]
    _, charges = read(open(os.path.join(ROOT, "samples", "card_2024.csv"), "rb").read())
    lines = {c.line: c for c in charges}
    for f in RUN["steps"][0]["findings"]:
        assert all(n in lines for n in f["lines"]), f["merchant"]
        latest = max((lines[n] for n in f["lines"]), key=lambda c: (c.day, c.line))
        assert abs(latest.amount - f["price"]) < 0.011, f["merchant"]   # the price shown is the latest charge


def test_kept_after_telling_once():
    fine = RUN["steps"][1]
    nxt = RUN["steps"][2]
    assert any(m.startswith("saved keep:") for m in fine["memory"])
    assert nxt["kept"], "the next statement should show what the person said is fine"
    assert any(m.startswith("recalled") for m in nxt["memory"])


def test_web_copy_is_identical():
    for name in ("run.json", "proof.json"):
        assert open(os.path.join(ROOT, "data", name)).read() == open(os.path.join(ROOT, "web", "data", name)).read()
