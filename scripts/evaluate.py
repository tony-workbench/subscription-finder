"""Score the finder on a labelled set of statements.

    ~/.local/run_ipv4.sh python scripts/evaluate.py tests/blind/v1 blind_v1     (reads names with the model)
    python scripts/evaluate.py tests/blind/v1 blind_v1 --cached                  (no key: reuses the saved names)

The model's answers are saved per statement in data/eval/NAME_names.json as they
arrive, so a run that stops resumes where it stopped and the score can be
recounted later without a key. The score goes to data/eval/NAME.json.

A planted subscription counts as found only if one finding has exactly its lines,
its interval, its kind of change and its latest price. A look-alike counts as right
only if none of its lines is in any finding. Every finding that is not exactly a
planted subscription is a false subscription.
"""
import glob
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from subscription_finder import names as naming  # noqa: E402
from subscription_finder.find import find, key  # noqa: E402
from subscription_finder.statement import read  # noqa: E402

KINDS = ("monthly", "yearly", "price_increase", "trial_to_paid", "lookalike")
CHANGE = {"monthly": "none", "yearly": "none", "price_increase": "price_increase", "trial_to_paid": "trial_to_paid"}


def score_file(findings, series):
    rows = []
    by_lines = {tuple(f.lines): f for f in findings}
    used = set()
    for s in series:
        lines = tuple(sorted(s["lines"]))
        if s["kind"] == "lookalike":
            hit = [f.merchant for f in findings if set(f.lines) & set(lines)]
            rows.append({"kind": "lookalike", "merchant": s["merchant"], "ok": not hit,
                         "why": f"reported as {hit[0]}" if hit else ""})
            continue
        f = by_lines.get(lines)
        why = ""
        if f is None:
            near = [x for x in findings if set(x.lines) & set(lines)]
            why = (f"lines differ ({len(near[0].lines)} vs {len(lines)})" if near else "not found")
        elif f.cadence != s["cadence"]:
            why = f"cadence {f.cadence}"
        elif f.change != CHANGE[s["kind"]]:
            why = f"change {f.change}"
        elif abs(f.price - float(s["current_price"])) > 0.011:
            why = f"price {f.price} vs {s['current_price']}"
        if f is not None:
            used.add(lines)
        rows.append({"kind": s["kind"], "merchant": s["merchant"], "ok": not why, "why": why,
                     "monthly": f.monthly if f is not None and not why and not f.stopped else 0})
    false = [{"merchant": f.merchant, "lines": f.lines[:6]} for f in findings
             if tuple(f.lines) not in {tuple(sorted(s["lines"])) for s in series if s["kind"] != "lookalike"}]
    return rows, false


def save(data: dict, path: str) -> None:
    """One statement per line, so the saved answers stay readable and diff well."""
    body = ",\n".join(f"{json.dumps(k)}: {json.dumps(data[k], sort_keys=True, ensure_ascii=False)}" for k in sorted(data))
    open(path, "w").write("{\n" + body + "\n}\n")


def main(folder, name, cached=False):
    truth = json.load(open(os.path.join(folder, "truth.json")))
    cache_path = os.path.join(ROOT, "data", "eval", f"{name}_names.json")
    cache = json.load(open(cache_path)) if os.path.exists(cache_path) else {}
    models_path = os.path.join(ROOT, "data", "eval", f"{name}_models.json")
    done_now = []
    rows, false, monthly, files = [], [], 0.0, 0
    client = None
    for fname in sorted(truth):
        layout, charges = read(open(os.path.join(folder, fname), "rb").read())
        texts = [c.text for c in charges]
        if fname in cache and not cached:
            have = cache[fname]
            if any(naming.shape(naming.redact(t)) not in have for t in texts):
                del cache[fname]       # code now sends some descriptions differently: ask again for those only
                pending = have
            else:
                pending = None
        else:
            pending = None
        if fname not in cache:
            if cached:
                raise SystemExit(f"no saved names for {fname}; run without --cached")
            client = client or naming._client()
            for attempt in range(4):   # a long rate-limit spell: wait and retry this statement, keep the others
                try:
                    _, answers = naming.name_all(texts, client=client, cache=pending)
                    answers.update({k: v for k, v in (pending or {}).items() if k.startswith("?")})
                    break
                except RuntimeError as e:
                    if attempt == 3:
                        raise
                    print(f"{fname}: {e}; waiting 5 minutes, then retrying this statement", flush=True)
                    time.sleep(300)
            cache[fname] = answers
            done_now.append(fname)
            save(cache, cache_path)
            print(f"named {fname}", flush=True)
        mapping, _ = naming.name_all(texts, cache=cache[fname])
        before = len(cache[fname])
        def ask_plans(cands, answers=cache[fname], fname=fname, client=client):
            if cached and any(naming.plan_key(c) not in answers for c in cands):
                raise SystemExit(f"no saved plan answers for {fname}; run without --cached")
            return naming.confirm(cands, client, answers)
        found = find(charges, mapping, confirm=ask_plans)
        if len(cache[fname]) != before:
            save(cache, cache_path)
        r, fl = score_file(found, truth[fname]["series"])
        for x in r:
            x["file"] = fname
        for x in fl:
            x["file"] = fname
        rows += r
        false += fl
        monthly += sum(x.get("monthly", 0) for x in r)
        files += 1
    per = {}
    for k in KINDS:
        ks = [x for x in rows if x["kind"] == k]
        ok = sum(x["ok"] for x in ks)
        per[k] = {"ok": ok, "total": len(ks), "pct": round(100 * ok / len(ks), 1) if ks else 0.0}
    # Famous services repeat across sets; this split counts only merchants no other set's truth names.
    others = set()
    for t in glob.glob(os.path.join(ROOT, "tests", "**", "truth.json"), recursive=True) + [os.path.join(ROOT, "samples", "truth.json")]:
        if os.path.abspath(os.path.dirname(t)) != os.path.abspath(folder):
            others |= {key(s["merchant"]) for v in json.load(open(t)).values() for s in v["series"]}
    new = {}
    for k in KINDS:
        ks = [x for x in rows if x["kind"] == k and key(x["merchant"]) not in others]
        new[k] = {"ok": sum(x["ok"] for x in ks), "total": len(ks)}
    models = json.load(open(models_path)) if os.path.exists(models_path) else {}
    if client is not None:
        for f in done_now:
            models[f] = sorted(client.used)
        save(models, models_path)
    out = {"set": name, "model": ", ".join(sorted({m for v in models.values() for m in v})) or naming.MODEL, "statements": files, "per_kind": per,
           "per_kind_new_merchants": new, "false_subscriptions": len(false), "false_list": false,
           "found_monthly": round(monthly, 2),
           "misses": [x for x in rows if not x["ok"]]}
    json.dump(out, open(os.path.join(ROOT, "data", "eval", f"{name}.json"), "w"), indent=1)
    print(json.dumps({k: out[k] for k in ("per_kind", "false_subscriptions", "found_monthly")}))
    for m in out["misses"]:
        print("  miss", m["file"], m["kind"], m["merchant"], m["why"])
    for f in false:
        print("  false", f["file"], f["merchant"], f["lines"])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], "--cached" in sys.argv)
