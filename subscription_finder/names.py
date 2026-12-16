"""The only thing the model does: say which merchant a messy description is, and what kind of business it is.

"SQ *BLUEBOTTLE 4415 OAKLAND CA" -> {"name": "Blue Bottle Coffee", "kind": "purchase"}

Only description strings leave the machine, and only after redact() has removed
long numbers, reference codes, e-mail addresses and the account holder's name
field. Dates, amounts and everything else in the statement stay here. Code then
decides what repeats and what it costs (find.py).
"""
from __future__ import annotations

import json
import os
import re
import time

MODEL = os.environ.get("SUBSCRIPTION_FINDER_MODEL", "asi1")
BASE_URL = "https://api.asi1.ai/v1"
FAL_URL = "https://fal.run/openrouter/router/openai/v1"
FAL_MODEL = os.environ.get("SUBSCRIPTION_FINDER_FAL_MODEL", "google/gemini-4-hydrogen")
KINDS = ("subscription", "bill", "purchase", "unknown")
BATCH = 40

PROMPT = """You read card and bank statement descriptions. For each one, say which merchant or payee it is and what kind of business that is.

Return JSON only: {"items": [{"id": <the id you were given>, "name": "...", "kind": "..."}, ...]} with one item per description.

name: the merchant's or payee's plain everyday name, the same spelling every time for the same merchant ("SQ *BLUEBOTTLE 4415" -> "Blue Bottle Coffee", "NETFLIX.COM 866-579-7172 CA" -> "Netflix"). Drop processor prefixes (SQ *, TST*, PAYPAL *, PY *, SP, APLPAY, CHECKCARD, PURCHASE), store numbers, cities, states and reference codes. If one company sells two different things, name the thing ("AMAZON PRIME*2K4" -> "Amazon Prime", "AMZN Mktp US*1A2" -> "Amazon Marketplace"; "UBER *ONE" -> "Uber One", "UBER *TRIP" -> "Uber Rides"). For a transfer to a person, name the app and the person ("Zelle to J Smith"). Names already used for this statement: {used}. Reuse one of them when it is the same merchant.

kind, one of:
- "subscription": a service or membership that bills on a plan whether or not you use it that day (streaming, music, apps, software, cloud storage, news, gyms and fitness memberships, meal kit plans, delivery or shopping memberships, VPN, dating apps, annual memberships, domain or hosting plans, antivirus, and app store billing such as APPLE.COM/BILL or GOOGLE *<service>, which is almost always a subscription). When a descriptor could be a one-off purchase or a plan (app stores, game networks, Kindle, Google, Apple, gyms, studios) and the merchant is one that sells plans, say "subscription": code later checks whether it really repeats at a steady price.
- "bill": rent, landlords and property managers, mortgages, loans, credit card payments, transfers to people, taxes, utilities, phone, internet, insurance, payroll, ATM, bank fees.
- "purchase": paying for goods or a single service at the time you buy it (groceries, restaurants, coffee, gas, rides, shops, marketplaces, travel, one-off orders).
- "unknown": you cannot tell."""


def redact(text: str) -> str:
    """What may leave the machine: the description without numbers that could identify a person or an account."""
    t = re.sub(r"INDN:.*?(?=\bCO ID:|$)", "INDN:", text)          # ACH lines carry the account holder's name
    t = re.sub(r"\S+@\S+", " ", t)                                 # e-mail addresses
    t = re.sub(r"(?i)\b(conf(irmation)?#?|ref(erence)?#?|id:)\s*(?=\S*\d)\S+", r"\1", t)   # codes, not names (PayPal's ID:HULU)
    t = re.sub(r"\b[\dX*#-]*\d{4,}[\dX*#-]*\b", " ", t)             # long numbers, phone and card digits
    return re.sub(r"\s+", " ", t).strip()


