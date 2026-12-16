# Testing

A planted subscription counts as found only if one finding has exactly its statement lines, its interval, its kind of change and its latest price. A look-alike counts as right only if none of its lines is reported. Every finding that is not exactly a planted subscription counts as a false subscription.

The model's answers are saved in `data/eval/*_names.json`, so `python scripts/evaluate.py <folder> <name> --cached` recounts every score below without a key (`tests/test_eval_numbers.py` does).

## Blind set v4 (the published numbers)

34 statements (Chase card, Amex, Bank of America checking) written by a fourth, separate writer that never saw how the finder works, with real merchant descriptors from public pages (`tests/blind/v4/sources.md`). Scored once.

| Kind | Right | % |
|---|---|---|
| Monthly subscription | 101/104 | 97.1% |
| Yearly subscription | 48/48 | 100% |
| Price went up | 49/49 | 100% |
| Trial turned paid | 51/51 | 100% |
| Look-alike left out (rent, loans, groceries, coffee, rides...) | 104/104 | 100% |

Many famous services (Netflix, Spotify) also appear in the dev set and in earlier blind sets, with the descriptor patterns their real statements use; the people, statements, dates, prices and series are new. Counting only the series whose merchant no other set names: Monthly subscription 69/71, Yearly subscription 30/30, Price went up 25/25, Trial turned paid 23/23, Look-alike left out 58/58.

The plan check (a merchant read as a shop whose charges form a steady plan, shown to the model as a pattern) was asked 13 times on this set and said plan 13 times. No look-alike here formed a steady pattern, so this set does not test the model turning one down; on the tuning sets it said no 11 times.

False subscriptions: **0**. Found $2,951.45 a month across 34 statements (model `google/gemini-4-hydrogen`).

Misses:

- s03_bofa_checking.csv: Monthly subscription Happy Tails Pet Food Autoship: not found
- s30_bofa_checking.csv: Monthly subscription Max: not found
- s30_bofa_checking.csv: Monthly subscription PixelPals Kids: not found

## Blind set v3, first and only blind score

