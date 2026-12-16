#!/usr/bin/env bash
# One command checks what a reader can check without a key:
# the tests, the recorded real run, the attack table, every published number, and no keys or real statements in the repo.
#   ./verify.sh     (after: pip install -r requirements.txt)
set -uo pipefail
cd "$(dirname "$0")"
# the project's own venv when there is one, else python3
if [ -z "${PYTHON:-}" ] && [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY="${PYTHON:-python3}"; fi
passed=0; failed=0
check() {
  local what="$1"; shift
  if out="$("$@" 2>&1)"; then echo "ok    $what"; passed=$((passed + 1))
  else echo "FAIL  $what"; echo "$out" | tail -15 | sed 's/^/      /'; failed=$((failed + 1)); fi
}

check "tests: reading, rules, attacks, memory, blind set unseen, scores recount, recorded run" "$PY" -m pytest -q
check "replay of the recorded real run" bash -c "'$PY' -m subscription_finder demo | grep -q 'Agent Memory: recalled'"
check "attack table matches docs/attacks.md" "$PY" - <<'PYEOF'
import re, subprocess, sys
out = subprocess.run([sys.executable, "-m", "subscription_finder", "attack"], check=True, capture_output=True, text=True).stdout
doc = open("docs/attacks.md").read()
for line in [l for l in out.splitlines() if l.startswith(("blocked", "NOT blocked"))]:
    m = re.match(r"(NOT blocked|blocked)\s+(.+?)  \((.*)\)$", line)
    assert m, line
    row = f"| {m[2]} | {'blocked' if m[1] == 'blocked' else '**not blocked**'} | {m[3]} |"
    assert row in doc, f"docs/attacks.md lacks: {row}"
PYEOF
check "every README number matches a fresh count" "$PY" - <<'PYEOF'
import json, subprocess, sys
before = json.load(open("data/proof.json"))
subprocess.run([sys.executable, "scripts/build_proof.py"], check=True, capture_output=True)
after = json.load(open("data/proof.json"))
assert before == after, "data/proof.json is out of date"
p = after
readme = open("README.md").read()
k = p["per_kind"]
want = [f"${p['found_monthly']:,.2f} a month", f"{p['statements']} blind test statements", f"{p['false_subscriptions']} false subscriptions",
        f"{p['attacks_blocked']} of {p['attacks']}", f"{p['blind_items']} planted"]
want += [f"{v['ok']}/{v['total']}" for v in k.values()]
for text in want:
    assert text in readme, f"README does not show {text}"
assert min(v["pct"] for v in k.values()) >= 95, "a kind is under 95%"
PYEOF
check "page uses the same run and proof" bash -c "cmp -s data/run.json web/data/run.json && cmp -s data/proof.json web/data/proof.json"
check "no keys, seeds or card numbers in the repo" bash -c "! git grep --untracked -nIE '(sk[-_][A-Za-z0-9]{20,}|[0-9a-f]{64}|SEED=[^\$ ]+|\b(4[0-9]{15}|5[1-5][0-9]{14}|3[47][0-9]{13})\b)' -- . ':!verify.sh' ':!tests/attacks.py'"
check "README rules: 120 lines at most, no unchecked claims, page without dates or the word demo" "$PY" - <<'PYEOF'
import re
readme = open("README.md").read()
assert len(readme.splitlines()) <= 120, "README over 120 lines"
assert "not verified" not in readme.lower()
for f in ("web/index.html", "web/app.js"):
    assert not re.search(r"\bdemo\b", open(f).read(), re.I), f"{f} has the word demo"
for f in ("web/data/statements.json",):
    assert not re.search(r"\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4}", open(f).read()), f"{f} carries dates"
PYEOF
check "no file over 1500 lines, repo under 20 MB" "$PY" - <<'PYEOF'
import os, subprocess
files = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"], capture_output=True, text=True).stdout.split()
size = sum(os.path.getsize(f) for f in files if os.path.exists(f))
assert size < 20 * 1024 * 1024, f"{size} bytes"
for f in files:
    if f.endswith((".py", ".js", ".css", ".html", ".md", ".sh", ".json", ".jsonl")) and os.path.exists(f):
        n = sum(1 for _ in open(f, errors="replace"))
        assert n <= 1500, f"{f}: {n} lines"
PYEOF

echo
if [ "$failed" -eq 0 ]; then echo "ALL CHECKS PASSED ($passed)"; else echo "$failed FAILED, $passed passed"; exit 1; fi
