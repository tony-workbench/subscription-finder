# Descriptor sources

Real statement descriptors that `generate.py` uses (sometimes with a fresh reference number, store number or city filled in), and the pages where they were found. Retrieved 2026-12-13. Most come from charge-lookup sites, which collect user-reported strings. The merchants' own help pages confirm only Apple, Hulu (Roku), Netflix and DashPass.

| Merchant | Descriptor(s) used | Source |
|---|---|---|
| Netflix | `NETFLIX.COM`, `NETFLIX.COM LOS GATOS CA`, `NETFLIX.COM 866-579-7172 CA` (the source lists `NETFLIX.COM 866-579-7172 NLD`; the state was changed) | https://www.brex.com/tools/charge-finder/netflix (via search summary), https://emma-app.com/who-charged-me/netflix |
| Spotify | `SPOTIFY USA`, `SPOTIFY USA NEW YORK NY` | https://explaincharges.com/spotify-usa-ny-charge-on-bank-statement/ |
| Hulu | `HLU*HULU 62382560-U HULU.COM/BILL CA` pattern (number regenerated); BofA form `CHECKCARD 0813 HLU*HULU ... RECURRING` used as the model for all BofA `CHECKCARD mmdd ... <23-digit ref> RECURRING` lines | https://emma-app.com/who-charged-me/hulu |
| YouTube Premium | `GOOGLE *YOUTUBEPREMIUM G.CO/HELPPAY#`, `YOUTUBE RED 855-836-3987 CA` | https://emma-app.com/who-charged-me/youtube-premium |
| Apple (iCloud+) | `APPLE.COM/BILL 866-712-7753 CA`, `APPLE.COM/BILL` | https://discussions.apple.com/thread/256233826, https://support.apple.com/en-gb/ht201382 |
| Adobe | `ADOBE CREATIVE CLOUD`, `ADOBE CREATIVE CLO`, `ADOBE PHOTOGPHY PLAN`, `ADOBE PHOTOGPHY P` | https://emma-app.com/who-charged-me/adobe |
| Dropbox | `DROPBOX DB.TT/CCHELP` | https://emma-app.com/who-charged-me/dropbox |
| Microsoft 365 | `MSFT *MICROSOFT 365`, `MICROSOFT*MICROSOFT 365 MSBILL.INFO` | https://bank-charge-explainer.vercel.app/descriptor/msft-microsoft-365 (search summary), https://www.wps.com/office-quick-solution/login-account-issues/how-to-identify-and-stop-an-unrecognized-msft-charge/ |
| OpenAI / ChatGPT | `OPENAI`, `CHATGPT SUBSCRIPTION` | https://ramp.com/charge-finder/openai |
| Planet Fitness | `PLANET FIT CLUB FEES`, `ABC*PLANET FITNESS`, `0439 PLANET FITNESS NEW YORK NY` pattern (club number + city), ACH `PLANET FIT CLUB FEES PPD ID: 1710602737` (company ID kept in the BofA ACH form) | https://emma-app.com/who-charged-me/planet-fitness |
| DoorDash DashPass | `DOORDASH DASHPASS`, `DD *DOORDASHDASHPASS`, `DD DOORDASHDASHPASS` | https://ramp.com/charge-finder/doordash-dashpass, https://about.doordash.com/en/products/dashpass |
| Tinder | `TINDER CA`, `TINDER`, `GOTINDER.COM/HELP` | https://emma-app.com/who-charged-me/tinder |
| Norton | `NORTON ANNUAL RENEWAL`, `NORTONLIFELOCK`, `NORTON *AP` (number appended) | https://explaincharges.com/nortonlifelock-charge-on-credit-card-statement/ |
| 1Password | `1PASSWORD.COM`, `PAYPAL *1PASSWORD` | https://www.brex.com/tools/charge-finder/1password (search summary) |
| Costco membership | `COSTCO *ANNUAL RENEWAL` | https://www.brex.com/tools/charge-finder/costco (search summary), https://explaincharges.com/costco-membership-charge-on-credit-card/ |
| Costco warehouse | `COSTCO WHSE #0001` pattern | https://ramp.com/charge-finder/costco |
| Amazon Prime | `AMAZONPRIME MEMBER AMZN.COM/PRME` | https://emma-app.com/who-charged-me/amazon-prime |
| Amazon shopping | `AMZN Mktp US` | https://bank-charge-explainer.vercel.app/descriptor/amzn-mktp-us (search summary), https://www.brex.com/tools/charge-finder/amazon-prime |
| HelloFresh (style only) | `PAYPAL *HELLOFRESH 402-935-7733 NY` (PayPal phone number reused in `PAYPAL *1PASSWORD 402-935-7733 CA`) | https://emma-app.com/who-charged-me/hellofresh |
| GoDaddy | `GODADDY.COM 480-5058855 AZ` (source: `GODADDY.COM EUROPE 480-5058855 AZ`) | https://emma-app.com/who-charged-me/godaddy |
| Squarespace | `SQUARESPACE INC. 646-580-3456 NY`, `SQUARESPACE INC. NEW YORK NY`, `SQUARESPACE INC. HTTPSSQUARESP NY` | https://emma-app.com/who-charged-me/squarespace |
| LinkedIn | `LINKEDIN.COM 650-687-3555 CA`, `LINKEDIN 855-6535653 CA`, `LINKEDIN.COM MOUNTAIN VIEWCA` | https://emma-app.com/who-charged-me/linkedin |
| SiriusXM | `SXM*SIRIUSXM.COM/ACCT 888-635-5144 NY`, `SIRIUSXM.COM/ACCT 888-635-5144 NY`, `SXM*SIRIUSXM.CO 888-635-5144 NY` | https://emma-app.com/who-charged-me/siriusxm |
| Audible | `ADBL.CO/PYMT` element (`AUDIBLE LTD ADBL.CO/PYMT`) | https://emma-app.com/who-charged-me/audible |
| Whole Foods | `WHOLEFDS DLA #10546`, `WHOLEFDS QUE#10615`, `WHOLEFDS ACD 10144` patterns (location codes DLA/QUE/ALM/KAO/MDT/SCA/WTP/ACD) | https://ramp.com/charge-finder/whole-foods-market |
| Trader Joe's | `TRADER JOE'S #100 QPS` pattern | https://ramp.com/charge-finder/trader-joes |
| Walmart | `WM SUPERCENTER #`, `WAL-MART #` | https://www.slash.com/charge-identifier/wm-supercenter-charge (search summary) |
| Uber | `UBER *TRIP HELP.UBER.COM`, `UBER *TRIP` | https://ramp.com/charge-finder/uber |
| Lyft | `LYFT *RIDE WED 3PM` pattern (weekday + hour) | https://ramp.com/charge-finder/lyft |

