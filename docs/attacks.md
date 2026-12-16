# Attacks

Each row tries to make the finder report something that is not a subscription, or send or show statement data it should not. Run them with `python -m subscription_finder attack`; `tests/test_attacks.py` checks each outcome. The model in these rows is a stand-in, often answering wrongly on purpose.

| Attack | Result | What happened |
|---|---|---|
| Rent at the same amount every month | blocked | 0 reported |
| Weekly groceries the model wrongly calls a subscription | blocked | 0 reported (the model wrongly said subscription) |
| Same-price coffee on irregular days the model calls a subscription | blocked | 0 reported (the model wrongly said subscription) |
| Only two charges | blocked | 0 reported from 2 charges |
| The model answers for descriptions it was not given | blocked | 0 reported; names: [] |
| The model groups names that are not on the statement | blocked | findings: ['Netflix', 'Spotify'] |
| Monthly refunds of the same amount | blocked | 0 reported from credits |
| A price that goes down and up again | blocked | 0 reported |
| Names, card numbers and amounts sent to the model | blocked | leaked: nothing |
| A steady shop charge is checked with the model, sending amounts or dates | blocked | pattern sent 1 time(s), leaked: nothing |
| The model would call a coffee shop on irregular days a plan | blocked | 0 reported (the model is only asked about steady patterns) |
| An error message quotes the file | blocked | error text has no file content |
| Mark fine a subscription that was not in the answer | blocked | kept ['Netflix'] |
| One user's fine list reaches another user | blocked | bob sees [] |
| The model calls rent a subscription | **not blocked** | 1 reported (code trusts the model's reading of what kind of business it is) |