34 statements by the third separate writer (`tests/blind/v3/`), with many small and local plans (a bakery club, pet-food autoship, a kids' reading app). Its misses showed that a description read alone cannot tell a local coffee club from a coffee shop. Now a merchant read as a purchase whose charges form a steady plan is shown to the model as a pattern (never amounts or dates) to confirm, and two names of one company join when together they make one steady plan. v3 then became tuning material (`tune_v3`) and v4 was written.

| Kind | Right | % |
|---|---|---|
| Monthly subscription | 89/102 | 87.3% |
| Yearly subscription | 49/51 | 96.1% |
| Price went up | 52/52 | 100% |
| Trial turned paid | 46/48 | 95.8% |
| Look-alike left out (rent, loans, groceries, coffee, rides...) | 112/112 | 100% |

False subscriptions: **3**. Found $3,958.16 a month across 34 statements (model `google/gemini-4-hydrogen`).

Misses:

- s01_amex.csv: Trial turned paid Chewy Autoship: not found
- s02_bofa_checking.csv: Monthly subscription Plateful Kitchen: not found
- s02_bofa_checking.csv: Yearly subscription Pacific Dental Hygienists Assn: not found
- s03_chase_card.csv: Monthly subscription Driftwood Roasters: not found
- s07_chase_card.csv: Monthly subscription Kettle & Crumb Bakery Club: not found
- s07_chase_card.csv: Monthly subscription TinySprout Reading: not found
- s10_chase_card.csv: Monthly subscription Kettle & Crumb Bakery Club: not found
- s14_bofa_checking.csv: Monthly subscription Pawsome Pantry: not found
- s18_bofa_checking.csv: Monthly subscription Pawsome Pantry: not found
- s22_chase_card.csv: Monthly subscription Chewy Autoship: not found
- s24_bofa_checking.csv: Yearly subscription Sam's Club Membership: not found
- s24_bofa_checking.csv: Trial turned paid TinySprout Reading: lines differ (12 vs 18)
- s26_bofa_checking.csv: Monthly subscription Brightpath Tutoring App: not found
- s28_amex.csv: Monthly subscription TinySprout Reading: lines differ (12 vs 14)
- s31_bofa_checking.csv: Monthly subscription Kettle & Crumb Bakery Club: not found
- s32_bofa_checking.csv: Monthly subscription Quillpad: not found
- s33_amex.csv: Monthly subscription TinySprout Reading: lines differ (11 vs 16)

## Blind set v3 again, after the fixes (tuning, not blind)

The same 34 statements, read again after the fixes.

| Kind | Right | % |
|---|---|---|
| Monthly subscription | 102/102 | 100% |
| Yearly subscription | 51/51 | 100% |
| Price went up | 52/52 | 100% |
| Trial turned paid | 48/48 | 100% |
| Look-alike left out (rent, loans, groceries, coffee, rides...) | 112/112 | 100% |

False subscriptions: **0**. Found $4,305.50 a month across 34 statements (model `google/gemini-4-hydrogen`).

## Blind set v2, first and only blind score

34 statements by the second separate writer (`tests/blind/v2/`). Its misses showed two faults: redaction removed the merchant from PayPal ACH lines (`ID:HULU`), and a plan billed for two months under its company's other name (`MICROSOFT*STORE`) left a hole. After fixing both, v2 became tuning material (`tune_v2`) and v3 was written.

| Kind | Right | % |
|---|---|---|
| Monthly subscription | 47/47 | 100% |
| Yearly subscription | 46/46 | 100% |
| Price went up | 41/44 | 93.2% |
| Trial turned paid | 45/47 | 95.7% |
| Look-alike left out (rent, loans, groceries, coffee, rides...) | 79/79 | 100% |

False subscriptions: **1**. Found $3,822.02 a month across 34 statements (model `google/gemini-4-hydrogen`).

Misses:

- s01_chase_card.csv: Trial turned paid Microsoft 365: not found
- s05_chase_card.csv: Price went up Microsoft 365: lines differ (6 vs 7)
- s26_bofa_checking.csv: Trial turned paid Hulu: not found
- s32_bofa_checking.csv: Price went up Hulu: not found
- s33_bofa_checking.csv: Price went up Dropbox: not found

## Blind set v2 again, after the fixes (tuning, not blind)

The same 34 statements, read again after the fixes.

| Kind | Right | % |
|---|---|---|
| Monthly subscription | 47/47 | 100% |
| Yearly subscription | 46/46 | 100% |
| Price went up | 44/44 | 100% |
| Trial turned paid | 47/47 | 100% |
| Look-alike left out (rent, loans, groceries, coffee, rides...) | 79/79 | 100% |

False subscriptions: **0**. Found $3,558.10 a month across 34 statements (model `google/gemini-4-hydrogen`).

## Blind set v1, first and only blind score

34 statements by the first separate writer (`tests/blind/v1/`). Its misses showed three faults: a naming call that failed silently left three whole statements unread, one merchant's descriptions read as different kinds, and spelling variants of one merchant were not joined. After fixing them, v1 became tuning material (`tune_v1`) and v2 was written.

| Kind | Right | % |
|---|---|---|
| Monthly subscription | 50/57 | 87.7% |
| Yearly subscription | 40/44 | 90.9% |
| Price went up | 35/41 | 85.4% |
| Trial turned paid | 36/43 | 83.7% |
| Look-alike left out (rent, loans, groceries, coffee, rides...) | 84/84 | 100% |

False subscriptions: **3**. Found $2,825.64 a month across 34 statements (model `google/gemini-4-hydrogen`).

Misses:

- s10_chase_card.csv: Price went up Microsoft 365: not found
- s10_chase_card.csv: Monthly subscription Ironside Strength Club: not found
- s10_chase_card.csv: Trial turned paid Hulu: not found
- s10_chase_card.csv: Monthly subscription Proton: not found
- s10_chase_card.csv: Yearly subscription Babbel: not found
- s10_chase_card.csv: Yearly subscription Calm: not found
- s11_amex.csv: Trial turned paid DoorDash DashPass: not found
- s11_amex.csv: Price went up Netflix: not found
- s11_amex.csv: Price went up Dropbox: not found
- s11_amex.csv: Monthly subscription NordVPN: not found
- s11_amex.csv: Yearly subscription Duolingo: not found
- s11_amex.csv: Monthly subscription Amazon Prime: not found
- s12_bofa_checking.csv: Trial turned paid SiriusXM: not found
- s12_bofa_checking.csv: Price went up PlayStation Plus: not found
- s12_bofa_checking.csv: Trial turned paid Paramount+: not found
- s12_bofa_checking.csv: Yearly subscription Grammarly: not found
- s12_bofa_checking.csv: Monthly subscription Netflix: not found
- s14_amex.csv: Price went up PlayStation Plus: lines differ (14 vs 15)
- s16_chase_card.csv: Monthly subscription Vertex Climbing: not found
- s17_amex.csv: Monthly subscription PlayStation Plus: not found
- s21_bofa_checking.csv: Trial turned paid Sweet Sprout Meal Plan: lines differ (7 vs 8)
- s23_amex.csv: Trial turned paid Kindle Unlimited: not found
- s26_amex.csv: Price went up Kindle Unlimited: not found
- s34_chase_card.csv: Trial turned paid Xbox Game Pass: lines differ (12 vs 13)

## Blind set v1 again, after the fixes (tuning, not blind)

The same 34 statements, read again after the fixes.

| Kind | Right | % |
|---|---|---|
| Monthly subscription | 57/57 | 100% |
| Yearly subscription | 44/44 | 100% |
| Price went up | 41/41 | 100% |
| Trial turned paid | 43/43 | 100% |
| Look-alike left out (rent, loans, groceries, coffee, rides...) | 84/84 | 100% |

False subscriptions: **0**. Found $1,666.98 a month across 34 statements (model `google/gemini-4-hydrogen`).

## Dev set

12 statements from `scripts/make_statements.py`, used while building, read by Gemini through FAL. Earlier in development ASI:One `asi1` also read this set with every kind right and no false subscription; its daily quota then ran out, so every score here comes from Gemini through FAL, the product's automatic fallback.

| Kind | Right | % |
|---|---|---|
| Monthly subscription | 36/36 | 100% |
| Yearly subscription | 23/23 | 100% |
| Price went up | 24/24 | 100% |
| Trial turned paid | 24/24 | 100% |
| Look-alike left out (rent, loans, groceries, coffee, rides...) | 48/48 | 100% |

False subscriptions: **0**. Found $1,247.74 a month across 12 statements (model `google/gemini-4-hydrogen`).
