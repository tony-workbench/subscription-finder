# Start here

## 1 minute
Open the [live page](https://tony-workbench.github.io/subscription-finder/). It replays one real run: a card statement scrolls by, the charges that repeat light up and stack into cards, and the monthly total counts up. Click a card to see the statement lines behind it. "Tell once" shows next year's statement after the person said two subscriptions are fine: they are greyed out and not counted.

## 5 minutes
| Step | Command | You should see |
|---|---|---|
| Install | `pip install -r requirements.txt` | |
| Replay the recorded real run | `python -m subscription_finder demo` | the three messages, each answer, and what Agent Memory saved and recalled |
| Run every check | `./verify.sh` | `ALL CHECKS PASSED` |
| Try to fool it | `python -m subscription_finder attack` | every row blocked except "the model calls rent a subscription" |
| Your own statement (needs `ASI_ONE_API_KEY`) | `python -m subscription_finder find samples/card_2025.pdf` | the repeating charges, their cost and their lines |

## 15 minutes
- `subscription_finder/statement.py`: reads Chase, Amex and Bank of America CSV exports, other CSVs, and text PDFs; every charge keeps its line.
- `subscription_finder/names.py`: the only model step. `redact()` shows exactly what leaves the machine.
- `subscription_finder/find.py`: every rule that decides what repeats, how often, at what price, and what it costs.
- `subscription_finder/agent.py`: the Fetch.ai chat agent, attachments, Agent Memory and the Payment Protocol.
- `scripts/evaluate.py`: how the blind set is scored.

## What to check
| What | Where to see it | Command or test |
|---|---|---|
| Built on Fetch.ai, chat protocol, paid use | `subscription_finder/agent.py`, `docs/LISTING.md` | `python -m subscription_finder serve` |
| The model reads (names, kinds, and whether a steady shop charge is a plan); code decides | `docs/design.md`, `find.py`, `names.confirm` | `tests/test_find.py`, `tests/test_attacks.py` |
| Every finding points at its statement lines | `data/run.json`, the page's "The proof" step | `tests/test_recorded_run.py` |
| Never reports what is not a subscription | `docs/testing.md`, `docs/attacks.md` | `tests/test_attacks.py`, `scripts/evaluate.py` |
| Only redacted descriptions leave the machine | `names.redact`, `docs/design.md#privacy` | attack "Names, card numbers and amounts sent to the model" |
| Tell once: "Spotify is fine" remembered | `subscription_finder/keep.py`, page step 4 | `tests/test_keep.py`, `data/run.json` |
| Blind set never seen while building | `tests/blind/v4/` (v1 to v3 became tuning material after their first score) | `tests/test_blind_is_unseen.py` |
| Published numbers are real | `data/proof.json` | `./verify.sh` recounts them |
