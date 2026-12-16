# Descriptor sources

Descriptors below were copied (with tokens like `{N10}` filled by random digits at generation time) from statement-lookup pages or merchant help pages. Lookup sites (Emma, Brex, etc.) collect strings seen on real statements; several are UK-centric, so for US files I picked the US-looking variants. Bank wrappers (`CHECKCARD MMDD ...`, `PURCHASE MMDD ...`, `... DES: ID: INDN: CO ID: PPD/WEB`, `PAYPAL DES:INST XFER ID:... CO ID:PAYPALSI77 WEB`) follow the Bank of America / ACH layout given in the task brief; the `PAYPALSI77` company ID is taken from PayPal ACH lines quoted on the Emma pages (e.g. BarkBox, Patreon, Scribd).

## Real descriptors used, with source URL

- **1Password** (https://emma-app.com/who-charged-me/1password)
  - `1PASSWORD 8778877815 ON`
  - `1PASSWORD TORONTO ON`
  - `1PASSWORD FAMILIES TORONTO`
- **Apple iCloud** (https://help.novaapp.ai/en/articles/702885-how-to-recognize-a-charge-on-your-bank-statement)
  - `APPLE.COM/BILL 866-712-7753 CA`
  - `APPLE.COM/BILL`
  - `APPLE COM BILL ITUNES.COM CA`
- **Audible** (https://emma-app.com/who-charged-me/audible)
  - `Audible*{R9} Amzn.com/billNJ`
  - `AUDIBLE ADBL.CO/BILL NJ`
  - `AUDIBLE, ADBL.CO/BILL`
- **BarkBox** (https://emma-app.com/who-charged-me/barkbox)
  - `BARK&CO (BARKBOX) 855-520-2275 NY`
  - `BARKBOX INC. 8555202275 NY`
  - `BARKBOX.COM*BARKBOX NEW YORK NY`
  - PayPal ID field `BARKBOX INC` (from `PAYPAL INST XFER ...` lines on the same page)
- **Canva** (https://emma-app.com/who-charged-me/canva)
  - `CANVA* {N5}-{N7} PALO ALTO CA`
  - `CANVA.COM 877-887-7815 CA`
  - `CANVA FOR WORK MONTHLY 8778877815`
- **Chewy Autoship** (https://emma-app.com/who-charged-me/chewy)
  - `CHEWY.COM CHEWY.COM FL`
  - `CHEWY.COM 800-672-4399 FL`
  - `Chewy.com`
- **ClassPass** (https://emma-app.com/who-charged-me/classpass)
  - `CLASSPASS MONTHLY NEW YORK CITY NY`
  - `CLASSPASS.COM CLASSPAS NEW YORK CITY`
  - `CLASSPASS MONTHLY 8778877815`
- **Dollar Shave Club** (https://emma-app.com/who-charged-me/dollar-shave-club)
  - `DSC*DOLLAR SHAVE CLUB 866-2232780 CA`
  - `DSC*DOLLAR SHAV 866-2232780 CA`
  - `DOLLAR SHAVE CLUB (866)223-2780 CA`
- **Duolingo** (https://emma-app.com/who-charged-me/duolingo)
  - `DUOLINGO INC PITTSBURGH PA`
  - `DUOLINGO PLUS 1 MONTH PITTSBURGH`
  - `GOOGLE *DUOLINGO`
- **ExpressVPN** (https://emma-app.com/who-charged-me/expressvpn)
  - `EXPRESSVPN 310-601-8492`
  - `EXPRSVPN 310-6018492 DE`
  - `EXPRESSVPN.COM 310-601-8492 DE`
  - PayPal ID field `EXPRESSVPN` (from `PAYPAL INST XFER ...` lines on the same page)
- **GoDaddy** (https://emma-app.com/who-charged-me/godaddy)
  - `DNH*GODADDY.COM 480-5058855 AZ`
  - `GODADDY.COM 480-5058855 AZ`
  - `DNH*GODADDY#{N9}`
- **Grammarly** (https://emma-app.com/who-charged-me/grammarly)
  - `GRAMMARLY 888-318-6146 SAN FANCISCO CA`
  - `GRAMMARLY CO*{R4}-{R4} SAN FANCISCO CA`
  - `GRAMMARLY (888)318-6146`
  - PayPal ID field `GRAMMARLY` (from `PAYPAL INST XFER ...` lines on the same page)
- **Headspace** (https://emma-app.com/who-charged-me/headspace)
  - `HDS*HEADSPACE 855-4323822 CA`
  - `HEADSPACE 310-5264494 CA`
  - `HDS*HEADSPACE`
- **Ipsy** (https://emma-app.com/who-charged-me/ipsy)
  - `IPSY *GLAM BAG 888-769-4526 CA`
  - `IPSY *GLAM BAG HELP.IPSY.COM CA`
  - `IPSY *SUBSCRIPTION 888-769-4526 CA`
  - `IPSY *GLAM BA`
- **Netflix** (https://emma-app.com/who-charged-me/netflix)
  - `NETFLIX.COM 866-579-7172 CA`
  - `NETFLIX.COM`
  - `Netflix.com 866-579-7172 CA`
  - `NETFLIX.COM LOS GATOS CA`
- **New York Times** (https://emma-app.com/who-charged-me/new-york-times)
  - `NYTDIGITALSUBSCRIPTION 800-698-4637 NY`
  - `NEW YORK TIMES DIGITAL 800-698-4637 NY`
  - `NEW YORK TIMES DIGITA 800-698-4637 NY`
  - PayPal ID field `NEWYORKTIME` (from `PAYPAL INST XFER ...` lines on the same page)
- **Noom** (https://emma-app.com/who-charged-me/noom)
  - `NOOM INC SUB.NOOM.COM`
  - `NOOM INC NEW YORK NY`
  - `NOOM INC 888-266-6614`
- **NordVPN** (https://emma-app.com/who-charged-me/nordvpn)
  - `NORDVPN.COM`
  - `NORDVPN COM NEW YORK CITY NY`
  - `SM.NORD* VPNCOM`
- **Patreon** (https://emma-app.com/who-charged-me/patreon)
  - `PATREON* MEMBERSHIP SAN FRANCISCO CA`
  - `VISIT PATREON.COM/INFO 877-887-7815 CA`
  - `PATREON.COM 415-861-1894 CA`
  - PayPal ID field `PATREON` (from `PAYPAL INST XFER ...` lines on the same page)
- **Peloton** (https://emma-app.com/who-charged-me/peloton)
  - `PELOTON 866-679-9129 NY`
  - `PELOTON* MEMBERSHIP`
  - `PELOTON NEW YORK CITY NY`
- **Planet Fitness** (https://emma-app.com/who-charged-me/planet-fitness)
  - `ABC*PLANET FITNESS`
  - `PLANET FIT CLUB FEES`
  - `PLANET FITNESS {N4}`
  - `PLANET FIT DES:CLUB FEES ID:{N10} INDN:{INDN} CO ID:1710602737 PPD` (ACH; `CO ID:1710602737` and `PLANET FIT CLUB FEES` from the source)
- **Scribd** (https://emma-app.com/who-charged-me/scribd)
  - `SCRIBD.COM SAN FRANCISCO CA`
  - `SCRIBD INC 415-2336230`
  - `SCRIBD.COM 415-233-6230 CA`
  - PayPal ID field `SCRIBD.COM` (from `PAYPAL INST XFER ...` lines on the same page)
- **SiriusXM** (https://emma-app.com/who-charged-me/siriusxm)
  - `SXM*SIRIUSXM.COM/ACCT 888-635-5144 NY`
  - `SXM*SIRIUSXM.COM/A`
  - `SIRIUSXM.COM/ACCT 888-635-5144 NY`
  - `SXM*SIRIUSXM.CO 888-635-5144 NY`
  - PayPal ID field `SIRIUSXM` (modelled)
- **Spotify** (https://emma-app.com/who-charged-me/spotify)
  - `SPOTIFY*USA-SUBS 877-778-1161 NY`
  - `Spotify USA 646-8375380 NY`
  - `ADY*SPOTIFY P{R6} NY`
  - `SPOTIFY USA`

Notes on partial matches: `NETFLIX.COM 866-579-7172` and Spotify `SPOTIFY*USA-SUBS 877-778-1161 NY` are from the Emma pages; the `NETFLIX.COM LOS GATOS CA` variant is modelled. Audible's `Audible*{R9} Amzn.com/billNJ` shape is modelled on Amazon's help page naming `amzn.com/bill` as its descriptor; `AUDIBLE, ADBL.CO/BILL` is from Emma. `APPLE.COM/BILL` is from the Nova help page. Planet Fitness `ABC*PLANET FITNESS` / `PLANET FIT CLUB FEES` are from Emma.

## Real brands with modelled descriptors (no single source page)

- Better World Club: `BETTER WORLD CLUB 866-2386337 OR`; `BETTER WORLD CLUB ROADSIDE`; `BETTERWORLD CLUB`
- Good Sam Roadside: `GOOD SAM ROADSIDE ASST 888-2777`; `GOOD SAM ENTERPRISES`; `GOODSAM*ROADSIDE`
- Nintendo Switch Online: `NINTENDO CB{N9} 800-2553700 WA`; `NINTENDO OF AMERICA`; `Nintendo *eShop`

Uses common processor prefixes (FS * = FastSpring, PADDLE.NET*, MBO* = Mindbody, ABC* = ABC Fitness, CKO* = Checkout.com, DD * = DoorDash, SQ *, TST*, PP*, SP , APLPAY).

## Invented businesses (fictional names and phone numbers)

AAA Membership, ABCmouse, Backblaze, Blue Ridge Climbing, Bluehost, Brightpath Tutoring App, Bumble, Calm, Cedar Flow Yoga, Coastal Hiking Society, Cobalt Password Vault, Copperline Cloud, Costco Membership, Disney+, DoorDash DashPass, Driftwood Roasters, Dropbox, Fieldnote Magazine, Gearloop Games, Google One, Harbor Rowing Club, Hinge, Hulu, Instacart+, Iron Orchard Fitness, Kettle & Crumb Bakery Club, Kindle Unlimited, Libro.fm, Lingobridge, Max, Microsoft 365, Mister Car Wash, Moonlit Meditations, Northgate Gazette, Pacific Dental Hygienists Assn, Paramount+, Pawsome Pantry, Peacock, Plateful Kitchen, PlayStation Plus, Pulse Pilates Studio, Quillpad, Ridgeway Tennis Club, Sam's Club Membership, Setapp, Starlight Planetarium Members, Substack, Sudsy's Express Wash, Tallgrass Dance Studio, TinySprout Reading, Todoist, Uber One, Walmart+, Xbox Game Pass, YouTube Premium

Lookalike payees: grocery, coffee, gas, rideshare, marketplace and utility chains use well-known store-number formats (e.g. `WHOLEFDS MKT #`, `TRADER JOE S #... QPS`, `UBER *TRIP HELP.UBER.COM`, `LYFT *RIDE TUE 5PM`, `EBAY O*..`, `MTA*NYCT PAYGO`, `VENMO DES:PAYMENT ... CO ID:3264681992`, `DEPT EDUCATION DES:STUDENT LN`, `CHASE CREDIT CRD DES:AUTOPAY`) from general familiarity, not from a specific page; landlords, schools, nannies, friends and employers are fictional.

## Search and lookup pages consulted
- https://emma-app.com/who-charged-me/ (pages: netflix, spotify, audible, siriusxm, new-york-times, scribd, patreon, headspace, peloton, classpass, planet-fitness, dollar-shave-club, barkbox, ipsy, nordvpn, expressvpn, grammarly, canva, duolingo, noom, 1password, chewy, namecheap, godaddy, norton, mcafee, costco, hellofresh)
- https://digprjsurvey.amazon.com/csad/help/node/GSNBBJP63SM65UDB (Amazon: amzn.com/bill)
- https://help.novaapp.ai/en/articles/702885-how-to-recognize-a-charge-on-your-bank-statement (APPLE.COM/BILL)
- https://docs.stripe.com/statement-descriptors (prefix + suffix descriptor structure)
- https://explaincharges.com/planet-fitness-charge-on-bank-statement/ and https://yourbankstatementconverter.com/blog/what-does-planet-fitness-show-up-as-on-bank-statement/ (ABC Financial billing for Planet Fitness)
