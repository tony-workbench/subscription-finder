# Descriptor sources

All people, amounts, dates, account details and reference numbers in the CSV files are synthetic.
Descriptor strings below are the templates the generator (`catalog.py`) fills in; `{...}` marks parts that are randomised per row (store numbers, reference codes, city/state).
- **verbatim**: the string (ignoring `{...}` parts) appears exactly on the cited page.
- **adapted**: built from the format shown on the cited page (same prefix, phone number or URL), but not that exact string.
- **constructed**: no source checked; written to look like typical US descriptors. Made-up businesses (Summit Line Climbing, Lotus Room Yoga, Blue Heron Coffee, Golden Hour Bagels, Lupe's Taqueria, Brightwater Property Mgmt, all noise restaurants/shops) are always constructed.

Main lookup sources: Emma 'who charged me' pages (https://emma-app.com/who-charged-me/<merchant>), which list descriptor strings seen on real statements; merchant help pages (Amazon, Dropbox, Google, Apple community).

## 1Password
Sources: https://emma-app.com/who-charged-me/1password
- `1PASSWORD 8778877815 ON` (verbatim)
- `1PASSWORD TORONTO ON` (verbatim)
- `1PASSWORD FAMILIES TORONTO CAN` (verbatim)
- `1PASSWORD` (verbatim)

## Adobe Acrobat Pro
Sources: https://emma-app.com/who-charged-me/adobe
- `ADOBE  *ACROPRO SUBS 408-536-6000 CA` (adapted)
- `ADOBE ACROPRO SUBS` (verbatim)
- `ADOBE *ACROPRO SUBS` (adapted)

## Adobe Creative Cloud
Sources: https://emma-app.com/who-charged-me/adobe, https://bank-charge-explainer.vercel.app/descriptor/adobe-creative-cloud-408-536-6000
- `ADOBE *CREATIVE CLOUD 800-833-6687 CA` (adapted)
- `ADOBE CREATIVE CLOUD 408-536-6000 CA` (adapted)
- `ADOBE CREATIVE CL` (verbatim)
- `Adobe Inc 408-536-6000 CA` (adapted)

## Aldi
Sources: none (constructed)
- `ALDI {S5} {CITY} {ST}` (constructed)
- `ALDI {S5}` (constructed)
- `ALDI {S5} {City} {ST}` (constructed)

## AllTrails
Sources: none (constructed)
- `ALLTRAILS* ALLTRAILS.COM CA` (constructed)
- `ALLTRAILS SAN FRANCISCO CA` (constructed)

## Ally Auto
Sources: none (constructed)
- `ALLY ALLY PAYMT DES:ALLY PAYMT ID:{F9} INDN:{INDN} CO ID:{G10} PPD` (constructed)

## Amazon
Sources: https://digprjsurvey.amazon.com/csad/help/node/GSNBBJP63SM65UDB, https://bank-charge-explainer.vercel.app/descriptor/amzn-mktp-us
- `AMZN Mktp US*{A9}` (adapted)
- `Amazon.com*{A9}` (adapted)
- `AMZN Mktp US*{A9} Amzn.com/bill WA` (adapted)
- `AMAZON.COM*{A9} AMZN.COM/BILL WA` (adapted)

## Amazon Prime
Sources: https://digprjsurvey.amazon.com/csad/help/node/GSNBBJP63SM65UDB, https://emma-app.com/who-charged-me/amazon-prime
- `Amazon Prime*{A6}` (adapted)
- `AMAZON PRIME*{A6} Amzn.com/billWA` (adapted)
- `AMZ*Prime {A6}` (adapted)
- `AMZN PRIME MEMBER FEE` (adapted)

## Anytime Fitness
Sources: none (constructed)
- `ABC*ANYTIME FITNESS {S4}` (constructed)
- `ANYTIME FITNESS {CITY} {ST}` (constructed)
- `ABC*ANYTIME FITNESS` (constructed)
- `ANYTIME FITNESS DES:DUES ID:{F9} INDN:{INDN} CO ID:{G10} PPD` (constructed)

## Apple
Sources: https://discussions.apple.com/thread/256233826, https://discussions.apple.com/thread/6896509?page=2
- `APPLE.COM/BILL 866-712-7753 CA` (adapted)
- `APPLE.COM/BILL ONE APPLE PARK WAY 866-712-7753 CA` (adapted)
- `APL*ITUNES.COM/BILL 866-712-7753 CA` (adapted)
- `APPLE.COM/BILL CUPERTINO CA` (adapted)

## Audible
Sources: https://emma-app.com/who-charged-me/audible
- `Audible*{A6}` (adapted)
- `AUDIBLE ADBL.CO/BILL NJ` (adapted)
- `Audible*{A6} Amzn.com/bill NJ` (adapted)
- `AUDIBLE, ADBL.CO/BILL` (verbatim)

## Backblaze
Sources: none (constructed)
- `BACKBLAZE INC SAN MATEO CA` (constructed)
- `BACKBLAZE.COM` (constructed)
- `BACKBLAZE INC` (constructed)

## Blue Heron Coffee
Sources: none (constructed)
- `SQ *BLUE HERON COFFEE {City} {ST}` (constructed)
- `SQ *BLUE HERON COFFE` (constructed)
- `SQ *BLUE HERON COFFEE` (constructed)

## Bumble
Sources: https://emma-app.com/who-charged-me/bumble
- `BUMBLE / HELP BUMBLE.COM TX` (adapted)
- `BUMBLE HELP BUMBLE.COM TX` (adapted)
- `Bumble` (verbatim)

## ButcherBox
Sources: none (constructed)
- `BUTCHERBOX 855-981-8568 MA` (constructed)
- `BUTCHERBOX.COM BOSTON MA` (constructed)
- `BUTCHERBOX` (constructed)

## Calm
Sources: none (constructed)
- `CALM.COM SAN FRANCISCO CA` (constructed)
- `CALM* SUBSCRIPTION` (constructed)
- `CALM.COM` (constructed)

## Canva
Sources: https://emma-app.com/who-charged-me/canva
- `CANVA* {d5}-{d7} PALO ALTO CA` (adapted)
- `CANVA.COM 650-200-5679 CA` (verbatim)
- `CANVA* {d5}-{d7}` (adapted)
- `CANVA.COM 8778877815 CA` (verbatim)

## Cash App
Sources: none (constructed)
- `CASH APP*{PFIRST} {PINIT} OAKLAND CA` (constructed)
- `CASH APP*{PFIRST} {PINIT}` (constructed)
- `Cash App*{PFirst} {PINIT}` (constructed)

## Chevron
Sources: https://emma-app.com/who-charged-me/chevron
- `CHEVRON 0{S6}/CHEVRON {CITY}` (verbatim)
- `CHEVRON 0{S6}` (verbatim)
- `CHEVRON 0{S6} {CITY} {ST}` (verbatim)

## Chipotle
Sources: none (constructed)
- `CHIPOTLE {S4}` (constructed)
- `CHIPOTLE ONLINE {S4}` (constructed)
- `CHIPOTLE {S4} {CITY} {ST}` (constructed)
- `CHIPOTLE MEX GR ONLINE` (constructed)

## City Water Utilities
Sources: none (constructed)
- `PY *CITY OF {CITY} UTILITIES` (constructed)
- `PY *CITY OF {CITY} UTIL` (constructed)
- `CITY OF {CITY} UTILITIES {ST}` (constructed)

## ClassPass
Sources: none (constructed)
- `CLASSPASS* MEMBERSHIP NEW YORK NY` (constructed)
- `CLASSPASS* {d6} CLASSPASS.COM NY` (constructed)
- `CLASSPASS*MEMBERSHIP` (constructed)

## Clipper
Sources: none (constructed)
- `CLIPPER SERVICE CONCORD CA` (constructed)
- `CLIPPER CARD ADD VALUE` (constructed)
- `CLIPPER SVC {d6}` (constructed)

## Costco Membership
Sources: https://emma-app.com/who-charged-me/costco-membership
- `COSTCO *ANNUAL RENEWAL 800-774-2678 WA` (verbatim)
- `COSTCO MEMBERSHIP RENEWAL 1 800 774 2678` (verbatim)
- `COSTCO AUTO RENEWALS` (verbatim)

## Crunch Fitness
Sources: none (constructed)
- `ABC*CRUNCH FITNESS {CITY}` (constructed)
- `CRUNCH FITNESS {S4} {CITY} {ST}` (constructed)
- `ABC*CRUNCH FIT` (constructed)
- `CRUNCH FITNESS DES:CLUB DUES ID:{F9} INDN:{INDN} CO ID:{G10} PPD` (constructed)

## Crunchyroll
Sources: https://emma-app.com/who-charged-me/crunchyroll
- `CRI*CRUNCHYROLL MEMBER 415-503-9235 CA` (verbatim)
- `CRI*CRUNCHYROLL MEMB415-503-9235 CA` (verbatim)
- `PAYPAL *CRUNCHYROLL 402-935-7733 CA` (verbatim)
- `CRI*CRUNCHYROLL MEMBER` (verbatim)

## Discord Nitro
Sources: https://emma-app.com/who-charged-me/discord
- `DISCORD* NITRO MONTHLY` (adapted)
- `DISCORD SAN FRANCISCO CA` (verbatim)
- `Discord Inc` (verbatim)
- `DISCORD* NITRO YEARLY` (adapted)
- `DISCORD SAN FRANCISCO CA` (verbatim)

## Disney+
Sources: none (constructed)
- `DISNEY PLUS 888-905-7888 CA` (constructed)
- `DisneyPLUS 888-9057888 CA` (constructed)
- `DISNEY PLUS BURBANK CA` (constructed)
- `DISNEY PLUS` (constructed)

## DoorDash
Sources: https://emma-app.com/who-charged-me/doordash
- `DOORDASH*{REST}` (adapted)
- `DD *DOORDASH {REST}` (adapted)
- `DOORDASH*{REST} SAN FRANCISCO CA` (adapted)

## DoorDash DashPass
Sources: none (constructed)
- `DOORDASH DASHPASS SAN FRANCISCO CA` (constructed)
- `DoorDash*DashPass` (constructed)
- `DOORDASH*DASHPASS 855-973-1040 CA` (constructed)

## Dropbox
Sources: https://help.dropbox.com/billing/find-credit-card-charge, https://emma-app.com/who-charged-me/dropbox
- `DROPBOX*{A6}{d4}` (verbatim)
- `Dropbox db.tt/cchelp CA` (adapted)
- `DROPBOX 888-446-8396 CA` (verbatim)
- `PAYPAL *DROPBOX 402-935-7733 CA` (verbatim)
- `PAYPAL DES:INST XFER ID:DROPBOX INDN:{INDN} CO ID:PAYPALSI77 WEB` (adapted)

## Duke Energy
Sources: none (constructed)
- `DUKE-ENERGY PAYMENT 800-777-9898 NC` (constructed)
- `DUKE ENERGY DES:BILL PAY ID:{F10} INDN:{INDN} CO ID:1560000001 WEB` (constructed)
- `DUKE ENERGY DES:BILL PAY ID:{F10} INDN:{INDN} CO ID:1560000001 PPD` (constructed)

## Dunkin'
Sources: none (constructed)
- `DUNKIN #{S6} Q35 {CITY} {ST}` (constructed)
- `DUNKIN #{S6}` (constructed)
- `DD/BR #{S6} {CITY}` (constructed)

## EA Play
Sources: none (constructed)
- `EA *EA PLAY 650-628-1500 CA` (constructed)
- `ELECTRONIC ARTS*EA PLAY` (constructed)
- `EA *EA PLAY` (constructed)

## ExpressVPN
Sources: https://emma-app.com/who-charged-me/expressvpn
- `EXPRESSVPN.COM 310-601-8492 DE` (verbatim)
- `EXPRSVPN 310-6018492 DE` (verbatim)
- `EXPRESSVPN NEWARK DE` (verbatim)
- `EXPRSSVPN 310-6018492 DE` (verbatim)

## GoDaddy
Sources: https://emma-app.com/who-charged-me/godaddy
- `DNH*GODADDY.COM 480-5058855 AZ` (adapted)
- `GODADDY.COM 480-5058855 AZ` (adapted)
- `DNH*GODADDY#{d10}` (adapted)

## Golden Hour Bagels
Sources: none (constructed)
- `TST* GOLDEN HOUR BAGELS` (constructed)
- `TST* GOLDEN HOUR BAGELS - {CITY}` (constructed)
- `TST*GOLDEN HOUR BAGE` (constructed)

## Google One
Sources: https://emma-app.com/who-charged-me/google-one, https://support.google.com/googlepay/answer/7644142
- `GOOGLE *Google One` (verbatim)
- `GOOGLE *Google One 650-253-0000 CA` (adapted)
- `GOOGLE*GOOGLE ONE g.co/helppay#` (adapted)

## Grammarly
Sources: https://emma-app.com/who-charged-me/grammarly
- `GRAMMARLY CO*{A4}-{A4} SAN FANCISCO CA` (verbatim)
- `GRAMMARLY 888-318-6146 CA` (adapted)
- `PAYPAL *GRAMMARLY 888-318-6146 CA` (verbatim)
- `GRAMMARLY 888-318` (verbatim)

## H-E-B
Sources: none (constructed)
- `H-E-B #{S3} {CITY} {ST}` (constructed)
- `HEB ONLINE #{S3}` (constructed)
- `H-E-B #{S3}` (constructed)

## Headspace
Sources: none (constructed)
- `HEADSPACE.COM SANTA MONICA CA` (constructed)
- `HEADSPACE INC SANTA MONICA` (constructed)
- `HEADSPACE* SUBSCRIPTION` (constructed)

## Hinge
Sources: none (constructed)
- `HINGE APP HINGE.CO NY` (constructed)
- `HINGE*SUBSCRIPTION NEW YORK NY` (constructed)

## Hulu
Sources: https://emma-app.com/who-charged-me/hulu
- `HLU*HULU {d8}-U HULU.COM/BILL CA` (verbatim)
- `HLU*Hulu {d8}-U` (adapted)
- `HLU*HULU {d8}-U HULU.COM/BILLCA` (adapted)
- `PAYPAL *HULU 402-935-7733 CA` (verbatim)
- `PAYPAL DES:INST XFER ID:HULU INDN:{INDN} CO ID:PAYPALSI77 WEB` (adapted)

## Instacart+
Sources: none (constructed)
- `INSTACART+ MEMBERSHIP SAN FRANCISCO CA` (constructed)
- `INSTACART*SUBSCRIPTION 888-246-7822 CA` (constructed)
- `INSTACART+` (constructed)

## Kindle Unlimited
Sources: none (constructed)
- `Kindle Unltd*{A6}` (constructed)
- `KINDLE SVCS*{A6} 888-802-3080 WA` (constructed)
- `Kindle Svcs*{A6}` (constructed)

## Kroger
Sources: https://emma-app.com/who-charged-me/kroger
- `KROGER #{S3}` (verbatim)
- `KROGER #{S3} {CITY} {ST}` (verbatim)
- `KROGER CO {S3} {CITY} {ST}` (verbatim)
- `KROGER FUEL #{S4} {CITY} {ST}` (verbatim)

## LastPass
Sources: https://emma-app.com/who-charged-me/lastpass
- `LASTPASS.COM 703-712-8315 VA` (verbatim)
- `LASTPASS.COM FAIRFAX VA` (verbatim)
- `LASTPASS.COM 7037128315 MA` (verbatim)

## Libro.fm
Sources: none (constructed)
- `LIBRO.FM SEATTLE WA` (constructed)
- `LIBRO.FM` (constructed)
- `LIBRO FM AUDIOBOOKS` (constructed)

## Lotus Room Yoga
Sources: none (constructed)
- `LOTUS ROOM YOGA {CITY} {ST}` (constructed)
- `PY *LOTUS ROOM YOGA` (constructed)
- `LOTUS ROOM YOGA STUDIO` (constructed)

## Lupe's Taqueria
Sources: none (constructed)
- `TST* LUPE'S TAQUERIA - {CITY}` (constructed)
- `TST* LUPES TAQUERIA` (constructed)
- `TST*LUPE'S TAQUERIA` (constructed)

## Lyft
Sources: https://emma-app.com/who-charged-me/lyft
- `LYFT   *RIDE {DAY} {HR}PM` (adapted)
- `LYFT   *RIDE {DAY} {HR}AM` (adapted)
- `LYFT *RIDE` (adapted)
- `LYFT   *1 RIDE {MM}-{DD}` (adapted)

## MOHELA
Sources: none (constructed)
- `MOHELA DES:STUDNTLOAN ID:{F9} INDN:{INDN} CO ID:{G10} PPD` (constructed)
- `MOHELA DES:LOAN PMT ID:{F9} INDN:{INDN} CO ID:{G10} WEB` (constructed)

## MTA OMNY
Sources: none (constructed)
- `MTA*NYCT PAYGO NEW YORK NY` (constructed)
- `MTA*OMNY {d6}` (constructed)
- `MTA*NYCT PAYGO` (constructed)

## Malwarebytes
Sources: none (constructed)
- `MALWAREBYTES.COM SANTA CLARA CA` (constructed)
- `MALWAREBYTES INC` (constructed)

## Max
Sources: https://emma-app.com/who-charged-me/hbo-max
- `MAX.COM NEW YORK NY` (adapted)
- `HBO MAX 855-442-6629 NY` (adapted)
- `WarnerMedia*Max` (adapted)
- `HBO MAX` (verbatim)

## McAfee
Sources: https://emma-app.com/who-charged-me/mcafee
- `MCAFEE *MCAFEE.COM SAN JOSE CA` (adapted)
- `MCAFEE.COM SAN JOSE CA` (adapted)
- `McAfee.com mcafee.` (verbatim)

## Medium
Sources: none (constructed)
- `MEDIUM MONTHLY MEMBER` (constructed)
- `MEDIUM.COM SAN FRANCISCO CA` (constructed)
- `MEDIUM ANNUAL MEMBER` (constructed)
- `MEDIUM.COM SAN FRANCISCO CA` (constructed)

## Microsoft 365
Sources: https://emma-app.com/who-charged-me/microsoft
- `MICROSOFT*MICROSOFT 365 P MSBILL.INFO WA` (adapted)
- `MSBILL.INFO WA` (verbatim)
- `Microsoft*Microsoft 365 msbill.info WA` (adapted)
- `MICROSOFT*STORE MSBILL.INFO WA` (adapted)

## Mr. Cooper
Sources: none (constructed)
- `MR. COOPER DES:MORTGAGE ID:{F9} INDN:{INDN} CO ID:{G10} PPD` (constructed)
- `MRCOOPER DES:WEB PMTS ID:{F9} INDN:{INDN} CO ID:{G10} WEB` (constructed)

## Netflix
Sources: https://emma-app.com/who-charged-me/netflix
- `NETFLIX.COM` (adapted)
- `NETFLIX.COM 866-579-7172 CA` (adapted)
- `Netflix.com 408-724-9160 CA` (adapted)
- `NETFLIX.COM LOS GATOS CA` (adapted)
- `PAYPAL *NETFLIX.COM 402-935-7733 CA` (adapted)
- `PAYPAL DES:INST XFER ID:NETFLIX.COM INDN:{INDN} CO ID:PAYPALSI77 WEB` (adapted)

## New York Times
Sources: https://emma-app.com/who-charged-me/new-york-times
- `NYTDIGITALSUBSCRIPTION 800-698-4637 NY` (verbatim)
- `NEW YORK TIMES DIGITAL 800-698-4637 NY` (verbatim)
- `NYTimes*NYTimes Sub` (adapted)
- `NEW YORK TIMES DIGI800-698-4637 NY` (verbatim)

## Nintendo Switch Online
Sources: https://emma-app.com/who-charged-me/nintendo
- `NINTENDO DIGITAL 800-255-3700 WA` (verbatim)
- `NINTENDO CB{d9} 800-255-3700 WA` (adapted)
- `NINTENDO.COM` (verbatim)

## NordVPN
Sources: https://emma-app.com/who-charged-me/nordvpn
- `NORDVPN.COM NEW YORK CITY NY` (adapted)
- `NORDVPN COM CHEYENNE WY` (verbatim)
- `NORDVPN.COM` (verbatim)

## Norton
Sources: https://emma-app.com/who-charged-me/norton
- `NORTON *NP{d10} NORTON.COM/CC AZ` (adapted)
- `NORTON *SOFTWARE NORTON.COM/CC` (adapted)
- `NORTON *NP{d8}` (verbatim)

## Notion
Sources: https://emma-app.com/who-charged-me/notion
- `NOTION LABS, INC. NOTION.SO CA` (adapted)
- `NOTION.SO SAN FRANCISCO` (verbatim)
- `NOTION SO SAN FRANCISCO CA` (verbatim)
- `Notion Labs Inc.` (verbatim)

## PG&E
Sources: none (constructed)
- `PG&E/EZ-PAY 800-743-5000 CA` (constructed)
- `PGANDE WEB ONLINE` (constructed)
- `PG&E/EZ-PAY` (constructed)
- `PGANDE DES:WEB ONLINE ID:{F10} INDN:{INDN} CO ID:9150000001 WEB` (constructed)

## Paramount+
Sources: none (constructed)
- `PARAMOUNT+ 8882745343 CA` (constructed)
- `CBS INTERACTIVE*PARAMOUNT+` (constructed)
- `Paramount+ paramountplus.com` (constructed)
- `PARAMOUNT PLUS` (constructed)

## ParkMobile
Sources: none (constructed)
- `PARKMOBILE 877-727-5718 GA` (constructed)
- `PARKMOBILE-{d2}` (constructed)
- `PARKMOBILE` (constructed)

## Patreon
Sources: https://emma-app.com/who-charged-me/patreon
- `PATREON* MEMBERSHIP SAN FRANCISCO CA` (verbatim)
- `VISIT PATREON.COM/INFO 8778877815 CA` (verbatim)
- `PATREON* MEMBERSHI` (verbatim)
- `PATREON.COM 415-861-1894 CA` (verbatim)

## Peacock
Sources: none (constructed)
- `PEACOCKTV 8882216767 NY` (constructed)
- `NBCUNIVERSAL*PEACOCK NEW YORK NY` (constructed)
- `PEACOCK PREMIUM NEW YORK NY` (constructed)

## Peloton
Sources: https://emma-app.com/who-charged-me/peloton
- `PELOTON 866-679-9129 NY` (verbatim)
- `PELOTON* MEMBERSHIP NEW YORK NY` (adapted)
- `PELOTON NEW YORK CITY NY` (verbatim)

## Planet Fitness
Sources: https://emma-app.com/who-charged-me/planet-fitness
- `ABC*PLANET FITNESS` (verbatim)
- `{S4} PLANET FITNESS {CITY} {ST}` (verbatim)
- `PLANET FIT CLUB FEES` (verbatim)
- `ABC*{S4} PLANET FITNESS` (adapted)
- `PLANET FIT DES:CLUB FEES ID:{F9} INDN:{INDN} CO ID:1710602737 PPD` (adapted)
- `PLANET FIT DES:CLUB FEES ID:{F9} INDN:{INDN} CO ID:1710602737 PPD` (adapted)

## PlayStation Plus
Sources: https://emma-app.com/who-charged-me/playstation-network
- `PLAYSTATION SONYENTERT   800-345-7669 CA` (verbatim)
- `PlayStation Network 800-345-7669 CA` (adapted)
- `PLAYSTATIONNETWORK INTERNET` (verbatim)
- `SONY INTERACTIVE ENTERTAIN` (adapted)

## Publix
Sources: none (constructed)
- `PUBLIX #{S4}` (constructed)
- `PUBLIX SUPER MAR {S4} {CITY} {ST}` (constructed)
- `PUBLIX #{S4} {CITY} {ST}` (constructed)

## Rent (Zelle to landlord)
Sources: none (constructed)
- `Zelle payment to {PERSON} for "rent"; Conf# {a10}` (constructed)
- `Zelle payment to {PERSON} Conf# {a10}` (constructed)
- `Zelle payment to {PERSON} for "{MON} rent"; Conf# {a10}` (constructed)

## Rocket Mortgage
Sources: none (constructed)
- `ROCKET MORTGAGE DES:MTG PYMT ID:{F9} INDN:{INDN} CO ID:{G10} PPD` (constructed)
- `ROCKET MORTGAGE DES:MORTG PMT ID:{F9} INDN:{INDN} CO ID:{G10} WEB` (constructed)

## Safeway
Sources: none (constructed)
- `SAFEWAY #{S4}` (constructed)
- `SAFEWAY {S4} {CITY} {ST}` (constructed)
- `SAFEWAY #{S4} {CITY} {ST}` (constructed)

## Sam's Club Membership
Sources: https://emma-app.com/who-charged-me/sams-club
- `SAMS CLUB MEMBERSHIP RENEWAL` (adapted)
- `SAMSCLUB #{S4} MEMBERSHIP` (adapted)
- `SAM'S CLUB MEMBERSHIP 888-746-7726 AR` (adapted)

## Shell
Sources: none (constructed)
- `SHELL OIL 57444{S6} {CITY} {ST}` (constructed)
- `SHELL OIL 57444{S6}` (constructed)
- `SHELL SERVICE STATION {CITY} {ST}` (constructed)

## SiriusXM
Sources: https://emma-app.com/who-charged-me/siriusxm
- `SXM*SIRIUSXM.COM/ACCT 888-635-5144 NY` (verbatim)
- `SXM*SIRIUSXM.COM/A` (verbatim)
- `SIRIUSXM.COM/ACCT 888-635-5144 NY` (verbatim)
- `SXM*SIRIUSXM.CO          888-635-5144 NY` (verbatim)

## Spotify
Sources: https://emma-app.com/who-charged-me/spotify, https://www.brex.com/tools/charge-finder/spotify
- `Spotify USA` (adapted)
- `SPOTIFY USA` (adapted)
- `SPOTIFY*USA-SUBS 877-778-1161 NY` (adapted)
- `Spotify USA 646-8375380 NY` (adapted)
- `PAYPAL *SPOTIFY 402-935-7733 CA` (adapted)
- `PAYPAL DES:INST XFER ID:SPOTIFY INDN:{INDN} CO ID:PAYPALSI77 WEB` (adapted)

## Squarespace
Sources: https://emma-app.com/who-charged-me/squarespace
- `SQUARESPACE INC. 6465803456 NY` (verbatim)
- `SQSP* INV{d8} NEW YORK NY` (adapted)
- `SQUARESPACE INC. SQUARESPACE.C NY` (verbatim)
- `SQUARESPACE INC.         646-580-3456 NY` (verbatim)

## Starbucks
Sources: https://emma-app.com/who-charged-me/starbucks
- `STARBUCKS STORE {S5} {CITY} {ST}` (adapted)
- `STARBUCKS {S5} {CITY}` (verbatim)
- `STARBUCKS STORE {S5}` (adapted)
- `STARBUCKS CARD RELOAD` (adapted)

## Strava
Sources: none (constructed)
- `STRAVA.COM SAN FRANCISCO CA` (constructed)
- `STRAVA* SUBSCRIPTION` (constructed)
- `STRAVA INC` (constructed)

## Substack
Sources: none (constructed)
- `SUBSTACK* THE SLOW READ` (constructed)
- `SUBSTACK SAN FRANCISCO CA` (constructed)
- `SUBSTACK*THE SLOW READ` (constructed)

## Summit Line Climbing
Sources: none (constructed)
- `SQ *SUMMIT LINE CLIMBING {CITY} {ST}` (constructed)
- `SQ *SUMMIT LINE CLIMBI` (constructed)
- `SUMMIT LINE CLIMB {d7}` (constructed)
- `SUMMIT LINE CLIMB DES:MEMBERSHIP ID:{F8} INDN:{INDN} CO ID:{G10} WEB` (constructed)

## Sweetgreen
Sources: https://emma-app.com/who-charged-me/sweetgreen
- `SWEETGREEN {AB3} {CITY} {ST}` (verbatim)
- `SWEETGREEN{d4}` (verbatim)
- `SWEETGREEN {AB3}` (verbatim)
- `SWEETGR` (verbatim)

## Target
Sources: none (constructed)
- `TARGET 000{S5} {CITY} {ST}` (constructed)
- `TARGET.COM  *` (constructed)
- `TARGET 000{S5}` (constructed)

## Tinder
Sources: https://emma-app.com/who-charged-me/tinder
- `TINDER GOTINDER.COM TX` (adapted)
- `Tinder gotinder.com/help TX` (adapted)
- `TINDER*{A4}{d4} GOTINDER.COM` (adapted)

## Toyota Financial Services
Sources: none (constructed)
- `TOYOTA FINANCIAL DES:TFS PMT ID:{F9} INDN:{INDN} CO ID:{G10} WEB` (constructed)
- `TOYOTA MOTOR CRED DES:AUTO PYMT ID:{F9} INDN:{INDN} CO ID:{G10} PPD` (constructed)

## Trader Joe's
Sources: https://emma-app.com/who-charged-me/trader-joes
- `TRADER JOE'S #{S3} QPS {CITY} {ST}` (verbatim)
- `TRADER JOE'S # {S3} {CITY} {ST}` (verbatim)
- `TRADER JOE'S #{S3} QPS` (verbatim)
- `TRADER JOE'S` (verbatim)

## Uber
Sources: https://emma-app.com/who-charged-me/uber
- `UBER   *TRIP HELP.UBER.COM CA` (adapted)
- `UBER *TRIP {A4} HELP.UBER.COM` (adapted)
- `UBER   *TRIP` (adapted)
- `UBER *TRIP HELP.UBER.COM CA` (adapted)

## Uber One
Sources: none (constructed)
- `UBER *ONE MEMBERSHIP HELP.UBER.COM CA` (constructed)
- `UBER* ONE 8005928996 CA` (constructed)
- `UBER *ONE` (constructed)

## Venmo
Sources: https://emma-app.com/who-charged-me/venmo
- `VENMO DES:PAYMENT ID:{d10} INDN:{INDN} CO ID:5264681992 WEB` (adapted)
- `VENMO DES:PAYMENT ID:{d10} INDN:{INDN} CO ID:5264681992 PPD` (adapted)

## Wall Street Journal
Sources: none (constructed)
- `WSJ DIGITAL 800-568-7625 MA` (constructed)
- `DOW JONES & CO 800-568-7625 NJ` (constructed)
- `WSJ*SUBSCRIPTION` (constructed)

## Walmart+
Sources: none (constructed)
- `WMT PLUS {MON} {YYYY} BENTONVILLE AR` (constructed)
- `WALMART+ MEMBERSHIP 800-925-6278 AR` (constructed)
- `WMT PLUS {MON} {YYYY}` (constructed)

## Whole Foods
Sources: https://emma-app.com/who-charged-me/whole-foods-market
- `WHOLEFDS {AB3} #{S5}` (verbatim)
- `WHOLEFDS {AB3} {S3} {CITY} {ST}` (verbatim)
- `WHOLE FOODS MARKET #{S5}` (adapted)
- `WHOLEFDS {AB3} #{S5} {CITY} {ST}` (verbatim)

## Xbox Game Pass
Sources: https://emma-app.com/who-charged-me/microsoft
- `MICROSOFT*XBOX MSBILL.INFO WA` (adapted)
- `Microsoft*Xbox Game Pass msbill.info WA` (adapted)
- `XBOX GAME PASS MSBILL.INFO` (adapted)
- `MICROSOFT *XB MSBILL.INFO WA` (adapted)

## YouTube Premium
Sources: https://emma-app.com/who-charged-me/youtube-premium, https://support.google.com/youtube/answer/9971763
- `GOOGLE *YouTubePremium g.co/helppay#CA` (adapted)
- `GOOGLE *YOUTUBE PREMIU G.CO/HELPPAY#` (adapted)
- `GOOGLE *YouTube 855-492-5538 CA` (adapted)
- `GOOGLE *YOUTUBEPRE` (verbatim)

## Zelle to friend
Sources: none (constructed)
- `Zelle payment to {PERSON} Conf# {a10}` (constructed)
- `Zelle payment to {PERSON} for "{MEMO}"; Conf# {a10}` (constructed)

## Format conventions
- Bank of America checking descriptor forms (`CHECKCARD MMDD ... <23-digit ref> RECURRING`, `PURCHASE MMDD ...`, ACH `... DES:... ID:... INDN:... CO ID:... PPD/WEB`) follow the examples on https://emma-app.com/who-charged-me/hulu (e.g. `CHECKCARD 0813 HLU*HULU 98557511 HULU.COM/BILLCA ... RECURRING`) and the PayPal ACH lines (`... INST XFER ... PAYPALSI77`) on the same page and https://emma-app.com/who-charged-me/dropbox.
- Zelle, Venmo, payroll, ATM and check lines are constructed in the usual BofA style.
