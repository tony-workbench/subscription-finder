# Design

## The split: the model reads, code decides
| Step | Who | What |
|---|---|---|
| Read the file | code (`statement.py`) | CSV layout from the header row, or PDF text lines; keeps each charge's line number |
| Clean the description | code (`names.redact`) | removes long numbers, card digits, reference codes, e-mail addresses and the ACH account-holder name |
| Name the merchant | model (`names.ask`) | `SQ *BLUEBOTTLE 4415` → Blue Bottle Coffee, plus what kind of business: subscription, bill, purchase or unknown |
| Same merchant, two spellings | model (`names.merge`), checked by code | "HBO Max" and "Max", "Sony Interactive" and "PlayStation Network" become one name; any name the model returns that it was not given is dropped |
| Group, interval, price, cost | code (`find.py`) | see below |
| Steady plan from a shop? | model (`names.confirm`), shown only the name, the redacted description and the pattern ("same amount every month, 8 times"), never amounts or dates | a merchant read as a purchase or unknown whose charges pass every rule below is reported only if the model says it is a plan or membership (a bakery club, pet-food autoship) |
| "Spotify is fine" | model reads which listed names the person means (`core.read_keep`); code keeps only names that were in the answer and saves them in Agent Memory |

## Rules in find.py
- The model reads each description. A merchant with any description read as a bill is never reported. One read as a plan-billed service is judged by the rules below; one read as a purchase or unknown is judged too and then confirmed by the model from its pattern. Rent, loans and transfers are never reported, whatever their pattern.
- A $0.00 charge at the start is a free trial; the interval is measured from the first paid charge, which must come within 45 days of the last $0.00 one.
- Same price: within 2% or 5 cents of the run (tax rounding).
- Steady interval: every gap is weekly (5-9 days), monthly (25-36, one skipped month allowed) or yearly (345-390), and at least half the gaps are the plain interval.
- Enough charges: weekly 4, monthly 3, yearly 2 (a $0.00 trial charge counts). A yearly plan needs an export longer than a year.
- Price steps: a single lower first charge, or a first price at or under half the final one held for at most three charges, then two or more at the full price, is a **trial turned paid**. Any other step up (old price held at least twice) is a **price increase**. A price that wanders or goes down is not a subscription.
- A plan billed for a month or two under its company's other name (`MICROSOFT*STORE` inside Microsoft 365): two names with the same first word join only when together they make one steady weekly or monthly plan by these same rules (never a yearly pair, which is chance).
- A plan with no charge for longer than its interval (plus 45 days monthly, 14 weekly, 400 yearly) before the statement ends is shown as stopped and left out of the total.
- One merchant, two plans at once (two prices interleaved, e.g. two Apple charges): each price is judged on its own.
- Cost: a monthly plan costs its price a month and price × 12 a year; a yearly plan costs its price a year and price / 12 a month; a weekly plan costs price × 52 a year and that / 12 a month (each rounded to the cent).
- Every finding lists its statement lines and the charges on them. Nothing is reported that is not in the file.

## Privacy
- The statement is read in memory. The agent never writes it to disk or to a log; errors log only the error type.
- Only redacted description strings go to the model (ASI:One, or Gemini through FAL as the fallback). Dates, amounts, balances and account numbers never leave the machine. Redaction removes long numbers, card digits, reference codes, e-mail addresses and the ACH account-holder name; a payee name written inside a description ("ZELLE TO ALEX") is not removed.
- Your chat reply about what to keep ("Spotify is fine", up to 500 characters, redacted the same way) goes to the model with the names from your last answer. Pasted text of several lines that is not a statement is refused, never sent.
- One statement is at most 5 MB, 3,000 charges and 800 different descriptions, which bounds the model calls one message can cause.
- If you attach the file in ASI:One, ASI:One stores the upload in Agentverse storage and the agent downloads it from there; the agent does not delete it (the storage API offers no delete). With `serve`, messages also pass through the Agentverse mailbox. To keep the statement on your machine, run `serve --local` and send the file from your own local agent as a `data:` URI.
- Agent Memory stores only "keep:<merchant>" for your address. The billing database stores only addresses, counts and payments.

## Paid use
A few statements are free per person (`SUBSCRIPTION_FINDER_FREE`, default 3); after that the agent sends a Payment Protocol request for a pack (`SUBSCRIPTION_FINDER_PACK`, default 20, price `SUBSCRIPTION_FINDER_PRICE` in TESTFET or FET). A payment counts only after the transaction is found on the Fetch.ai ledger with the offer's reference as its memo (`billing.py`, adapted from Agent Memory).

## Limits
- Only plan-billed services count: a fixed phone or insurance bill is a "bill", not a subscription.
- The model decides what kind of business a merchant is; if it calls rent a subscription, rent is reported (see [attacks](attacks.md)).
- A yearly plan with one charge in the file is not reported.
- PDF statements must be text PDFs (not scans) with one transaction per line.
