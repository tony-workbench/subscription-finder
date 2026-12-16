"""Every saved score recounts the same from the saved model answers (no key needed)."""
import glob
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETS = {"dev_fal": "tests/dev", "tune_v1": "tests/blind/v1", "tune_v2": "tests/blind/v2", "tune_v3": "tests/blind/v3", "blind_v4": "tests/blind/v4"}


def test_scores_recount(tmp_path):
    for name, folder in SETS.items():
        path = os.path.join(ROOT, "data", "eval", f"{name}.json")
        assert os.path.exists(path), f"{name} has no saved score"
        before = json.load(open(path))
        subprocess.run([sys.executable, "scripts/evaluate.py", folder, name, "--cached"], cwd=ROOT, check=True,
                       capture_output=True)
        after = json.load(open(path))
        assert before == after, f"{name} score changed on recount"
