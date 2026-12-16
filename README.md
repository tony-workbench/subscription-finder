# Subscription Finder: upload a bank statement, see the charges you forgot you're paying

You signed up for a free trial, a gym, an app, and now they bill you every month for years without you noticing. Send Subscription Finder your bank or card statement and it lists every charge that repeats, what it costs a month and a year, which ones went up in price or turned from a trial into full price, and the exact statement lines that prove each one.

![A card statement scrolls; the charges that repeat light up and stack into cards; the monthly total counts up](docs/screen.png)

<!-- headline -->**Found $2,951.45 a month across 34 blind test statements, 0 false subscriptions.**<!-- /headline -->

[Try it live, no key](https://tony-workbench.github.io/subscription-finder/) · [Start here: 1, 5 or 15 minutes](START_HERE.md)

Uses [Fetch.ai uAgents](https://fetch.ai) (a chat agent with the Chat and Payment protocols), [ASI:One](https://asi1.ai) (`asi1` names the merchant behind a messy description; Gemini through FAL is the automatic fallback) and [Agent Memory](https://github.com/tony-workbench/agent-memory) (remembers which subscriptions you said are fine).

## How it works
```mermaid
flowchart LR
  S[Statement CSV or PDF] --> R[Read rows<br/>code, on your machine]
  R -- "redacted descriptions only" --> M[ASI:One names the merchant<br/>SQ *BLUEBOTTLE 4415 → Blue Bottle]
  M --> F[Find repeats<br/>code: merchant, price, interval]
  F --> A[Answer: cost a month and a year,<br/>price rises, trials, statement lines]
  A <-- "Spotify is fine" --> K[(Agent Memory)]
```
- **The model only reads.** It names the merchant and says what kind of business it is. Code groups the charges, checks the price (within 2% or 5 cents) and the interval (weekly, monthly or yearly), marks price increases and trials that turned paid, and adds up the cost.
- **Every finding shows its proof.** Each one lists the statement lines it came from. Nothing is reported that is not in the file.
- **Only what still bills.** A plan with no charge for longer than its interval before the statement ends is shown as stopped and left out of the total.
- **Rent is not a subscription.** Rent, loans and transfers are never counted, even at the same amount every month. A shop counts only when its charges form a steady plan and the model, shown just that pattern, calls it a plan or membership (a coffee club, pet-food autoship).
- **Tell it once.** Say "Spotify is fine" and it is kept in Agent Memory; your next statements show it as fine and leave it out of the total.
- **Private.** The agent reads the statement in memory and never saves or logs it. Only the description strings go to the model, with long numbers, card digits, reference codes, e-mail addresses and the account-holder name on bank transfers removed. Dates and amounts never leave the machine. A payee's name inside a description ("ZELLE TO ALEX"), the pattern of a steady charge ("same amount every month, 8 times") and your short reply about what to keep are sent too.

## Use it from another agent
```python
data = "data:text/csv;base64," + base64.b64encode(open("statement.csv", "rb").read()).decode()
msg = ChatMessage(timestamp=now, msg_id=uuid4(), content=[ResourceContent(resource_id=uuid4(), resource=Resource(uri=data, metadata={"mime_type": "text/csv"}))])
await ctx.send(SUBSCRIPTION_FINDER_ADDRESS, msg)   # the answer comes back as a ChatMessage
```
People attach the statement in ASI:One chat, or paste the CSV.

## Try it
```bash
git clone https://github.com/tony-workbench/subscription-finder && cd subscription-finder
python3.13 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
python -m subscription_finder demo && ./verify.sh
```
No key needed. `demo` replays the recorded real run; `verify.sh` runs every check below.

With `ASI_ONE_API_KEY` (or `FAL_KEY_B64`) set: `python -m subscription_finder find your-statement.csv` reads a statement on your machine. To run the agent: set `SUBSCRIPTION_FINDER_SEED` (and `AGENT_MEMORY_ADDRESS` to use Agent Memory), then `python -m subscription_finder serve` (Agentverse mailbox) or `serve --local`.

Understands Chase card and checking, American Express and Bank of America CSV exports, most other CSVs with a date, description and amount column, and text PDF statements ([formats and sources](docs/formats.md)).

## Proof
<!-- proof:start -->
Measured on a blind set of 34 synthetic statements in real Chase, Amex and Bank of America layouts, written by a separate writer that never saw this code, with 356 planted items. A subscription counts only if its exact statement lines, interval, kind of change and latest price are right; the dollar figure adds up the plans still billing at the end of each statement. This is the fourth blind set: each of the first three showed faults, which were fixed before a new writer made the next set ([their first scores](docs/testing.md)).

| Kind | Right |
|---|---|
| Monthly subscriptions | 101/104 |
| Yearly subscriptions | 48/48 |
| Price went up | 49/49 |
| Trial turned paid | 51/51 |
| Look-alikes left out (rent, loans, groceries, coffee, rides) | 104/104 |

Attacks: 14 of 15 blocked ([table](docs/attacks.md)). Model for the blind set and the recorded run: `google/gemini-4-hydrogen` (Gemini through FAL; the ASI:One daily quota was used up). Every score and the run are in [testing](docs/testing.md) and `data/`.
<!-- proof:end -->

## Limits
- Only services billed on a plan count; a fixed phone or insurance bill is treated as a bill.
- If the model calls rent a subscription, code reports it ([attacks](docs/attacks.md)).
- A yearly plan needs two charges, so export more than a year.
- PDF statements must be text PDFs with one transaction per line; scans are not read.
- Attaching in ASI:One leaves the file in Agentverse storage; run `serve --local` and send it from your own local agent to keep it on your machine.

## Docs
[Design and privacy](docs/design.md) · [Testing](docs/testing.md) · [Attacks](docs/attacks.md) · [Formats and test data](docs/formats.md) · [Agentverse listing](docs/LISTING.md)

## License
MIT, Tony Hu
