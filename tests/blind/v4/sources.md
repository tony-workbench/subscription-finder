# Descriptor sources

Real statement descriptors used in the synthetic files, with where each was found (web search, 2026-12-13).
Reference codes, store numbers and dates in the files are random; people, accounts and small businesses are invented.

| Merchant | Descriptor(s) used | Source |
|---|---|---|
| Netflix | `NETFLIX.COM`, `NETFLIX.COM 866-579-7172 ...` | https://bank-charge-explainer.vercel.app/descriptor/netflix-866-579-7172 ; https://help.netflix.com/en/node/1019 |
| Spotify | `SPOTIFY USA`, `SPOTIFY USA INC`, `DM*SPOTIFY`, `SPOTIFY P...` reference style | https://www.brex.com/tools/charge-finder/spotify ; https://bank-charge-explainer.vercel.app/descriptor/spotify-usa ; https://bank-charge-explainer.vercel.app/descriptor/spotify-p0a1b2c3d4 |
| Hulu | `HLU*HULU <digits> HULU.COM/BILLCA`, BofA `CHECKCARD mmdd ... <23 digits> RECURRING` layout | https://yourbankstatementconverter.com/blog/?p=178 ; https://emma-app.com/who-charged-me/hulu |
| Apple | `APPLE.COM/BILL` | https://support.apple.com/en-gb/ht201382 |
| Google / YouTube | `GOOGLE *<product>`, `GOOGLE*YouTube Premium`, `GOOGLE *YOUTUBE PREMIU G.CO/HELPPAY` | https://support.google.com/paymentscenter/answer/9003663 ; https://support.google.com/youtube/answer/9971763 ; https://emma-app.com/who-charged-me/youtube-premium |
| Amazon | `AMZN Mktp US*...`, `AMAZON PRIME*...`, `Amazon Prime*... Amzn.com/bill WA`, `AMZN PRIME` | https://digprjsurvey.amazon.com/csad/help/node/GSNBBJP63SM65UDB ; https://bank-charge-explainer.vercel.app/descriptor/amzn-mktp-us ; https://explaincharges.com/what-does-amazon-prime-charge-look-like-on-bank-statement/ |
| Microsoft | `MSFT * E0...`, `Microsoft*Microsoft 365 ...`, `MICROSOFT*SUBSCRIPTION` | https://bank-charge-explainer.vercel.app/descriptor/msft-microsoft-365 ; https://bank-charge-explainer.vercel.app/descriptor/msft-e0800abcde ; https://learn.microsoft.com/en-us/answers/a/12677082 |
| Adobe | `ADOBE *CREATIVE CLD 800-833-6687 CA`, `... 408-536-6000 CA` | https://community.adobe.com/questions-6/adobe-ps-creative-cld-8008336687-ca-441123 ; https://bank-charge-explainer.vercel.app/descriptor/adobe-creative-cloud-408-536-6000 |
| Patreon | `PATREON* MEMBERSHIP`, `CKO Patreon* Membership`, `PAYPAL *PATREON IN` | https://support.patreon.com/hc/articles/360002355991 |
| Planet Fitness | `PLANET FIT CLUB FEES`, `ABC*PLANET FITNESS`, `PLANET FITNESS <club#> <city>` | https://yourbankstatementconverter.com/blog/what-does-planet-fitness-show-up-as-on-bank-statement/ ; https://statementdecoder-web.onrender.com/cancel/planet-fitness |
| OpenAI ChatGPT | `OPENAI *CHATGPT SUBSCR`, `OPENAI *CHATGPT SUBSCR +14158799686 US`, `OPENAI*CHATGPT` | https://www.brex.com/tools/charge-finder/chatgpt ; https://merchants.letsweel.com/merchants/openai |
| Chewy-style autoship (pattern for pet-food descriptors with phone + state) | `CHEWY.COM 800-6724399 FL` (pattern only; Chewy itself not used) | https://emma-app.com/who-charged-me/chewycom-autoship |
| Costco | `COSTCO MEMBERSHIP`; `COSTCO *ANNUAL RENEWAL` (seen only on an explainer table, unverified) | https://explaincharges.com/costco-membership-charge-on-credit-card/ ; https://www.brex.com/tools/charge-finder/costco |
| GoDaddy | `DNH*GODADDY.COM`, `DNH*GODADDY#<order>`, `480-505-8855 AZ` | https://www.godaddy.com/en/help/what-if-i-have-an-unrecognized-charge-from-godaddy-42408 ; https://www.brex.com/tools/charge-finder/godaddy |
| Namecheap | `NAME-CHEAP.COM*XXXXXX` | https://www.namecheap.com/support/knowledgebase/article.aspx/10537/45/how-to-easily-identify-your-namecheap-transactions/ |
| Uber | `UBER *TRIP HELP.UBER.COM`, `UBER* TRIP` | https://bank-charge-explainer.vercel.app/descriptor/uber-trip ; https://yourbankstatementconverter.com/blog/what-is-uber-trip-help-on-my-bank-statement/ |
| Lyft | `LYFT *RIDE` (example form from a support tip) | https://merchants.letsweel.com/merchants/lyft |
| PayPal (checking ACH) | `PAYPAL DES:INST XFER ID:<merchant, 11 chars> INDN:<name> CO ID:PAYPALSI77 WEB` | https://www.paypal-community.com/t5/Security-and-Fraud/PAYPAL-INST-XFER-WEB-ID-PAYPALSI77/m-p/1538975 ; https://explaincharges.com/paypal-inst-xfer-charge-on-bank-statement/ |
| ACH layout (BofA style) | `<CO NAME> DES:<desc> ID:<id> INDN:<name> CO ID:<id> PPD/WEB` | https://www.moderntreasury.com/journal/what-does-indn-mean ; https://explaincharges.com/indn-on-bank-statement/ |
| Processor prefixes in general | billing descriptor conventions (prefix + merchant + phone/city) | https://docs.stripe.com/statement-descriptors ; https://stripe.com/au/resources/more/billing-descriptors |

Everything else is either invented (all local and niche businesses, landlords, loans, daycare, utilities, employers)
or a plausible pattern for a real brand that I did not confirm against a source (for example Disney+, Peacock,
Paramount+, Max, NYT, WSJ, SiriusXM, Norton, McAfee, Sam's Club, AAA, Starbucks, grocery and gas chains). Treat
those as realistic-looking but unverified.
