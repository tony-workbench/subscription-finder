"""One statement in, findings and a reply out. Used by the agent, the CLI and the tests.

Nothing here writes the statement anywhere or logs it.
"""
from __future__ import annotations

import json
import os

from . import names as naming
from .find import Finding, find, key, totals
from .statement import StatementError, read

KEEP_PROMPT = """The user just saw this list of repeating charges from their statement: {names}.
Read their message and say which of these they said are fine to keep (they use them, want them, are okay paying), and which they want flagged again (changed their mind, no longer fine).

Return JSON only: {{"keep": [...], "flag_again": [...]}} copying names exactly from the list. Leave both empty if the message is about something else."""


MAX_CHARGES = 3000   # about two busy years; keeps one statement to a bounded number of model calls
MAX_SHAPES = 800
MAX_WORDS = 500      # a chat reply longer than this is not a "keep these" answer


def analyze(data: bytes | str, client=None, cache: dict | None = None) -> dict:
    """Read a statement, name its merchants with the model, and find the repeating charges."""
    layout, charges = read(data)
    if len(charges) > MAX_CHARGES:
        raise StatementError(f"more than {MAX_CHARGES:,} charges; send up to two years at a time")
    texts = [c.text for c in charges]
    if len({naming.shape(naming.redact(t)) for t in texts}) > MAX_SHAPES:
        raise StatementError(f"more than {MAX_SHAPES} different descriptions; send up to two years at a time")
    mapping, answers = naming.name_all(texts, client=client, cache=cache)
    plans = {k: v for k, v in (cache or {}).items() if k.startswith("?")}
    found = find(charges, mapping, confirm=lambda c: naming.confirm(c, client, plans))
    answers.update(plans)
    return {"layout": layout, "charges": len(charges), "findings": found, "names": answers}


def split_kept(findings: list[Finding], kept: set[str]):
    review = [f for f in findings if key(f.merchant) not in kept]
    fine = [f for f in findings if key(f.merchant) in kept]
    return review, fine


def money(x: float) -> str:
    return f"${x:,.2f}"


def lines_text(lines: list[int]) -> str:
    return ", ".join(str(n) for n in lines)


def describe(f: Finding) -> str:
    every = {"weekly": "a week", "monthly": "a month", "yearly": "a year"}[f.cadence]
    s = f"**{f.merchant}**: {money(f.price)} {every} = {money(f.monthly)}/month, {money(f.yearly)}/year."
    if f.change == "price_increase":
        s += f" Price went up from {money(f.old_price)} (since {f.since})."
    elif f.change == "trial_to_paid":
        s += f" Started at {money(f.old_price)}, full price since {f.since}."
    return s + f" Statement lines: {lines_text(f.lines)}."


def reply(result: dict, kept: set[str]) -> str:
    review, fine = split_kept(result["findings"], kept)
    stopped = [f for f in review if f.stopped]
    review = [f for f in review if not f.stopped]
    t = totals(review)
    if not result["findings"]:
        return (f"I read {result['charges']} charges and found no repeating subscription. "
                "Rent, loans and transfers are never counted.")
    out = [f"I read {result['charges']} charges. **{t['count']} repeating charges to check: "
           f"{money(t['monthly'])} a month, {money(t['yearly'])} a year.**", ""]
    for i, f in enumerate(review, 1):
        out.append(f"{i}. {describe(f)}")
    if stopped:
        out += ["", "These stopped billing before the statement ends, so they are not counted: " +
                ", ".join(f"{f.merchant} (last charge on line {f.charges[-1]['line']})" for f in stopped) + "."]
    if fine:
        out += ["", "You said these are fine, so they are not counted: " +
                ", ".join(f"{f.merchant} ({money(f.monthly)}/month)" for f in fine) + "."]
    if review:
        out += ["", f"Tell me which ones are fine to keep (\"{review[0].merchant} is fine\") and I won't flag them again."]
    return "\n".join(out)


def read_keep(message: str, names: list[str], client=None) -> dict:
    """The model reads which listed names the user means; code keeps only names that were on the list."""
    raw = naming.call(KEEP_PROMPT.format(names=json.dumps(names)), naming.redact(message[:MAX_WORDS]), client).strip()
    try:
        data = json.loads(raw[raw.find("{"): raw.rfind("}") + 1])
    except ValueError:
        data = {}
    allowed = set(names)
    pick = lambda k: [n for n in data.get(k, []) if isinstance(n, str) and n in allowed]  # noqa: E731
    keep = pick("keep")
    again = [n for n in pick("flag_again") if n not in keep]
    return {"keep": keep, "flag_again": again}


def keep_key(name: str) -> str:
    return "keep:" + key(name)


HELP = ("Send me a bank or card statement: attach the CSV export or PDF, or paste the CSV. "
        "I'll list the charges that repeat, what they cost a month and a year, and the statement lines behind each one.")


def free_reads() -> int:
    return int(os.environ.get("SUBSCRIPTION_FINDER_FREE", "3"))
