# Subscription Finder

Send a bank or card statement (CSV export or PDF) and get the recurring charges you may have forgotten: what each costs a month and a year, which went up in price, which trials turned paid, and the statement lines that prove each one.

**How to use:** attach your statement, or paste the CSV. Then say which ones are fine to keep ("Spotify is fine") and they are not flagged again.

**What leaves your machine:** only the merchant description strings, with long numbers, card digits, e-mail addresses and the account-holder name on bank transfers removed, go to the model that names the merchant (a payee name inside a description, like a Zelle recipient, is not removed). Dates and amounts stay with the agent. The agent never saves or logs a statement; a file attached in ASI:One stays in Agentverse storage, where ASI:One put it.

**Understands:** Chase, American Express and Bank of America CSV exports, most other CSVs with a date, description and amount column, and text PDF statements.

**Price:** 3 statements free, then packs of 20 through the Fetch.ai Payment Protocol.