def shape(text: str) -> str:
    """Descriptions that differ only by numbers or codes (store #4415 vs #4471, E029610 vs E031091) share one
    model call. A word that is mostly letters stays ("1PASSWORD", "23ANDME"); when a lettered word was dropped
    and little is left, the description keeps a call of its own, so "8X8.COM" never borrows another's answer."""
    words, dropped = [], False
    for w in (w for w in re.split(r"[^A-Za-z0-9]+", text.lower()) if w):
        letters, digits = sum(c.isalpha() for c in w), sum(c.isdigit() for c in w)
        if not digits or letters > digits:
            words.append(w)
        elif letters:
            dropped = True
    out = " ".join(words)
    if sum(c.isalpha() for c in out) < 3 or (dropped and len(words) < 2):
        return "=" + text.lower()
    return out


class Reader:
    """The model behind every read. ASI:One (asi1) by default; when ASI:One says its quota is used up for
    hours (or SUBSCRIPTION_FINDER_PROVIDER=fal), the same prompt goes to Gemini through FAL's
    OpenAI-compatible router. `used` records which models answered."""

    def __init__(self):
        from openai import OpenAI

        self.provider = os.environ.get("SUBSCRIPTION_FINDER_PROVIDER") or ("asi1" if os.environ.get("ASI_ONE_API_KEY") else "fal")
        self.used: set[str] = set()
        self.asi = OpenAI(base_url=BASE_URL, api_key=os.environ["ASI_ONE_API_KEY"], timeout=60, max_retries=0) \
            if os.environ.get("ASI_ONE_API_KEY") else None
        self.fal = None
        if os.environ.get("FAL_KEY_B64"):
            import base64
            key = base64.b64decode(os.environ["FAL_KEY_B64"]).decode().strip()
            self.fal = OpenAI(base_url=FAL_URL, api_key="unused", timeout=120, max_retries=0,
                              default_headers={"Authorization": f"Key {key}"})
        if not (self.asi or self.fal):
            raise RuntimeError("set ASI_ONE_API_KEY (or FAL_KEY_B64)")
        if self.provider == "fal" and not self.fal:
            raise RuntimeError("SUBSCRIPTION_FINDER_PROVIDER=fal needs FAL_KEY_B64")
        if self.provider == "asi1" and not self.asi:
            self.provider = "fal"
        self.chat = self
        self.completions = self

    def create(self, model, temperature, messages):
        if self.provider == "asi1" and self.asi:
            try:
                r = self.asi.chat.completions.create(model=MODEL, temperature=temperature, messages=messages)
                self.used.add(MODEL)
                return r
            except Exception as e:
                headers = getattr(getattr(e, "response", None), "headers", None) or {}
                try:
                    long_wait = float(headers.get("retry-after", 0)) > 600
                except (TypeError, ValueError):
                    long_wait = False
                if not (long_wait and self.fal):
                    raise
                self.provider = "fal"   # quota used up for hours: switch for the rest of this process
        r = self.fal.chat.completions.create(model=FAL_MODEL, temperature=temperature, messages=messages,
                                             extra_body={"service_tier": "flex"})
        self.used.add(FAL_MODEL)
        return r


_reader = None


def _client():
    global _reader
    if _reader is None:
        _reader = Reader()
    return _reader