## Not taken from a source

These descriptors are modelled on the styles above but were not found on a page. They may not match what the real company prints:

- Brand subscriptions: Google One, Xbox, Hinge, NordVPN, ExpressVPN, Disney+, Max, Paramount+, Peacock, Kindle Unlimited, Amazon Prime (`Amazon Prime*XXXX Amzn.com/bill`), Sam's Club, BJ's, McAfee, Calm, Headspace, Duolingo, Strava, AllTrails, Walmart+, Uber One, Instacart+, Patreon, Canva, Grammarly, Peloton, PlayStation, Crunch, WSJ, Washington Post, Starz, Babbel, Notion, Bitwarden, Proton, Malwarebytes, AAA, Namecheap, `Audible*XXXX Amzn.com/billNJ`.
- Groceries, gas, food and utilities: Kroger, Safeway, Publix, H-E-B, Aldi, Starbucks, Dunkin', Shell, Chevron, ExxonMobil, Wawa, Chipotle, Sweetgreen, DoorDash orders, PG&E, Duke Energy, the city water utility, and the noise chains (Target, CVS and the rest).
- Bank ACH and Zelle lines: `DES:... ID:... INDN:... CO ID:... PPD/WEB`, `Zelle payment to NAME for "memo"; Conf# ...`, `BKOFAMERICA ATM ...`, `BKOFAMERICA MOBILE ... DEPOSIT`, `Online Banking transfer to SAV ...`, and the lenders (Toyota, Nelnet, MOHELA, Rocket Mortgage, card issuers). These follow the common Bank of America export layout.
- Made-up businesses: Ironside Strength Club, Vertex Climbing, Sweet Sprout Meal Plan, Little Ember Coffee, Bluebird Bakehouse, Saffron Table, the property managers and landlords, the employers, and every random `SQ *` / `TST*` / `PY *` / `SP ` / `APLPAY` / `PAYPAL *` small business.

All people, names, account numbers, reference numbers and balances are synthetic.
