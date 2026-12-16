"""The newest blind set shares nothing with the dev set, the samples or older blind sets (now tuning material)."""
import csv
import glob
import hashlib
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def rows(folder):
    out = set()
    for path in glob.glob(os.path.join(ROOT, folder, "*.csv")):
        for r in csv.reader(open(path)):
            if len(r) >= 3:
                out.add(tuple(r))
    return out


def digests(folder):
    return {hashlib.sha256(open(p, "rb").read()).hexdigest() for p in glob.glob(os.path.join(ROOT, folder, "*.csv"))}


def test_blind_files_and_rows_are_new():
    sets = sorted(glob.glob(os.path.join(ROOT, "tests", "blind", "v*")), key=lambda p: int(p.rsplit("v", 1)[1]))
    b = os.path.relpath(sets[-1], ROOT)
    older = [os.path.relpath(p, ROOT) for p in sets[:-1]]
    tuning = rows("tests/dev") | rows("samples")
    tuned_digests = digests("tests/dev") | digests("samples")
    for o in older:
        tuning |= rows(o)
        tuned_digests |= digests(o)
    assert not (digests(b) & tuned_digests)
    header_like = {r for r in rows(b) if not any(ch.isdigit() for ch in "".join(r))}
    assert not ((rows(b) - header_like) & tuning), f"{b} shares transaction rows with tuning data"


def test_blind_has_25_per_kind():
    for blind in glob.glob(os.path.join(ROOT, "tests", "blind", "v*")):
        truth = json.load(open(os.path.join(blind, "truth.json")))
        kinds = {}
        for f in truth.values():
            for s in f["series"]:
                kinds[s["kind"]] = kinds.get(s["kind"], 0) + 1
        assert set(kinds) == {"monthly", "yearly", "price_increase", "trial_to_paid", "lookalike"}
        assert min(kinds.values()) >= 25, kinds
