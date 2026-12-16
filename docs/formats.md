# Statement formats and test data

## What the reader understands
| Layout | Header it looks for | Charges written as | Source for the layout |
|---|---|---|---|
| Chase card | `Transaction Date,Post Date,Description,Category,Type,Amount,Memo` | negative, Type `Sale` | [Manager.io forum export sample](https://forum.manager.io/t/credit-card-download-transaction-vs-posting-date-reconcile-problem/58134), [pfin Chase parser](https://beta.pkg.go.dev/git.sr.ht/~mendelmaleh/pfin/parser/chase), [beancount.io Chase guide](https://beancount.io/tools/csv-to-beancount/chase) (purchases negative) |
| Chase checking | `Details,Posting Date,Description,Amount,Type,Balance,...` | negative | [beancount.io Chase guide](https://beancount.io/tools/csv-to-beancount/chase) |
| American Express | `Date,Description,Amount` (extra columns such as Card Member are ignored) | positive; payments negative | [amex2qif](https://github.com/jmcameron/amex2qif), [QuickBooks community](https://quickbooks.intuit.com/community/banking-4/when-i-attempt-to-upload-a-csv-file-from-american-express-purchases-end-up-in-the-received-column-and-payments-in-the-spent-column-how-do-i-fix-this-25758), [beancount.io Amex guide](https://beancount.io/tools/csv-to-beancount/amex) (charges positive) |
| Bank of America checking | summary lines, a blank line, then `Date,Description,Amount,Running Bal.` | negative | [beancount.io Bank of America guide](https://beancount.io/tools/csv-to-beancount/bank-of-america) (preamble above the header, Running Bal. column) |
| Bank of America card | `Posted Date,Reference Number,Payee,Address,Amount` | negative | layout as commonly exported; no public sample found |
| Any other CSV | a date column, a description/payee/merchant column, and an amount or debit column | the more common sign | |
| PDF statement | text lines that start with a date and end with an amount; the year comes from the "statement period ... through" line | positive | |

Credits, payments, refunds and balance lines are never charges. Every charge keeps its line number in the file (for a PDF, the line of the extracted text).

## Test data
No real person's statement is in this repository. Every transaction is synthetic.

- `samples/`: one made-up card over two years, written by `scripts/make_samples.py` (Chase card layout, and the second year also as a PDF).
- `tests/dev/`: the dev set, written by `scripts/make_statements.py` (Chase card, Amex and Bank of America layouts). Its descriptions copy real descriptor shapes: `NETFLIX.COM 866-579-7172 CA` ([Brex charge finder](https://www.brex.com/tools/charge-finder/netflix)), `APPLE.COM/BILL 866-712-7753 CA` ([Apple support](https://support.apple.com/en-gb/ht201382), [Apple community](https://discussions.apple.com/thread/256233826)), `Spotify USA` ([Spotify community](https://community.spotify.com/t5/Subscriptions/odd-16-charge/td-p/5691099)), and the processor prefixes (`SQ *`, `TST*`, `PAYPAL *`, `DD *`) seen on real statements.
- `tests/blind/`: blind sets, each written by a separate writer that never saw how the finder works. Each folder has its own `sources.md` listing every real descriptor it used and where it was found, its generator and its own checker.
