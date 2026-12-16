"""Print the recorded real run in the terminal. No key, no network."""


def show(run):
    print(f"Subscription Finder: replay of one real run (a person, Subscription Finder and Agent Memory over"
          f" Fetch.ai, {'Gemini through FAL' if 'gemini' in run['model'] else 'ASI:One'} ({run['model']}) naming the merchants)\n")
    for step in run["steps"]:
        what = f"[attaches {step['file']}]" if step.get("file") else f"\"{step['user_says']}\""
        print(f"  Person -> Subscription Finder: {what}")
        for line in step["reply"].splitlines():
            print(f"      {line}")
        for m in step.get("memory", []):
            print(f"      (Agent Memory: {m})")
        print()
