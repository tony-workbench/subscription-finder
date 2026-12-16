"""A stand-in for the model in tests: answers from a fixed table, or misbehaves on purpose."""
import json
import re


class _Msg:
    def __init__(self, content):
        self.content = content


class _Choice:
    def __init__(self, content):
        self.message = _Msg(content)


class _Resp:
    def __init__(self, content):
        self.choices = [_Choice(content)]


class FakeModel:
    """table: list of (regex on the redacted description, name, kind). seen: every user message sent."""

    def __init__(self, table, merge=None, keep=None, extra=None, plans=()):
        self.table = table
        self.merge_groups = merge or []
        self.keep = keep or {}
        self.extra = extra or []
        self.plans = plans          # merchant names the model calls a plan when shown a steady pattern
        self.seen = []
        self.chat = self
        self.completions = self

    def create(self, model, temperature, messages):
        system, user = messages[0]["content"], messages[1]["content"]
        self.seen.append(user)
        if system.startswith("These are merchant names"):
            return _Resp(json.dumps({"same": self.merge_groups}))
        if system.startswith("Each item is a merchant"):
            return _Resp(json.dumps({"plan": [it["id"] for it in json.loads(user) if it["merchant"] in self.plans]}))
        if system.startswith("The user just saw"):
            return _Resp(json.dumps(self.keep))
        items = []
        for it in json.loads(user):
            for pat, name, kind in self.table:
                if re.search(pat, it["text"], re.I):
                    items.append({"id": it["id"], "name": name, "kind": kind})
                    break
            else:
                items.append({"id": it["id"], "name": it["text"][:20], "kind": "purchase"})
        return _Resp(json.dumps({"items": items + self.extra}))


TABLE = [
    (r"netflix", "Netflix", "subscription"),
    (r"spotify", "Spotify", "subscription"),
    (r"hulu", "Hulu", "subscription"),
    (r"planet fit", "Planet Fitness", "subscription"),
    (r"amazon prime", "Amazon Prime", "subscription"),
    (r"trader joe", "Trader Joe's", "purchase"),
    (r"rent|avalon", "Avalon Communities", "bill"),
    (r"starbucks", "Starbucks", "purchase"),
]