def call(system: str, user: str, client=None, retries=14) -> str:
    """One model call. Rate limits and network errors wait longer each time (honouring retry-after), up to 5 min."""
    client = client or _client()
    wait = 3.0
    for attempt in range(retries + 1):
        try:
            r = client.chat.completions.create(
                model=MODEL, temperature=0,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
            return r.choices[0].message.content or ""
        except Exception as e:  # network, 429, 5xx
            status = getattr(e, "status_code", None)
            transient = status in (408, 409, 429) or (status or 0) >= 500 or type(e).__name__ in (
                "APIConnectionError", "APITimeoutError", "ConnectError", "ReadTimeout", "TimeoutError")
            if not transient:   # a wrong key, a bad request or a bug does not get better by waiting
                raise RuntimeError(f"model call refused ({status or type(e).__name__})") from None
            if attempt == retries:
                raise RuntimeError(f"model call failed after {retries + 1} tries ({type(e).__name__})") from None
            headers = getattr(getattr(e, "response", None), "headers", None) or {}
            try:
                pause = float(headers.get("retry-after", wait))
            except (TypeError, ValueError):
                pause = wait
            time.sleep(min(max(pause, wait), 300))
            wait = min(wait * 1.8, 120)


def parse(raw: str) -> list[dict]:
    s = raw.strip()
    s = s[s.find("{"): s.rfind("}") + 1]
    data = json.loads(s)
    items = data.get("items", []) if isinstance(data, dict) else []
    return [i for i in items if isinstance(i, dict)]


def ask(batch: list[str], used: list[str], client=None) -> list[dict]:
    """Name up to BATCH redacted descriptions. A reply that is not JSON, or that skips some descriptions,
    is asked again; what is still missing is asked again in halves, down to one description at a time."""
    system = PROMPT.replace("{used}", ", ".join(used[-150:]) or "none yet")
    user = json.dumps([{"id": i, "text": t} for i, t in enumerate(batch)], ensure_ascii=False)
    got: dict[int, dict] = {}
    for attempt in range(2):
        try:
            for item in parse(call(system, user, client)):
                i = item.get("id")
                if isinstance(i, int) and 0 <= i < len(batch) and isinstance(item.get("name"), str):
                    got.setdefault(i, item)
        except ValueError:
            pass
        if len(got) == len(batch):
            break
    missing = [i for i in range(len(batch)) if i not in got]
    if missing and len(batch) > 1:
        half = (len(missing) + 1) // 2
        for part in (missing[:half], missing[half:]):
            if part:
                for item in ask([batch[i] for i in part], used, client):
                    got.setdefault(part[item["id"]], {**item, "id": part[item["id"]]})
    return [got[i] for i in sorted(got)]


MERGE = """These are merchant names read from one card statement. Some may be the same merchant written two ways ("HBO Max" and "Max", "Disney+" and "Disney Plus"). Group names that are the same company AND the same product or plan; keep different products of one company apart ("Amazon Prime" and "Amazon Marketplace", "Uber One" and "Uber Rides", "Adobe Creative Cloud" and "Adobe Acrobat"). A bare company name goes with that company's subscription product when there is only one such product in the list ("Microsoft" and "Microsoft 365", "Apple" and "iCloud"); different prices are told apart later.

Return JSON only: {"same": [["name as given", "name as given", ...], ...]}, copying names exactly as given, only groups of two or more, [] if none."""


def merge(answers: dict[str, dict], client=None) -> dict[str, dict]:
    """A second short read over every name in this statement: which names are one merchant. Code checks every
    name it returns is one it was given, then gives the group one name (the most used)."""
    subs = sorted({a["name"] for a in answers.values()})
    if len(subs) < 2:
        return join_short_names(answers)
    try:
        raw = call(MERGE, json.dumps(subs), client).strip()
        groups = json.loads(raw[raw.find("{"): raw.rfind("}") + 1]).get("same", [])
    except ValueError:
        groups = []
    count = {}
    for a in answers.values():
        count[a["name"]] = count.get(a["name"], 0) + 1
    rename = {}
    for g in groups if isinstance(groups, list) else []:
        g = [n for n in g if isinstance(n, str) and n in subs and n not in rename] if isinstance(g, list) else []
        if len(g) >= 2:
            keep = max(g, key=lambda n: (count.get(n, 0), n))
            rename.update({n: keep for n in g})
    out = {k: ({**a, "name": rename.get(a["name"], a["name"])}) for k, a in answers.items()}
    return join_short_names(out)


PLAN = """Each item is a merchant on one card statement that bills in a steady pattern: the same amount at a steady interval (it may have started with a trial price or gone up once). The merchant's name and its statement description are given, with the pattern. Say for each whether this is most likely a plan, membership or subscription the person signed up for (a club, box, autoship, app, membership, recurring service), or ordinary buying that happens to repeat (a person who buys the same thing at a shop, a utility, a bill, a transfer).

Return JSON only: {"plan": [ids of the items that are plans or memberships]}."""

CADENCE_WORDS = {"weekly": "every week", "monthly": "every month", "yearly": "every year"}


def plan_key(c: dict) -> str:
    """One answer per merchant, description and interval: the question is whether this merchant bills a plan,
    which does not change when the statement shows a few more charges."""
    return "?plan:" + shape(redact(c["text"])) + "|" + c["name"].lower() + "|" + c["cadence"]


def confirm(candidates: list[dict], client=None, cache: dict | None = None) -> set[int]:
    """The model, shown a steady pattern (never the amounts or dates), says which merchants are plans.
    Answers are kept in `cache` under "?plan:" keys so scores recount without a key."""
    cache = cache if cache is not None else {}
    todo = [i for i, c in enumerate(candidates) if plan_key(c) not in cache]
    if todo:
        items = []
        for n, i in enumerate(todo):
            c = candidates[i]
            how = {"trial_to_paid": ", after a trial price", "price_increase": ", after one price rise"}.get(c["change"], "")
            items.append({"id": n, "merchant": c["name"], "description": redact(c["text"]),
                          "pattern": f"same amount {CADENCE_WORDS[c['cadence']]}, {c['count']} times{how}"})
        ids = None
        for _ in range(2):          # a reply that is not JSON is asked again; never saved as a "no"
            try:
                raw = call(PLAN, json.dumps(items), client)
                got = json.loads(raw[raw.find("{"): raw.rfind("}") + 1]).get("plan", [])
                ids = {int(i) for i in got if str(i).strip().isdigit()}
                break
            except (ValueError, AttributeError):
                continue
        if ids is None:
            return {i for i, c in enumerate(candidates) if cache.get(plan_key(c), {}).get("kind") == "plan"}
        for n, i in enumerate(todo):
            cache[plan_key(candidates[i])] = {"name": candidates[i]["name"], "kind": "plan" if n in ids else "no"}
    return {i for i, c in enumerate(candidates) if cache[plan_key(c)]["kind"] == "plan"}


def join_short_names(answers: dict[str, dict]) -> dict[str, dict]:
    """A short name read as a subscription ("Kindle") goes with the one longer subscription name that starts
    with it ("Kindle Unlimited"). With two or more longer names ("Uber One", "Uber Eats") it stays apart."""
    subs = {a["name"] for k, a in answers.items() if a["kind"] == "subscription" and not k.startswith("?")}
    words = {n: n.lower().split() for n in subs}
    rename = {}
    for short in subs:
        longer = [n for n in subs if n != short and words[n][:len(words[short])] == words[short]]
        if len(longer) == 1:
            rename[short] = longer[0]
    return {k: ({**a, "name": rename.get(a["name"], a["name"])}) for k, a in answers.items()}


def name_all(texts: list[str], client=None, cache: dict | None = None) -> tuple[dict, dict]:
    """Return ({description: {"name", "kind"}}, {shape: answer}). Unknown or malformed answers become kind "unknown".

    cache maps a redacted shape to an earlier answer; it is how recorded runs replay with no key."""
    reps: dict[str, str] = {}
    for t in texts:
        reps.setdefault(shape(redact(t)), redact(t))
    answers: dict[str, dict] = {k: v for k, v in (cache or {}).items() if not k.startswith("?")}
    todo = [k for k in reps if k not in answers]
    used = sorted({a["name"] for a in answers.values()})
    for start in range(0, len(todo), BATCH):
        keys = todo[start:start + BATCH]
        got = {}
        for item in ask([reps[k] for k in keys], used, client):
            i = item.get("id")
            if isinstance(i, int) and 0 <= i < len(keys) and isinstance(item.get("name"), str):
                kind = item.get("kind") if item.get("kind") in KINDS else "unknown"
                got[keys[i]] = {"name": item["name"].strip()[:60] or "?", "kind": kind}
        for k in keys:
            answers[k] = got.get(k, {"name": reps[k][:40], "kind": "unknown"})
        used = sorted({a["name"] for a in answers.values()})
    if todo:
        answers = merge(answers, client)
    answers = join_short_names(answers)
    return {t: answers[shape(redact(t))] for t in texts}, answers
