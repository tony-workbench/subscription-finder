#!/usr/bin/env python3
"""Generate synthetic labelled bank/card statements + truth.json.

All people, accounts, amounts and small businesses are fictional.
Run: python3 generate.py   (writes into this script's folder)
"""
import csv, io, json, math, os, random, string, calendar
import datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
R = random.Random(52202)

# --------------------------------------------------------------- helpers
ALNUM = string.ascii_uppercase + string.digits


def rnd(chars, n):
    return "".join(R.choice(chars) for _ in range(n))


def fill(tpl, fixed, ctx):
    """{R8}=random alnum per charge, {D6}=random digits per charge,
    {S4}=digits fixed per series, {CITY},{ST},{CITY3},{SHOP},{DAY}."""
    out, i = [], 0
    while i < len(tpl):
        if tpl[i] == "{":
            j = tpl.index("}", i)
            key = tpl[i + 1:j]
            if key in ctx:
                out.append(ctx[key])
            elif key[0] == "R":
                out.append(rnd(ALNUM, int(key[1:])))
            elif key[0] == "D":
                out.append(rnd(string.digits, int(key[1:])))
            elif key[0] == "S":
                if key not in fixed:
                    fixed[key] = rnd(string.digits, int(key[1:]))
                out.append(fixed[key])
            else:
                raise KeyError(key)
            i = j + 1
        else:
            out.append(tpl[i]); i += 1
    return "".join(out)


def add_months(y, m, k):
    t = y * 12 + (m - 1) + k
    return t // 12, t % 12 + 1


def mdate(y, m, day):
    last = calendar.monthrange(y, m)[1]
    return dt.date(y, m, max(1, min(day, last)))


def f2(x):
    return "%.2f" % x


def money_th(x):
    s = "{:,.2f}".format(abs(x))
    return ("-" if x < 0 else "") + s


# --------------------------------------------------------------- people
PEOPLE = [
    ("Marisol", "Quintero", "Tucson", "AZ"), ("Devon", "Achterberg", "Portland", "OR"),
    ("Priya", "Ramaswami", "Columbus", "OH"), ("Tobias", "Wren", "Asheville", "NC"),
    ("Keiko", "Hollander", "Sacramento", "CA"), ("Andre", "Fontaine", "Baton Rouge", "LA"),
    ("Linnea", "Bergqvist", "Minneapolis", "MN"), ("Rafael", "Okonjo", "Houston", "TX"),
    ("Hazel", "Pemberton", "Burlington", "VT"), ("Jonah", "Castellano", "Denver", "CO"),
    ("Ines", "Vukovic", "Pittsburgh", "PA"), ("Malik", "Desrosiers", "Atlanta", "GA"),
    ("Clara", "Abernathy", "Boise", "ID"), ("Soren", "Lindqvist", "Madison", "WI"),
    ("Yara", "Haddad", "Dearborn", "MI"), ("Felix", "Moreau", "Richmond", "VA"),
    ("Nadia", "Petrenko", "Brooklyn", "NY"), ("Owen", "Kalani", "Honolulu", "HI"),
    ("Beatriz", "Salgado", "Miami", "FL"), ("Gideon", "Thorne", "Omaha", "NE"),
    ("Talia", "Brennan", "Providence", "RI"), ("Mateo", "Arriaga", "Albuquerque", "NM"),
    ("Freya", "Calloway", "Spokane", "WA"), ("Darius", "Ellsworth", "Nashville", "TN"),
    ("Ruth", "Okafor", "Raleigh", "NC"), ("Caspian", "Holt", "Salt Lake City", "UT"),
    ("Mina", "Sorensen", "Chicago", "IL"), ("Elliot", "Varga", "Cleveland", "OH"),
    ("Paloma", "Reyes", "San Antonio", "TX"), ("Wesley", "Tran", "Seattle", "WA"),
    ("Ingrid", "Halvorsen", "Anchorage", "AK"), ("Theo", "Marchetti", "Boston", "MA"),
    ("Amara", "Nwosu", "Charlotte", "NC"), ("Lucan", "Ferreira", "Oakland", "CA"),
]
OTHER_NAMES = ["MARGARET OKAFOR", "DANIEL REYES", "KEVIN TRUONG", "SOFIA LINDGREN", "AARON BLUM",
               "LUCY ZHANG", "MARCUS HALE", "JENNA PRICE", "OMAR FARID", "HANNAH COLE",
               "BRIAN ESTES", "CHLOE BAPTISTE", "VICTOR NAKAMURA", "ROSA DELGADO", "ETHAN GRAY"]

# --------------------------------------------------------------- catalogs
# monthly-capable subscriptions: (name, family, category, prices, descriptors, local?, tokens)
# tokens: case-insensitive substrings that identify this merchant in every descriptor variant
def S(name, fam, cat, prices, descs, local=False, tokens=None, pp=None):
    return dict(name=name, fam=fam, cat=cat, prices=prices, descs=descs, local=local,
                tokens=tokens or [name.upper()], pp=pp)

MONTHLY = [
    S("Netflix", "netflix", "Entertainment", [7.99, 15.49, 17.99, 24.99],
      ["NETFLIX.COM", "NETFLIX.COM 866-579-7172 CA", "Netflix.com Los Gatos CA", "NETFLIX.COM NETFLIX.COM CA"]),
    S("Spotify", "spotify", "Entertainment", [10.99, 11.99, 16.99],
      ["SPOTIFY USA", "Spotify USA 877-7781161 NY", "SPOTIFY P{R9}", "DM*SPOTIFY", "SPOTIFY USA INC"], pp="SPOTIFYUSAI"),
    S("Hulu", "hulu", "Entertainment", [7.99, 9.99, 17.99],
      ["HLU*HULU {D10} HULU.COM/BILLCA", "HULU 877-8244858 CA", "HULU.COM/BILL", "Hulu {D10} Santa Monica CA"], tokens=["HULU"]),
    S("Disney+", "disney", "Entertainment", [7.99, 9.99, 13.99],
      ["DISNEY PLUS 888-905-7888 CA", "DISNEYPLUS BURBANK CA", "DISNEY PLUS BURBANK CA"], tokens=["DISNEY"]),
    S("Apple iCloud+", "apple", "Bills & Utilities", [0.99, 2.99, 9.99],
      ["APPLE.COM/BILL 866-712-7753 CA", "APPLE.COM/BILL", "APPLE.COM/BILL ONE APPLE PARK WAY CA"], tokens=["APPLE.COM/BILL"]),
    S("YouTube Premium", "google", "Entertainment", [11.99, 13.99, 22.99],
      ["GOOGLE *YouTubePremium g.co/helppay#", "GOOGLE*YouTube Premium", "GOOGLE *YOUTUBE PREMIU G.CO/HELPPAY"], tokens=["YOUTUBE"]),
    S("Google One", "google", "Bills & Utilities", [1.99, 2.99, 9.99],
      ["GOOGLE *Google One", "GOOGLE *Google One g.co/helppay#", "GOOGLE*GOOGLE ONE"], tokens=["GOOGLE ONE"]),
    S("Amazon Prime", "amazon", "Shopping", [14.99],
      ["Amazon Prime*{R6} Amzn.com/bill WA", "AMAZON PRIME*{R9}", "AMZN PRIME*{R6}"], tokens=["PRIME"]),
    S("Microsoft 365", "microsoft", "Bills & Utilities", [6.99, 9.99, 12.99],
      ["Microsoft*Microsoft 365 P msbill.info WA", "MSFT * E0{R9}", "MICROSOFT*MICROSOFT 365 MSBILL.INFO WA"], tokens=["MICROSOFT", "MSFT"]),
    S("Adobe Creative Cloud", "adobe", "Professional Services", [22.99, 54.99, 59.99],
      ["ADOBE *CREATIVE CLD 800-833-6687 CA", "ADOBE  *CREATIVE CLD", "ADOBE *ADOBE 408-536-6000 CA"], tokens=["ADOBE"]),
    S("Dropbox", "dropbox", "Bills & Utilities", [9.99, 11.99, 19.99],
      ["DROPBOX*{R12} DROPBOX.COM CA", "Dropbox*{D7} San Francisco CA", "DROPBOX {R6}"], tokens=["DROPBOX"], pp="DROPBOXINC"),
    S("Patreon", "patreon", "Entertainment", [3.00, 5.00, 7.00, 10.00],
      ["PATREON* MEMBERSHIP", "CKO Patreon* Membership", "PAYPAL *PATREON IN"], tokens=["PATREON"], pp="PATREON"),
    S("Planet Fitness", "planetfitness", "Health & Wellness", [10.00, 15.00, 24.99],
      ["PLANET FIT CLUB FEES", "ABC*PLANET FITNESS 888-8278262 NH", "PLANET FITNESS {S4} {CITY} {ST}"], tokens=["PLANET FIT"]),
    S("ChatGPT Plus", "openai", "Professional Services", [20.00],
      ["OPENAI *CHATGPT SUBSCR", "OPENAI *CHATGPT SUBSCR +14158799686 US", "OPENAI*CHATGPT"], tokens=["CHATGPT"]),
    S("Peacock", "peacock", "Entertainment", [5.99, 7.99, 10.99],
      ["PEACOCK {R8} PREMIUM", "PEACOCKTV 888-4880050 NY", "Peacock TV LLC NEW YORK NY"], tokens=["PEACOCK"]),
    S("Paramount+", "paramount", "Entertainment", [5.99, 7.99, 11.99],
      ["PARAMOUNT+ {D9} CA", "PARAMOUNT PLUS 888-274-5343 NY", "CBS INTERACTIVE PARAMOUNT+"], tokens=["PARAMOUNT"]),
    S("Max", "max", "Entertainment", [9.99, 16.99],
      ["MAX.COM 855-4421624 NY", "WBD*MAX.COM {R6} NEW YORK NY", "HBO MAX.COM NY"], tokens=["MAX.COM"]),
    S("Audible", "amazon", "Entertainment", [7.95, 14.95],
      ["Audible*{R6} Amzn.com/billNJ", "AUDIBLE*{R9}", "AUDIBLE US ADBL.CO/PYMT NJ"], tokens=["AUDIBLE"]),
    S("Kindle Unlimited", "amazon", "Entertainment", [11.99],
      ["Kindle Unltd*{R6}", "AMAZON DIGITAL*KINDLE UNLTD", "KINDLE SVCS*{R8}"], tokens=["KINDLE"]),
    S("Duolingo", "duolingo", "Education", [6.99, 12.99],
      ["DUOLINGO, INC. PITTSBURGH PA", "DUOLINGO {R8}", "Duolingo Inc 412-555-0110 PA"], tokens=["DUOLINGO"]),
    S("New York Times", "nyt", "Entertainment", [4.00, 17.00, 25.00],
      ["NYTIMES*NYTIMES SUBSCR NY", "NYT*SUBSCRIPTION 800-698-4637 NY", "NYTIMES*DIGITAL {R6}"], tokens=["NYTIMES", "NYT*"]),
    S("Wall Street Journal", "dowjones", "Entertainment", [38.99],
      ["WSJ DIGITAL 800-568-7625 NJ", "DOW JONES*WSJ SUBSCR", "WSJ*DIGITAL {R6}"], tokens=["WSJ"]),
    S("Grammarly", "grammarly", "Professional Services", [12.00, 30.00],
      ["GRAMMARLY CO* {R8}", "GRAMMARLY.COM SAN FRANCISCO CA", "Grammarly Inc"], tokens=["GRAMMARLY"]),
    S("Canva", "canva", "Professional Services", [12.99, 14.99],
      ["CANVA* {R8} SURRY HILLS", "CANVA PTY LTD", "CANVA* I{D9}"], tokens=["CANVA"]),
    S("Notion", "notion", "Professional Services", [10.00, 12.00],
      ["NOTION LABS, INC.", "NOTION.SO {R6} SAN FRANCISCO", "NOTION LABS INC NOTION.SO CA"], tokens=["NOTION"]),
    S("GitHub", "github", "Professional Services", [4.00, 10.00],
      ["GITHUB, INC.", "GITHUB.COM {R6} SAN FRANCISCO CA", "GITHUB INC GITHUB.COM CA"], tokens=["GITHUB"]),
    S("Headspace", "headspace", "Health & Wellness", [12.99],
      ["HEADSPACE.COM SANTA MONICA CA", "HEADSPACE INC {R6}", "HEADSPACE* SUBSCRIPTION"], tokens=["HEADSPACE"]),
    S("Peloton", "peloton", "Health & Wellness", [12.99, 24.00, 44.00],
      ["PELOTON* MEMBERSHIP", "PELOTON {D10} NEW YORK NY", "ONEPELOTON.COM NY"], tokens=["PELOTON", "ONEPELOTON"]),
    S("Squarespace", "squarespace", "Professional Services", [16.00, 23.00],
      ["SQSP* WEBSIT#{D9} NEW YORK NY", "SQUARESPACE INC.", "SQSP* INV{D8}"], tokens=["SQSP", "SQUARESPACE"]),
    S("SiriusXM", "sirius", "Entertainment", [10.99, 17.99],
      ["SIRIUSXM*{D10}", "SIRIUS XM RADIO INC 888-539-7474 NY", "SIRIUSXM.COM/ACCT"], tokens=["SIRIUS"]),
    S("Uber One", "uber", "Travel", [9.99],
      ["UBER *ONE HELP.UBER.COM", "UBER* ONE MEMBERSHIP", "UBER *ONE {R6}"], tokens=["UBER"]),
    S("DashPass", "doordash", "Food & Drink", [9.99],
      ["DOORDASH DASHPASS SAN FRANCISCO", "DD *DASHPASS {R6}", "DOORDASH*DASHPASS CA"], tokens=["DASHPASS"]),
    S("Instacart+", "instacart", "Groceries", [9.99],
      ["INSTACART+ SUBSCRIPTION", "IC* INSTACART+ MEMBERSHIP", "INSTACART*SUBSCRIPTION SAN FRANCISCO"], tokens=["INSTACART"]),
    S("Dollar Shave Club", "dsc", "Personal", [10.00, 15.00],
      ["DOLLAR SHAVE CLUB 310-975-8528", "DSC*DOLLAR SHAVE CLUB CA", "DOLLARSHAVECLUB.COM"], tokens=["SHAVE CLUB", "DOLLARSHAVE"]),
    S("ClassPass", "classpass", "Health & Wellness", [49.00, 79.00],
      ["CLASSPASS* {R8}", "CLASSPASS INC NEW YORK NY", "CLASSPASS.COM NY"], tokens=["CLASSPASS"]),
    S("ABCmouse", "abcmouse", "Education", [12.99],
      ["ABCMOUSE.COM {D10} CA", "AOFL*ABCMOUSE", "ABCMOUSE EARLY LEARNING"], tokens=["ABCMOUSE"]),
    S("KiwiCo", "kiwico", "Education", [24.95, 29.95],
      ["KIWICO, INC. {D6} CA", "KIWICO*SUBSCRIPTION", "KIWICO INC 855-546-4269"], tokens=["KIWICO"]),
    S("BarkBox", "bark", "Personal", [35.00, 29.00],
      ["BARKBOX* {R6}", "BARK*BARKBOX NY", "BARKBOX.COM NEW YORK NY"], tokens=["BARKBOX", "BARK*"]),
    S("1Password", "1password", "Professional Services", [2.99, 4.99],
      ["1PASSWORD TORONTO ON", "AGILEBITS*1PASSWORD", "1PASSWORD.COM {R6}"], tokens=["1PASSWORD"]),
    S("Backblaze", "backblaze", "Professional Services", [7.00, 9.00],
      ["BACKBLAZE INC SAN MATEO CA", "BACKBLAZE.COM {R6}", "BACKBLAZE B2/PERSONAL"], tokens=["BACKBLAZE"]),
    S("Mister Car Wash", "mistercw", "Automotive", [29.99, 39.99],
      ["MISTER CAR WASH #{S3}", "MISTER CAR WASH UWC {CITY} {ST}", "MISTERCARWASH UNLTD"], tokens=["MISTER"]),
    # ---------- local / niche / invented
    S("Crux Collective Climbing", "crux", "Health & Wellness", [79.00, 95.00],
      ["SQ *CRUX COLLECTIVE CLIMB", "CRUX COLLECTIVE {S4} {CITY} {ST}", "ROCKGYMPRO*CRUX COLLECTIV"], True, ["CRUX COLLECTIV"]),
    S("Sunroom Yoga", "sunroom", "Health & Wellness", [99.00, 119.00],
      ["MINDBODY*SUNROOM YOGA", "SUNROOM YOGA STUDIO {CITY} {ST}", "SQ *SUNROOM YOGA"], True, ["SUNROOM YOGA"]),
    S("Ironworks Barbell", "ironworks", "Health & Wellness", [65.00, 89.00],
      ["ABC*IRONWORKS BARBELL", "IRONWORKS BARBELL CLUB {CITY}", "ABC*IRONWORKS BARBELL {S4}"], True, ["IRONWORKS"]),
    S("Northside Boxing Club", "nsboxing", "Health & Wellness", [129.00, 109.00],
      ["CLUBREADY*NORTHSIDE BOXNG", "NORTHSIDE BOXING 773-555-0142", "NORTHSIDE BOXING CLUB {ST}"], True, ["NORTHSIDE BOX"]),
    S("Pedal House Cycling", "pedalhouse", "Health & Wellness", [140.00, 59.00],
      ["PEDAL HOUSE CYCLING STUDIO", "SQ *PEDAL HOUSE", "SQ *PEDAL HOUSE {CITY} {ST}"], True, ["PEDAL HOUSE"]),
    S("Hearth Pilates", "hearth", "Health & Wellness", [149.00, 175.00],
      ["SQ *HEARTH PILATES", "HEARTH PILATES MEMBERSHIP", "MINDBODY*HEARTH PILATES"], True, ["HEARTH PILATES"]),
    S("Brewhaus Coffee Club", "brewhaus", "Food & Drink", [22.00, 26.50],
      ["SP BREWHAUS COFFEE", "SP * BREWHAUS COFFEE CLUB", "BREWHAUSCOFFEE.COM {ST}"], True, ["BREWHAUS"]),
    S("Cardinal Roasters Subscription", "cardinal", "Food & Drink", [18.00, 34.00],
      ["CARDINAL ROASTERS SUBSCR", "SP CARDINALROASTERS", "SP CARDINAL ROASTERS {ST}"], True, ["CARDINAL ROAST", "CARDINALROAST"]),
    S("Vino del Sol Wine Club", "vinodelsol", "Food & Drink", [64.00, 89.00],
      ["VINO DEL SOL WINE CLUB", "VDS*VINO DEL SOL SHIP {D5}", "VINODELSOL WINERY SONOMA CA"], True, ["VINO DEL SOL", "VINODELSOL"]),
    S("Two Rivers Cellars Club", "tworivers", "Food & Drink", [52.00, 75.00],
      ["TWO RIVERS CELLARS CLUB", "TWO RIVERS CELLARS {D6} WA", "SQ *TWO RIVERS CELLARS"], True, ["TWO RIVERS CELL"]),
    S("Little Pan Meal Kits", "littlepan", "Groceries", [59.94, 69.96],
      ["LITTLE PAN MEALS {R6}", "LITTLEPAN.COM SUBSCRIPTION", "LITTLE PAN MEAL KITS NY"], True, ["LITTLE PAN", "LITTLEPAN"]),
    S("Green Fork Prep Co", "greenfork", "Groceries", [119.00, 139.00],
      ["GREEN FORK PREP CO", "SQ *GREEN FORK PREP", "GREEN FORK PREP {CITY} {ST}"], True, ["GREEN FORK"]),
    S("Happy Tails Pet Food Autoship", "happytails", "Personal", [48.99, 62.50],
      ["HAPPYTAILS*AUTOSHIP", "SP HAPPY TAILS PET FOOD", "HAPPY TAILS PET SUPPLY 503-555-0188"], True, ["HAPPY TAILS", "HAPPYTAILS"]),
    S("Kibble Kitchen Fresh", "kibblekitchen", "Personal", [84.00, 96.00],
      ["KIBBLE KITCHEN* PLAN {R5}", "KIBBLEKITCHEN.COM NY", "KIBBLE KITCHEN FRESH DOG"], True, ["KIBBLE KITCHEN", "KIBBLEKITCHEN"]),
    S("Bundle Bee Diapers", "bundlebee", "Personal", [76.00, 82.00],
      ["SP BUNDLEBEE DIAPERS", "BUNDLE BEE BABY CO", "SP BUNDLEBEE {R6}"], True, ["BUNDLEBEE", "BUNDLE BEE"]),
    S("Keen Edge Razor Club", "keenedge", "Personal", [9.00, 12.00],
      ["KEENEDGE*RAZOR CLUB", "SP KEEN EDGE SHAVE", "KEENEDGE.COM {R6}"], True, ["KEENEDGE", "KEEN EDGE"]),
    S("Brightling Kids", "brightling", "Education", [7.99, 9.99],
      ["BRIGHTLING KIDS {R6}", "PADDLE.NET* BRIGHTLING", "BRIGHTLING LEARNING INC"], True, ["BRIGHTLING"]),
    S("Mathletix Junior", "mathletix", "Education", [5.99, 8.99],
      ["MATHLETIX JR SUBSCR", "MATHLETIX* {R8}", "MATHLETIX JUNIOR APP"], True, ["MATHLETIX"]),
    S("Lingoloft Tutoring", "lingoloft", "Education", [80.00, 120.00],
      ["PAYPAL *LINGOLOFT", "LINGOLOFT LANGUAGE {D4}", "PP*LINGOLOFT TUTOR"], True, ["LINGOLOFT"], pp="LINGOLOFT"),
    S("Mandarin Bridge Lessons", "mandarinbridge", "Education", [140.00, 160.00],
      ["MANDARIN BRIDGE LLC", "SQ *MANDARIN BRIDGE", "SQ *MANDARIN BRIDGE {CITY}"], True, ["MANDARIN BRIDGE"]),
    S("Civic Center Garage Pass", "laz", "Automotive", [145.00, 185.00],
      ["LAZ PARKING {D6}", "LAZ PARKING CIVIC CTR GAR", "LAZ PARKING {S3} {CITY} {ST}"], True, ["LAZ PARKING"]),
    S("Elm St Garage Monthly", "spplus", "Automotive", [160.00, 120.00],
      ["SP+ ELM ST GARAGE MONTHLY", "SPPLUS*ELM ST GARAGE", "SP+ PARKING ELM ST {ST}"], True, ["ELM ST"]),
    S("Invoicely Pro", "invoicely", "Professional Services", [15.00, 24.00],
      ["PADDLE.NET* INVOICELYPRO", "INVOICELY PRO {R6}", "INVOICELY.IO"], True, ["INVOICELY"]),
    S("TimeTally", "timetally", "Professional Services", [9.00, 14.00],
      ["TIMETALLY.IO {R6}", "FS *TIMETALLY", "FS *TIMETALLY.IO"], True, ["TIMETALLY"]),
    S("Clipfolio", "clipfolio", "Professional Services", [12.00, 18.00],
      ["CLIPFOLIO*PRO PLAN", "CLIPFOLIO.COM DE", "CLIPFOLIO* {R6}"], True, ["CLIPFOLIO"]),
    S("Ledgerly Bookkeeping", "ledgerly", "Professional Services", [30.00, 45.00],
      ["LEDGERLY* {R8}", "LEDGERLY INC", "LEDGERLY.COM SUB"], True, ["LEDGERLY"], pp="LEDGERLYINC"),
    S("The Margin Notes (Substack)", "substack", "Entertainment", [6.00, 8.00],
      ["SUBSTACK *THE MARGIN NOTE", "SUBSTACK* MARGIN NOTES", "SUBSTACK *MARGIN NOTES"], True, ["MARGIN NOTE"]),
    S("Morning Docket", "morningdocket", "Entertainment", [10.00, 5.00],
      ["MORNINGDOCKET.COM", "GHOST* MORNING DOCKET", "MORNING DOCKET NEWSLTR"], True, ["MORNING DOCKET", "MORNINGDOCKET"]),
    S("VaultBox Backup", "vaultbox", "Professional Services", [5.99, 8.99],
      ["VAULTBOX BACKUP {R6}", "VAULTBOX.IO", "VAULTBOX* PERSONAL"], True, ["VAULTBOX"]),
    S("KeyNest Password Manager", "keynest", "Professional Services", [3.99, 5.99],
      ["KEYNEST*PREMIUM", "KEYNEST SECURITY {R5}", "KEYNEST.APP"], True, ["KEYNEST"]),
    S("Sudsy Car Wash Club", "sudsy", "Automotive", [24.99, 29.99],
      ["SQ *SUDSY CAR WASH CLUB", "SUDSY CAR WASH #{S2} {CITY}", "SQ *SUDSY CAR WASH"], True, ["SUDSY"]),
    S("Bubbles Express Wash", "bubbles", "Automotive", [34.99, 19.99],
      ["BUBBLES EXPRESS UNLTD", "DRB*BUBBLES EXPRESS {S4}", "BUBBLES EXPRESS WASH {ST}"], True, ["BUBBLES EXPRESS"]),
    S("FitMetrics Coaching", "fitmetrics", "Health & Wellness", [19.99, 29.99],
      ["FITMETRICS COACHING", "FS *FITMETRICS", "FITMETRICS.APP {R6}"], True, ["FITMETRICS"]),
    S("The Loaf Bread Club", "theloaf", "Food & Drink", [36.00, 42.00],
      ["TST* THE LOAF BREAD CLUB", "THE LOAF BAKERY {CITY}", "TST*THE LOAF BAKERY - {CITY}"], True, ["THE LOAF"]),
    S("Pinecrest Farm CSA", "pinecrest", "Groceries", [140.00, 120.00],
      ["PINECREST FARM CSA", "SQ *PINECREST FARM", "SQ *PINECREST FARM CSA {ST}"], True, ["PINECREST"]),
    S("Comic Vault Pull List", "comicvault", "Shopping", [25.00, 40.00],
      ["COMIC VAULT PULL LIST", "SQ *COMIC VAULT", "SQ *COMIC VAULT {CITY} {ST}"], True, ["COMIC VAULT"]),
    S("PixelPals Kids", "pixelpals", "Education", [4.99, 6.99],
      ["PIXELPALS* KIDS PLAN", "PIXELPALS.APP {R6}", "PIXELPALS KIDS"], True, ["PIXELPALS"]),
    S("Fretwise Guitar Lessons", "fretwise", "Education", [19.99, 14.99],
      ["FRETWISE* ONLINE LESSONS", "FRETWISE.COM {R6}", "FRETWISE LESSONS"], True, ["FRETWISE"], pp="FRETWISE"),
    S("Bramble Tea Club", "bramble", "Food & Drink", [18.00, 24.00],
      ["SP BRAMBLE TEA", "BRAMBLE TEA CO SUBSCR", "SP BRAMBLE TEA CO {ST}"], True, ["BRAMBLE TEA"]),
    S("Craft Crate Beer Club", "craftcrate", "Food & Drink", [39.00, 49.00],
      ["CRAFT CRATE BEER CLUB", "SP CRAFTCRATE", "SP CRAFT CRATE {ST}"], True, ["CRAFT CRATE", "CRAFTCRATE"]),
    S("Stillwater Swim Club", "stillwater", "Health & Wellness", [55.00, 70.00],
      ["STILLWATER SWIM CLUB", "CLUBREADY*STILLWATER SWIM", "STILLWATER SWIM {S4}"], True, ["STILLWATER SWIM"]),
    S("Quill & Ink Writers Guild", "quillink", "Education", [15.00, 20.00],
      ["PP*QUILL AND INK GUILD", "QUILL & INK WRITERS GLD", "QUILLANDINK.ORG"], True, ["QUILL"], pp="QUILLINKGLD"),
]

def Y(name, fam, cat, prices, descs, tokens=None):
    return dict(name=name, fam=fam, cat=cat, prices=prices, descs=descs, tokens=tokens or [name.upper()], pp=None)

YEARLY = [
    Y("Amazon Prime", "amazon", "Shopping", [139.00, 119.00],
      ["Amazon Prime*{R6} Amzn.com/bill WA", "AMAZON PRIME*{R9}", "AMZN Prime*{R6}"], ["PRIME"]),
    Y("Costco Membership", "costco", "Shopping", [65.00, 130.00],
      ["COSTCO MEMBERSHIP", "COSTCO *ANNUAL RENEWAL", "COSTCO WHOLESALE MBRSHP"], ["COSTCO"]),
    Y("Sam's Club Membership", "walmart", "Shopping", [50.00, 110.00],
      ["SAMS CLUB MEMBERSHIP", "SAMSCLUB #{S4} RENEWAL", "SAMS CLUB MBRSHP {D6}"], ["SAMS CLUB", "SAMSCLUB"]),
    Y("BJ's Wholesale Membership", "bjs", "Shopping", [55.00, 110.00],
      ["BJS MEMBERSHIP FEE", "BJ'S WHOLESALE #{S4} MBR", "BJS.COM MEMBERSHIP"], ["BJS", "BJ'S"]),
    Y("AAA", "aaa", "Automotive", [64.00, 124.00],
      ["AAA MEMBERSHIP {D6}", "AAA NCNU MBR DUES", "AAA CLUB ALLIANCE MBRSHP"], ["AAA MEMBERSHIP", "AAA NCNU", "AAA CLUB"]),
    Y("Good Sam Roadside", "goodsam", "Automotive", [79.95],
      ["GOOD SAM ROADSIDE ASST", "GOODSAM.COM RENEWAL", "GOOD SAM ERS {D6}"], ["GOOD SAM", "GOODSAM"]),
    Y("Norton 360", "norton", "Professional Services", [94.99, 104.99],
      ["NORTON *AP{D9}", "NortonLifeLock {D10} AZ", "GEN DIGITAL*NORTON360"], ["NORTON"]),
    Y("McAfee", "mcafee", "Professional Services", [89.99, 119.99],
      ["MCAFEE *{R8}", "MCAFEE.COM/BILL TX", "MCAFEE LLC {R6}"], ["MCAFEE"]),
    Y("Malwarebytes", "malwarebytes", "Professional Services", [44.99],
      ["MALWAREBYTES {R8}", "MALWAREBYTES INC SANTA CLARA", "MALWAREBYTES.COM"], ["MALWAREBYTES"]),
    Y("GoDaddy Domain", "godaddy", "Professional Services", [21.99, 22.17],
      ["DNH*GODADDY.COM 480-505-8855 AZ", "DNH*GODADDY#{D10}", "GODADDY.COM"], ["GODADDY"]),
    Y("Namecheap Domain", "namecheap", "Professional Services", [10.98, 15.88],
      ["NAME-CHEAP.COM*{R6}", "NAME-CHEAP.COM* {R6}", "NAME-CHEAP.COM*{R6} AZ"], ["NAME-CHEAP"]),
    Y("Bluehost", "bluehost", "Professional Services", [119.88, 155.88],
      ["BLUEHOST.COM 888-401-4678", "BLUEHOST* {R8}", "BLUEHOST INC UT"], ["BLUEHOST"]),
    Y("Microsoft 365 Annual", "microsoft", "Professional Services", [99.99, 129.99],
      ["Microsoft*Microsoft 365 F msbill.info WA", "MSFT * E0{R9}", "MICROSOFT*365 FAMILY"], ["MICROSOFT", "MSFT"]),
    Y("Duolingo Annual", "duolingo", "Education", [83.99, 59.99],
      ["DUOLINGO, INC. PITTSBURGH PA", "DUOLINGO {R8}", "DUOLINGO SUPER ANNUAL"], ["DUOLINGO"]),
    Y("Headspace Annual", "headspace", "Health & Wellness", [69.99],
      ["HEADSPACE.COM SANTA MONICA CA", "HEADSPACE INC {R6}", "HEADSPACE* ANNUAL"], ["HEADSPACE"]),
    Y("1Password Annual", "1password", "Professional Services", [35.88, 59.88],
      ["1PASSWORD TORONTO ON", "AGILEBITS*1PASSWORD", "1PASSWORD.COM {R6}"], ["1PASSWORD"]),
    Y("ExpressVPN", "expressvpn", "Professional Services", [99.95, 116.95],
      ["EXPRESSVPN.COM", "EXPRESS VPN {R6} VG", "EXPRESSVPN* ANNUAL"], ["EXPRESSVPN", "EXPRESS VPN"]),
    Y("Strava Annual", "strava", "Health & Wellness", [79.99, 59.99],
      ["STRAVA *ANNUAL", "STRAVA INC SAN FRANCISCO", "STRAVA.COM {R6}"], ["STRAVA"]),
    Y("Day One Premium", "dayone", "Personal", [34.99],
      ["DAY ONE*PREMIUM ANNUAL", "DAYONEAPP.COM", "DAY ONE JOURNAL {R6}"], ["DAY ONE", "DAYONE"]),
    Y("TrailMap Pro", "trailmap", "Travel", [29.99, 35.99],
      ["TRAILMAP PRO ANNUAL", "FS *TRAILMAP", "FS *TRAILMAP PRO"], ["TRAILMAP"]),
    Y("Riverside Zoo Membership", "riversidezoo", "Entertainment", [149.00, 119.00],
      ["SQ *RIVERSIDE ZOO MEMBERSH", "RIVERSIDE ZOOLOGICAL SOC", "RIVERSIDE ZOO {CITY} {ST}"], ["RIVERSIDE ZOO"]),
    Y("Harbor Art Museum", "harborart", "Entertainment", [95.00, 75.00],
      ["HARBOR ART MUSEUM MBRSHP", "TIX*HARBOR ART MUSEUM", "HARBOR ART MUSEUM {CITY}"], ["HARBOR ART"]),
    Y("Children's Discovery Museum", "discovery", "Entertainment", [175.00, 160.00],
      ["CHILDRENS DISCOVERY MUS", "SQ *CHILDRENS DISCOVERY", "CHILDRENS DISCOVERY MBR {ST}"], ["DISCOVERY"]),
    Y("Botanical Garden Society", "botanical", "Entertainment", [85.00, 65.00],
      ["BOTANICAL GARDEN SOCIETY", "BOTANICAL GDN MEMBERSHIP", "SQ *BOTANICAL GARDEN SOC"], ["BOTANICAL"]),
    Y("Pacific Assn of Landscape Architects", "pala", "Professional Services", [295.00],
      ["PALA ANNUAL DUES", "PAC ASSN LANDSCAPE ARCH", "PALA MEMBERSHIP {D5}"], ["PALA", "LANDSCAPE ARCH"]),
    Y("Midwest Dental Hygienists Assn", "mdha", "Professional Services", [185.00],
      ["MDHA MEMBERSHIP DUES", "MIDWEST DENTAL HYG ASSN", "MDHA*ANNUAL DUES"], ["MDHA", "DENTAL HYG"]),
    Y("Product Guild Membership", "productguild", "Professional Services", [199.00, 249.00],
      ["PRODUCT GUILD ANNUAL", "PRODUCTGUILD.ORG", "PRODUCT GUILD* MBR"], ["PRODUCT GUILD", "PRODUCTGUILD"]),
    Y("Lakeview Public Radio", "lakeviewradio", "Gifts & Donations", [120.00, 60.00],
      ["LAKEVIEW PUBLIC RADIO", "LPR*ANNUAL MEMBERSHIP", "LAKEVIEW PUBLIC RADIO {ST}"], ["LAKEVIEW PUBLIC", "LPR*"]),
    Y("Trailhead Ski Pass Insurance", "trailhead", "Travel", [49.00],
      ["TRAILHEAD SKI PROTECT", "TRAILHEAD* ANNUAL PLAN"], ["TRAILHEAD"]),
    Y("State Parks Annual Pass", "stateparks", "Travel", [75.00, 80.00],
      ["STATE PARKS ANNUAL PASS", "{ST} STATE PARKS PASS", "{ST} STATE PARKS ONLINE"], ["STATE PARKS"]),
]

# lookalikes: (name, fam, cat, descs, tokens, pattern, amount spec, where)
# pattern: weekly | frequent | monthly_fixed | monthly_var | p2p | topup | irregular
def L(name, fam, cat, descs, pattern, amt, where="any", tokens=None):
    return dict(name=name, fam=fam, cat=cat, descs=descs, pattern=pattern, amt=amt, where=where,
                tokens=tokens or [name.upper()])

LOOKALIKE = [
    L("Whole Foods", "wholefoods", "Groceries", ["WHOLEFDS {CITY3} #{S5}", "WHOLE FOODS MKT #{S5} {CITY}", "APLPAY WHOLEFDS {S5}"], "weekly", (35, 190), tokens=["WHOLEFDS", "WHOLE FOODS"]),
    L("Trader Joe's", "traderjoes", "Groceries", ["TRADER JOE S #{S3} {CITY} {ST}", "TRADER JOE'S #{S3}", "TRADER JOE S #{S3}"], "weekly", (28, 140), tokens=["TRADER JOE"]),
    L("Safeway", "safeway", "Groceries", ["SAFEWAY #{S4} {CITY} {ST}", "SAFEWAY {S4}", "SAFEWAY STORE {S4}"], "weekly", (20, 160)),
    L("Kroger", "kroger", "Groceries", ["KROGER #{S3} {CITY} {ST}", "KROGER {S4} {CITY}", "KROGER FUEL #{S3}"], "weekly", (25, 175)),
    L("H-E-B", "heb", "Groceries", ["H-E-B #{S3} {CITY} TX", "HEB ONLINE {D6}", "H-E-B #{S3}"], "weekly", (30, 210), tokens=["H-E-B", "HEB "]),
    L("Aldi", "aldi", "Groceries", ["ALDI {S5} {CITY} {ST}", "ALDI {S5}"], "weekly", (18, 95)),
    L("Publix", "publix", "Groceries", ["PUBLIX #{S4} {CITY}", "PUBLIX SUPER MAR #{S4}"], "weekly", (22, 150)),
    L("Corner Market Co-op", "cornermkt", "Groceries", ["SQ *CORNER MARKET COOP", "CORNER MARKET CO-OP {CITY}"], "weekly", (15, 80), tokens=["CORNER MARKET"]),
    L("Starbucks", "starbucks", "Food & Drink", ["STARBUCKS STORE {S5}", "STARBUCKS {S5} {CITY} {ST}", "APLPAY STARBUCKS {S5}"], "frequent", (4.25, 9.85)),
    L("Little Owl Coffee", "littleowl", "Food & Drink", ["SQ *LITTLE OWL COFFEE", "SQ *LITTLE OWL COFFEE {CITY} {ST}", "SQ *LITTLE OWL COF"], "frequent", (3.75, 8.50), tokens=["LITTLE OWL"]),
    L("Blue Door Cafe", "bluedoor", "Food & Drink", ["TST* BLUE DOOR CAFE", "TST*BLUE DOOR CAFE - {CITY}", "TST* BLUE DOOR CAFE {S3}"], "frequent", (6.50, 16.75), tokens=["BLUE DOOR"]),
    L("Copper Kettle Coffee", "copperkettle", "Food & Drink", ["COPPER KETTLE COFFEE", "SQ *COPPER KETTLE COFFEE", "COPPER KETTLE {CITY}"], "frequent", (3.95, 7.40), tokens=["COPPER KETTLE"]),
    L("Dutch Bros", "dutchbros", "Food & Drink", ["DUTCH BROS {ST}{S4}", "DUTCH BROS COFFEE {S4}", "DUTCH BROS #{S4}"], "frequent", (4.50, 8.75)),
    L("Chipotle", "chipotle", "Food & Drink", ["CHIPOTLE {S4}", "CHIPOTLE ONLINE", "CHIPOTLE {S4} {CITY} {ST}"], "frequent", (9.85, 24.60)),
    L("Banh Mi Bros", "banhmi", "Food & Drink", ["TST* BANH MI BROS", "TST* BANH MI BROS {CITY}", "TST*BANH MI BROS"], "frequent", (8.50, 19.00), tokens=["BANH MI BROS"]),
    L("Taqueria El Sol", "elsol", "Food & Drink", ["SQ *TAQUERIA EL SOL", "SQ *TAQUERIA EL SOL {CITY}"], "frequent", (7.25, 22.00), tokens=["TAQUERIA EL SOL"]),
    L("Shell", "shell", "Gas", ["SHELL OIL {D11}", "SHELL SERVICE STATION {CITY}", "SHELL OIL {S8} {CITY} {ST}"], "irregular", (24, 72), tokens=["SHELL"]),
    L("Chevron", "chevron", "Gas", ["CHEVRON {S7}", "CHEVRON {S7} {CITY} {ST}", "CHEVRON {S7} {CITY}"], "irregular", (28, 85)),
    L("Exxon", "exxon", "Gas", ["EXXON {S9}", "EXXONMOBIL {S8}", "EXXON {S9} {CITY} {ST}"], "irregular", (22, 70), tokens=["EXXON"]),
    L("Speedway", "speedway", "Gas", ["SPEEDWAY {S5} {CITY} {ST}", "SPEEDWAY {S5}"], "irregular", (18, 64)),
    L("Thai Basil Kitchen", "thaibasil", "Food & Drink", ["TST* THAI BASIL KITCHEN", "TST* THAI BASIL KITCHEN {CITY}"], "irregular", (24, 78), tokens=["THAI BASIL"]),
    L("Olive Garden", "olivegarden", "Food & Drink", ["OLIVE GARDEN {S4} {CITY}", "OLIVE GARDEN {S4}"], "irregular", (32, 110)),
    L("Uber", "uber", "Travel", ["UBER *TRIP HELP.UBER.COM", "UBER* TRIP", "UBER *TRIP {R4}"], "irregular", (8, 46)),
    L("Lyft", "lyft", "Travel", ["LYFT *RIDE {D4}", "LYFT *RIDE", "LYFT   *RIDE SUN {D4}"], "irregular", (7, 39)),
    L("Amazon Marketplace", "amazon", "Shopping", ["AMZN Mktp US*{R9}", "Amazon.com*{R9}", "AMZN MKTP US {R9}"], "irregular", (6, 140), tokens=["AMZN", "AMAZON"]),
    L("Target", "target", "Shopping", ["TARGET {S8} {CITY} {ST}", "TARGET.COM *", "TARGET T-{S4} {CITY}"], "irregular", (9, 160)),
    L("Walmart", "walmart", "Shopping", ["WAL-MART #{S4} {CITY} {ST}", "WALMART.COM {R6}", "WM SUPERCENTER #{S4}"], "irregular", (12, 180), tokens=["WAL-MART", "WALMART", "WM SUPERCENTER"]),
    L("DoorDash", "doordash", "Food & Drink", ["DD *DOORDASH {R8}", "DOORDASH*{R6}", "DD *DOORDASH {R8}"], "irregular", (16, 68), tokens=["DOORDASH"]),
    L("Clipper", "clipper", "Travel", ["CLIPPER SERVICE {D6} CA", "CLIPPER AUTOLOAD", "CLIPPER CARD {D6}"], "topup", (20, 40, 50)),
    L("MTA OMNY", "mta", "Travel", ["MTA*NYCT PAYGO NEW YORK NY", "OMNY MTA {D6}", "MTA*NYCT PAYGO"], "topup", (2.90, 5.80, 8.70, 33.00), tokens=["MTA", "OMNY"]),
    L("Ventra", "ventra", "Travel", ["VENTRA {D6} CHICAGO IL", "VENTRA CHICAGO IL", "VENTRA WEB {D6}"], "topup", (10, 20, 25)),
    L("CVS Pharmacy", "cvs", "Health & Wellness", ["CVS/PHARMACY #{S5}", "CVS/PHARMACY #{S5} {CITY}", "CVS/PHARM {S5}"], "irregular", (6, 55), tokens=["CVS"]),
    # ---- bank-only lookalikes
    L("Oakwood Property Mgmt (rent)", "oakwood", "Home", ["OAKWOOD PROPERTY DES:RENT PYMT ID:{D10} INDN:{INDN} CO ID:{S10} WEB", "OAKWOOD PROPERTY DES:RENT ID:{D10} INDN:{INDN} CO ID:{S10} WEB"], "monthly_fixed", (1450, 2650), "bank", ["OAKWOOD PROPERTY"]),
    L("Harborview Apartments (rent)", "harborview", "Home", ["Online Banking payment to HARBORVIEW APTS Confirmation# {D10}", "BILL PAY HARBORVIEW APTS CONF# {D10}"], "monthly_fixed", (1100, 2200), "bank", ["HARBORVIEW"]),
    L("Landlord rent via Zelle", "zelle_landlord", "Home", ["Zelle payment to {PAYEE} Conf# {R9}", "Zelle payment to {PAYEE} for \"rent\"; Conf# {R9}", "ZELLE TRANSFER TO {PAYEE} CONF# {R9}"], "monthly_fixed", (950, 1900), "bank", ["{PAYEE}"]),
    L("Lakeside Mortgage", "lakesidemtg", "Home", ["LAKESIDE MORTGAGE DES:MORTG PMT ID:{S9} INDN:{INDN} CO ID:{S10} PPD", "LAKESIDE MORTGAGE DES:MTG PYMT ID:{S9} INDN:{INDN} CO ID:{S10} PPD"], "monthly_fixed", (1380, 3100), "bank", ["LAKESIDE MORTGAGE"]),
    L("Summit Auto Finance", "summitauto", "Automotive", ["SUMMIT AUTO FIN DES:AUTO PMT ID:{S11} INDN:{INDN} CO ID:{S10} PPD", "SUMMIT AUTO FIN DES:LOAN PMT ID:{S11} INDN:{INDN} CO ID:{S10} WEB"], "monthly_fixed", (289, 612), "bank", ["SUMMIT AUTO"]),
    L("BrightPath Student Loans", "brightpath", "Education", ["BRIGHTPATH STUDNT DES:LOAN PMT ID:{S12} INDN:{INDN} CO ID:{S10} PPD", "BRIGHTPATH STUDNT DES:STUDNTLOAN ID:{S12} INDN:{INDN} CO ID:{S10} PPD"], "monthly_fixed", (180, 520), "bank", ["BRIGHTPATH"]),
    L("Little Sprouts Daycare", "sprouts", "Personal", ["Zelle payment to LITTLE SPROUTS DAYCARE Conf# {R9}", "ZELLE TRANSFER TO LITTLE SPROUTS DAYCARE CONF# {R9}"], "monthly_fixed", (900, 1650), "bank", ["LITTLE SPROUTS"]),
    L("Sunnyside Montessori tuition", "sunnyside", "Education", ["SUNNYSIDE MONTESS DES:TUITION ID:{D8} INDN:{INDN} CO ID:{S10} WEB", "SUNNYSIDE MONTESS DES:TUITION ID:{D8} INDN:{INDN} CO ID:{S10} PPD"], "monthly_var", (850, 1400), "bank", ["SUNNYSIDE MONTESS"]),
    L("Venmo", "venmo", "Personal", ["VENMO DES:PAYMENT ID:{D10} INDN:{INDN} CO ID:3264681992 WEB", "VENMO DES:PAYMENT ID:{D11} INDN:{INDN} CO ID:3264681992 WEB"], "p2p", (12, 260), "bank", ["VENMO"]),
    L("Zelle to friend", "zelle_friend", "Personal", ["Zelle payment to {PAYEE} Conf# {R9}", "Zelle payment to {PAYEE} for \"{MEMO}\"; Conf# {R9}"], "p2p", (15, 300), "bank", ["{PAYEE}"]),
    L("Cash App", "cashapp", "Personal", ["CASH APP*{PAYEE_S}*{D7} OAKLAND CA", "SQ *CASH APP {PAYEE_S}", "CASH APP*{PAYEE_S}"], "p2p", (10, 150), "bank", ["CASH APP"]),
    L("City Water & Sewer", "citywater", "Bills & Utilities", ["CITY OF {CITYU} DES:UTILITY ID:{S9} INDN:{INDN} CO ID:{S10} WEB", "CITY OF {CITYU} DES:WATER BILL ID:{S9} INDN:{INDN} CO ID:{S10} PPD"], "monthly_var", (38, 140), "bank", ["CITY OF"]),
    L("Cascade Power & Light", "cascadepower", "Bills & Utilities", ["CASCADE POWER DES:ONLINE PMT ID:{S10} INDN:{INDN} CO ID:{S10} WEB", "CASCADE POWER DES:ELEC BILL ID:{S10} INDN:{INDN} CO ID:{S10} PPD"], "monthly_var", (54, 260), "bank", ["CASCADE POWER"]),
    L("Northgate Gas Utility", "northgategas", "Bills & Utilities", ["NORTHGATE GAS DES:UTIL PYMT ID:{S9} INDN:{INDN} CO ID:{S10} PPD"], "monthly_var", (22, 190), "bank", ["NORTHGATE GAS"]),
]

NOISE_ADJ = ["Golden", "Rustic", "Urban", "Coastal", "Maple", "Cedar", "Summit", "Prairie", "Lucky", "Velvet",
             "Iron", "Bright", "Hidden", "Old Town", "Southpoint", "Westgate", "Eastside", "Blue Ridge", "Red Barn",
             "Green Leaf", "Wild Fern", "Stone Oak", "Twin Pines", "Juniper", "Sage", "Ember", "Willow", "Granite",
             "Saffron", "Indigo", "Moonlit", "Driftwood", "Hilltop", "Lakeshore", "Mesa", "Thistle"]
NOISE_NOUN = ["Fox", "Lantern", "Anchor", "Spoon", "Barrel", "Compass", "Meadow", "Bridge", "Hollow", "Garden",
              "Grove", "Pier", "Mill", "Forge", "Thread", "Page", "Brick", "Bloom", "Pepper", "Olive", "Salt",
              "Crane", "Bison", "Heron", "Pine", "Rock", "Wagon", "Acorn", "Feather", "Harvest", "Ladder", "Quarry"]
NOISE_TYPE = [("BISTRO", "Food & Drink", (18, 95)), ("TAPROOM", "Food & Drink", (14, 70)), ("PIZZERIA", "Food & Drink", (16, 60)),
              ("NOODLE BAR", "Food & Drink", (12, 48)), ("BAKERY", "Food & Drink", (5, 32)), ("BOOKS", "Shopping", (9, 75)),
              ("HARDWARE", "Home", (6, 140)), ("OUTFITTERS", "Shopping", (25, 260)), ("FLORIST", "Gifts & Donations", (28, 110)),
              ("BOUTIQUE", "Shopping", (20, 210)), ("APOTHECARY", "Health & Wellness", (8, 60)), ("VET CLINIC", "Personal", (65, 420)),
              ("CINEMA", "Entertainment", (12, 48)), ("HAIR STUDIO", "Personal", (35, 140)), ("AUTO REPAIR", "Automotive", (85, 780)),
              ("GIFT SHOP", "Shopping", (8, 65)), ("DELI", "Food & Drink", (9, 28)), ("TACOS", "Food & Drink", (8, 34)),
              ("THRIFT", "Shopping", (4, 45)), ("FRAMING", "Home", (40, 260)), ("BIKE SHOP", "Shopping", (12, 380)),
              ("DRY CLEANERS", "Personal", (12, 55)), ("RAMEN", "Food & Drink", (14, 52)), ("WINE BAR", "Food & Drink", (22, 120)),
              ("TOY CO", "Shopping", (10, 90)), ("NURSERY", "Home", (12, 150)), ("MUSIC", "Entertainment", (10, 120)),
              ("DINER", "Food & Drink", (11, 46)), ("STATIONERY", "Shopping", (6, 48)), ("OPTICAL", "Health & Wellness", (60, 340))]
NOISE_PREFIX = ["", "", "", "", "SQ *", "SQ *", "TST* ", "TST* ", "SP ", "PAYPAL *", "APLPAY ", "PP*"]
BIG_RETAIL = [  # (desc template, family, cat, amount range)
    ("THE HOME DEPOT #{S4} {CITY} {ST}", "homedepot", "Home", (12, 420)), ("BEST BUY {S8}", "bestbuy", "Shopping", (20, 900)),
    ("IKEA {CITYU}", "ikea", "Home", (25, 650)), ("REI #{S3} {CITY}", "rei", "Shopping", (18, 380)),
    ("TJ MAXX #{S4} {CITY} {ST}", "tjx", "Shopping", (12, 160)), ("LOWE'S #{S4} {CITY} {ST}", "lowes", "Home", (10, 520)),
    ("SEPHORA {S4}", "sephora", "Personal", (18, 140)), ("DELTA AIR {D13}", "delta", "Travel", (120, 780)),
    ("MARRIOTT {CITYU}", "marriott", "Travel", (140, 690)), ("AIRBNB * HM{R8}", "airbnb", "Travel", (160, 1200)),
    ("TICKETMASTER", "ticketmaster", "Entertainment", (45, 320)), ("USPS PO {D10}", "usps", "Shopping", (4, 38)),
    ("WALGREENS #{S5}", "walgreens", "Health & Wellness", (5, 60)), ("GREAT CLIPS #{S4}", "greatclips", "Personal", (18, 32)),
    ("JIFFY LUBE #{S4}", "jiffylube", "Automotive", (45, 120)), ("PETCO {S4}", "petco", "Personal", (12, 95)),
    ("SOUTHWEST {D13}", "southwest", "Travel", (90, 520)), ("HERTZ RENT-A-CAR", "hertz", "Travel", (110, 480)),
    ("BARNES & NOBLE #{S4}", "bn", "Shopping", (9, 80)), ("ULTA #{S4}", "ulta", "Personal", (14, 110)),
    ("DICK'S SPORTING #{S3}", "dicks", "Shopping", (20, 260)), ("OLD NAVY {S4}", "oldnavy", "Shopping", (18, 120)),
    ("PANERA BREAD #{S6}", "panera", "Food & Drink", (9, 38)), ("IN-N-OUT {CITYU}", "innout", "Food & Drink", (8, 30)),
]

FMTS = ["chase_card", "amex", "bofa_checking"]
CHASE_HEADER = ["Transaction Date", "Post Date", "Description", "Category", "Type", "Amount", "Memo"]
AMEX_HEADER = ["Date", "Description", "Amount"]
BOFA_HEADER = ["Date", "Description", "Amount", "Running Bal."]


# --------------------------------------------------------------- price helpers
def bump_price(old):
    for _ in range(100):
        f = R.uniform(1.07, 1.50)
        cents = round(old * 100) % 100
        if cents:  # keep .99/.95 style endings
            new = math.floor(old * f) + cents / 100.0
        else:
            new = float(round(old * f))
        if 1.05 <= new / old <= 1.6 and new > old:
            return round(new, 2)
    return round(old * 1.2, 2)


def trial_price(full):
    opts = [0.00, 0.99, 1.00, 1.99]
    opts = [o for o in opts if o < 0.5 * full]
    if full >= 20 and R.random() < 0.45:
        return round(full * R.choice([0.25, 0.3, 0.4, 0.45]) - (0.01 if R.random() < 0.5 else 0), 2)
    return R.choice(opts)


# --------------------------------------------------------------- file builder
class File:
    def __init__(self, idx, fmt, person):
        self.idx, self.fmt = idx, fmt
        self.first, self.last, self.city, self.st = person
        self.ctx = dict(CITY=self.city.upper()[:13] if R.random() < 0.5 else self.city[:13],
                        CITYU=self.city.upper(), ST=self.st, CITY3=self.city.upper().replace(" ", "")[:3],
                        INDN=(self.last + " " + self.first).upper()[:22])
        self.N = R.randint(13, 26)
        ey, em = R.choice([(2025, m) for m in range(6, 13)] + [(2026, m) for m in range(1, 12)])
        self.end = mdate(ey, em, 31)
        sy, sm = add_months(ey, em, -(self.N - 1))
        self.start = dt.date(sy, sm, 1)
        self.sy, self.sm = sy, sm
        self.rows = []  # dicts: date, desc, amount(signed: negative=money out), kind, sid, cat, typ
        self.series = []
        self.fams = set()
        self.tokens_used = []

    # month k (0-based) -> (y, m)
    def ym(self, k):
        return add_months(self.sy, self.sm, k)

    def inrange(self, d):
        return self.start <= d <= self.end

    def mk_desc(self, merch, fixed, d, pay_mode="card", extra_ctx=None):
        ctx = dict(self.ctx)
        if extra_ctx:
            ctx.update(extra_ctx)
        weights = [6] + [2] * (len(merch["descs"]) - 1)
        tpl = R.choices(merch["descs"], weights=weights)[0]
        desc = fill(tpl, fixed, ctx)
        if self.fmt == "bofa_checking" and pay_mode == "paypal":
            pp = merch.get("pp") or "".join(ch for ch in merch["name"].upper() if ch.isalnum())[:11]
            return "PAYPAL DES:INST XFER ID:%s INDN:%s CO ID:PAYPALSI77 WEB" % (pp[:11], ctx["INDN"])
        # truncation like real statements, but keep the merchant token visible
        if pay_mode == "card" and R.random() < 0.15 and len(desc) > 24:
            cut = R.randint(22, len(desc) - 1)
            cand = desc[:cut].rstrip()
            if all(t not in merch["tokens"][0] for t in "{}") and any(t.upper() in cand.upper() for t in merch["tokens"]):
                desc = cand
        if self.fmt == "bofa_checking" and pay_mode == "card":
            mmdd = d.strftime("%m%d")
            if R.random() < 0.65:
                desc = "CHECKCARD %s %s" % (mmdd, desc)
                if R.random() < 0.5:
                    desc += " " + rnd(string.digits, 23)
                if merch.get("recurring") and R.random() < 0.6:
                    desc += " RECURRING"
            else:
                desc = "PURCHASE %s %s" % (mmdd, desc)
        if self.fmt == "amex":
            if R.random() < 0.7:
                desc = desc.upper()
            parts = desc.rsplit(" ", 1)
            if R.random() < 0.4 and len(parts) == 2 and len(parts[1]) == 2 and parts[1].isalpha() and parts[1].isupper():
                desc = parts[0] + " " * R.randint(2, 9) + parts[1]  # Amex-style column padding before state
        return desc

    def add_row(self, d, desc, out_amount, cat, typ="Sale", sid=None):
        # out_amount > 0 means money leaving (a charge); < 0 means money in
        self.rows.append(dict(date=d, desc=desc, amt=round(out_amount, 2), cat=cat, typ=typ, sid=sid))

    def pick(self, catalog, pred=lambda m: True):
        cands = [m for m in catalog if m["fam"] not in self.fams and pred(m)]
        m = R.choice(cands)
        self.fams.add(m["fam"])
        return m

    # ---- subscription series
    def sub_series(self, kind, merch):
        sid = len(self.series)
        fixed = {}
        merch = dict(merch, recurring=True)
        pay_mode = "card"
        if self.fmt == "bofa_checking" and R.random() < 0.3:
            pay_mode = "paypal"
        N = self.N
        if kind == "yearly":
            price = R.choice(merch["prices"])
            m0 = R.randint(0, N - 13)
            months = list(range(m0, N, 12))
            day = R.randint(1, 28)
            prices = [price] * len(months)
            meta = dict(current_price=price, cadence="yearly")
        else:
            if kind == "monthly":
                L_ = R.randint(3, N)
            elif kind == "price_increase":
                L_ = R.randint(max(4, N // 2), N)
            else:
                L_ = R.randint(4, N)
            s0 = R.randint(0, N - L_)
            months = list(range(s0, s0 + L_))
            day = R.randint(1, 28)
            base = R.choice(merch["prices"])
            if kind == "monthly":
                prices = [base] * L_
                if R.random() < 0.15:  # tax-like drift of a few cents
                    prices = [round(base + R.choice([0, 0, 0, 0.01, -0.01, 0.02]), 2) for _ in months]
                meta = dict(current_price=prices[-1], cadence="monthly")
            elif kind == "price_increase":
                c = R.randint(2, L_ - 1)
                new = bump_price(base)
                prices = [base] * c + [new] * (L_ - c)
                meta = dict(old_price=base, current_price=new, cadence="monthly")
            else:  # trial_to_paid
                full = base if base >= 4.99 else max(merch["prices"])
                t = R.randint(1, min(3, L_ - 2))
                tp = trial_price(full)
                prices = [tp] * t + [full] * (L_ - t)
                meta = dict(trial_price=tp, current_price=full, cadence="monthly")
        cnt = 0
        for k, p in zip(months, prices):
            y, m = self.ym(k)
            drift = R.choice([0, 0, 0, 0, 1, -1, 2]) if kind != "yearly" else R.choice([0, 0, 1, 2, -1])
            d = mdate(y, m, day) + dt.timedelta(days=drift)
            if self.fmt == "bofa_checking":
                post = d + dt.timedelta(days=R.choice([0, 0, 1]))
            else:
                post = d
            if not self.inrange(post):
                continue
            desc = self.mk_desc(merch, fixed, d, pay_mode)
            self.add_row(post, desc, p, merch["cat"], sid=sid)
            self.rows[-1]["txn"] = d
            cnt += 1
        s = dict(kind=kind, merchant=merch["name"], **meta)
        self.series.append(s)
        toks = list(merch["tokens"])
        if pay_mode == "paypal":
            toks.append((merch.get("pp") or "".join(ch for ch in merch["name"].upper() if ch.isalnum())[:11])[:11])
        self.tokens_used.append((sid, toks, merch["name"]))
        return cnt

    # ---- lookalike series
    def look_series(self, merch):
        sid = len(self.series)
        fixed = {}
        extra = {}
        if "{PAYEE" in "".join(merch["descs"]):
            payee = R.choice([n for n in OTHER_NAMES if n not in self.ctx.get("used_payees", [])])
            self.ctx.setdefault("used_payees", []).append(payee)
            first, last = payee.split(" ")
            extra = dict(PAYEE=payee, PAYEE_S=first.title() + "-" + last[0],
                         MEMO=R.choice(["dinner", "tickets", "groceries", "split", "concert", "birthday gift"]))
            toks = [t.replace("{PAYEE}", payee) for t in merch["tokens"]]
            name = merch["name"] if merch["fam"] != "zelle_friend" else "Zelle to " + payee.title()
            if merch["fam"] == "zelle_landlord":
                name = "Rent to " + payee.title() + " (Zelle)"
        else:
            toks, name = merch["tokens"], merch["name"]
        pat = merch["pattern"]
        dates = []
        N = self.N
        if pat == "weekly":
            span = R.randint(3, min(N, 9))
            s0 = R.randint(0, N - span)
            y, m = self.ym(s0)
            d = dt.date(y, m, R.randint(1, 10))
            y2, m2 = self.ym(s0 + span - 1)
            stop = mdate(y2, m2, 28)
            while d <= stop:
                dates.append(d)
                d += dt.timedelta(days=R.choice([6, 7, 7, 7, 8, 9, 5, 12]))
        elif pat == "frequent":
            span = R.randint(2, min(N, 7))
            s0 = R.randint(0, N - span)
            y, m = self.ym(s0)
            d = dt.date(y, m, R.randint(1, 20))
            y2, m2 = self.ym(s0 + span - 1)
            stop = mdate(y2, m2, 28)
            while d <= stop:
                dates.append(d)
                d += dt.timedelta(days=R.choice([1, 1, 2, 2, 3, 4, 5, 6, 9, 13]))
        elif pat in ("irregular", "p2p", "topup"):
            n = R.randint(4, 22)
            days = (self.end - self.start).days
            dates = sorted(self.start + dt.timedelta(days=R.randint(0, days)) for _ in range(n))
        elif pat in ("monthly_fixed", "monthly_var"):
            L_ = R.randint(max(3, N // 2), N)
            s0 = R.randint(0, N - L_)
            day = R.choice([1, 1, 1, 2, 3, 5, 15, 28]) if pat == "monthly_fixed" else R.randint(5, 25)
            for k in range(s0, s0 + L_):
                y, m = self.ym(k)
                dates.append(mdate(y, m, day) + dt.timedelta(days=R.choice([0, 0, 1, -1, 2])))
        dates = [d for d in dates if self.inrange(d)][:45]
        amt = merch["amt"]
        fixed_amt = round(R.uniform(*amt) / 5) * 5.0 if pat == "monthly_fixed" else None
        base = R.uniform(*amt) if pat in ("weekly", "frequent", "irregular", "p2p", "monthly_var") else None
        cnt = 0
        for d in dates:
            if pat == "monthly_fixed":
                a = fixed_amt
            elif pat == "topup":
                a = float(R.choice(amt))
            elif pat == "frequent":
                a = round(R.uniform(*amt), 2)
            elif pat == "p2p":
                a = float(R.choice([round(R.uniform(*amt)), round(R.uniform(*amt), 2), R.choice([20, 25, 40, 50, 60, 100])]))
            else:
                a = round(max(amt[0] * 0.5, base * R.uniform(0.55, 1.5)), 2)
            desc = self.mk_desc(merch, fixed, d, "ach" if merch["where"] == "bank" else "card", extra)
            post = d if self.fmt != "bofa_checking" else d + dt.timedelta(days=R.choice([0, 0, 1]))
            if not self.inrange(post):
                continue
            self.add_row(post, desc, a, merch["cat"], sid=sid)
            self.rows[-1]["txn"] = d
            cnt += 1
        self.series.append(dict(kind="lookalike", merchant=name))
        self.tokens_used.append((sid, toks, name))
        return cnt

    # ---- noise
    def noise(self, n):
        used = set()
        days = (self.end - self.start).days
        for _ in range(n):
            d = self.start + dt.timedelta(days=R.randint(0, days))
            if R.random() < 0.18:
                cands = [b for b in BIG_RETAIL if b[1] not in self.fams and b[0] not in used]
                if cands:
                    tpl, fam, cat, rng = R.choice(cands)
                    used.add(tpl)
                    desc = fill(tpl, {}, self.ctx)
                    a = round(R.uniform(*rng), 2)
                    self._noise_row(d, desc, a, cat)
                    continue
            for _t in range(50):
                ty = R.choice(NOISE_TYPE)
                nm = "%s %s %s" % (R.choice(NOISE_ADJ), R.choice(NOISE_NOUN), ty[0])
                if nm.upper() not in used:
                    break
            used.add(nm.upper())
            pre = R.choice(NOISE_PREFIX)
            nm2 = nm.upper() if R.random() < 0.8 else nm.title()
            tail = R.choice(["", " " + self.ctx["CITY"], " %s %s" % (self.ctx["CITY"], self.st), " " + rnd(string.digits, 4)])
            desc = (pre + nm2 + tail)[:R.randint(28, 40)].rstrip()
            a = round(R.uniform(*ty[2]), 2)
            self._noise_row(d, desc, a, ty[1])
            # occasional refund of that same purchase
            if R.random() < 0.04:
                d2 = d + dt.timedelta(days=R.randint(3, 20))
                if self.inrange(d2):
                    self._noise_row(d2, desc, -a, ty[1], typ="Return")

    def _noise_row(self, d, desc, a, cat, typ="Sale"):
        if self.fmt == "bofa_checking":
            if a > 0:
                mmdd = d.strftime("%m%d")
                desc = ("CHECKCARD %s %s" if R.random() < 0.65 else "PURCHASE %s %s") % (mmdd, desc)
                if R.random() < 0.4:
                    desc += " " + rnd(string.digits, 23)
                post = d + dt.timedelta(days=R.choice([0, 1, 1, 2]))
            else:
                desc = "%s REFUND %s" % (desc[:30].rstrip(), d.strftime("%m/%d"))
                post = d
            if not self.inrange(post):
                return
            self.add_row(post, desc, a, cat, typ)
        else:
            if self.fmt == "amex" and R.random() < 0.7:
                desc = desc.upper()
            self.add_row(d, desc, a, cat, typ)

    def money_flows(self):
        """Card: monthly payments. Bank: payroll, a few ATM/transfers; balance kept positive."""
        if self.fmt in ("chase_card", "amex"):
            # pay last month's charges around the 20th of the next month
            for k in range(1, self.N + 1):
                y, m = self.ym(k)
                d = mdate(y, m, R.randint(15, 25))
                if not self.inrange(d):
                    continue
                py, pm = self.ym(k - 1)
                spend = sum(r["amt"] for r in self.rows if r["date"].year == py and r["date"].month == pm)
                if spend <= 0:
                    continue
                amt = round(spend * R.choice([1, 1, 1, 0.8, 0.6]), 2)
                if self.fmt == "chase_card":
                    desc = R.choice(["Payment Thank You-Mobile", "Payment Thank You - Web", "AUTOMATIC PAYMENT - THANK"])
                else:
                    desc = R.choice(["AUTOPAY PAYMENT RECEIVED - THANK YOU", "ONLINE PAYMENT - THANK YOU", "MOBILE PAYMENT - THANK YOU"])
                self.add_row(d, desc, -amt, "", "Payment")
            return
        # bank
        debits = sum(r["amt"] for r in self.rows if r["amt"] > 0)
        employer = R.choice(["ACME LOGISTICS", "BLUEFIN HEALTH", "NORTHWIND TRADERS", "CONTOSO LTD", "LUMEN DATA CO",
                             "RIVERBEND SCHOOLS", "PINNACLE ENGINEER", "HARBOR CITY GOVT"])
        coid = rnd(string.digits, 10)
        first_pay = self.start + dt.timedelta(days=R.randint(3, 13))
        pays = []
        d = first_pay
        while d <= self.end:
            pays.append(d)
            d += dt.timedelta(days=14)
        per = debits / len(pays) * R.uniform(1.03, 1.10)
        for d in pays:
            amt = round(per * R.uniform(0.97, 1.03), 2)
            self.add_row(d, "%s DES:PAYROLL ID:%s INDN:%s CO ID:%s PPD" % (employer, rnd(string.digits, 9), self.ctx["INDN"], coid),
                         -amt, "", "Credit")
        for _ in range(R.randint(0, 2)):
            dd = self.start + dt.timedelta(days=R.randint(0, (self.end - self.start).days))
            self.add_row(dd, "BKOFAMERICA ATM %s #%s WITHDRWL %s %s" % (dd.strftime("%m/%d"), rnd(string.digits, 9), self.ctx["CITYU"][:12], self.st),
                         float(R.choice([40, 60, 80, 100, 200])), "", "Debit")
        for _ in range(R.randint(1, 3)):
            dd = self.start + dt.timedelta(days=R.randint(0, (self.end - self.start).days))
            self.add_row(dd, "BKOFAMERICA MOBILE %s %s DEPOSIT" % (dd.strftime("%m/%d"), rnd(string.digits, 10)),
                         -round(R.uniform(40, 900), 2), "", "Credit")
        if R.random() < 0.6:
            dd = self.start + dt.timedelta(days=R.randint(0, (self.end - self.start).days))
            self.add_row(dd, "IRS DES:TREAS 310 ID:%s INDN:%s CO ID:3101036151 PPD" % (rnd(string.digits, 15), self.ctx["INDN"]),
                         -round(R.uniform(150, 2400), 2), "", "Credit")

    # ---- output
    def write(self, path):
        fmt = self.fmt
        lines_of = {}
        out = io.StringIO()
        w = csv.writer(out, lineterminator="\n")
        if fmt in ("chase_card", "amex"):
            rows = sorted(self.rows, key=lambda r: (r["date"], r["desc"]), reverse=True)
            w.writerow(CHASE_HEADER if fmt == "chase_card" else AMEX_HEADER)
            ln = 1
            for r in rows:
                ln += 1
                if fmt == "chase_card":
                    txn = r.get("txn", r["date"])
                    post = txn + dt.timedelta(days=R.choice([0, 1, 1, 2, 3])) if r["typ"] != "Payment" else txn
                    typ = r["typ"] if r["amt"] < 0 else "Sale"
                    if r["amt"] < 0 and typ == "Sale":
                        typ = "Return"
                    w.writerow([txn.strftime("%m/%d/%Y"), post.strftime("%m/%d/%Y"), r["desc"], r["cat"] if typ != "Payment" else "",
                                typ, f2(-r["amt"]) if r["amt"] != 0 else "0.00", ""])
                else:
                    w.writerow([r["date"].strftime("%m/%d/%Y"), r["desc"], f2(r["amt"]) if r["amt"] != 0 else "0.00"])
                if r["sid"] is not None:
                    lines_of.setdefault(r["sid"], []).append(ln)
        else:
            rows = sorted(self.rows, key=lambda r: (r["date"], r["amt"] > 0, r["desc"]))
            # beginning balance: high enough to stay positive
            bal, low = 0.0, 0.0
            for r in rows:
                bal -= r["amt"]
                low = min(low, bal)
            begin = round(R.uniform(800, 4500) - low, 2)
            credits = round(sum(-r["amt"] for r in rows if r["amt"] < 0), 2)
            debits = round(sum(-r["amt"] for r in rows if r["amt"] > 0), 2)
            ending = round(begin + credits + debits, 2)
            sd, ed = self.start.strftime("%m/%d/%Y"), self.end.strftime("%m/%d/%Y")
            w.writerow(["Description", "", "Summary Amt."])
            w.writerow(["Beginning balance as of " + sd, "", money_th(begin)])
            w.writerow(["Total credits", "", money_th(credits)])
            w.writerow(["Total debits", "", money_th(debits)])
            w.writerow(["Ending balance as of " + ed, "", money_th(ending)])
            out.write("\n")
            w.writerow(BOFA_HEADER)
            w.writerow([sd, "Beginning balance as of " + sd, "", money_th(begin)])
            ln = 8
            bal = begin
            for r in rows:
                ln += 1
                bal = round(bal - r["amt"], 2)
                w.writerow([r["date"].strftime("%m/%d/%Y"), r["desc"], f2(-r["amt"]) if r["amt"] != 0 else "0.00", money_th(bal)])
                if r["sid"] is not None:
                    lines_of.setdefault(r["sid"], []).append(ln)
        with open(path, "w", newline="") as fh:
            fh.write(out.getvalue())
        series = []
        for sid, s in enumerate(self.series):
            s = dict(s)
            s["lines"] = sorted(lines_of.get(sid, []))
            series.append(s)
        return series, out.getvalue().count("\n")


def build():
    truth, tokens = {}, {}
    people = PEOPLE[:]
    R.shuffle(people)
    for i in range(34):
        fmt = FMTS[i % 3]
        f = File(i + 1, fmt, people[i])
        name = "s%02d_%s.csv" % (i + 1, fmt)
        plan = (["monthly"] * R.randint(2, 4) + ["yearly"] * R.randint(1, 2) + ["price_increase"] * R.randint(1, 2)
                + ["trial_to_paid"] * R.randint(1, 2))
        R.shuffle(plan)
        n_local = 0
        for kind in plan:
            if kind == "yearly":
                m = f.pick(YEARLY)
            elif kind == "monthly":
                want_local = R.random() < 0.6
                m = f.pick(MONTHLY, lambda x, want_local=want_local: x["local"] == want_local)
            elif kind == "trial_to_paid":
                m = f.pick(MONTHLY, lambda x: max(x["prices"]) >= 4.99)
            else:
                m = f.pick(MONTHLY, lambda x: True)
            f.sub_series(kind, m)
        bank = fmt == "bofa_checking"
        n_look = R.randint(2, 4)
        for j in range(n_look):
            if bank and j < 2:
                m = f.pick(LOOKALIKE, lambda x: x["where"] == "bank")
            else:
                m = f.pick(LOOKALIKE, lambda x: x["where"] == "any")
            f.look_series(m)
        target = R.randint(110, 360)
        cur = len(f.rows)
        extra_pay = f.N if not bank else f.N * 2.3 + 3
        f.noise(max(25, int(target - cur - extra_pay)))
        f.money_flows()
        series, nlines = f.write(os.path.join(HERE, name))
        truth[name] = {"format": fmt, "series": series}
        tokens[name] = [{"merchant": nm, "tokens": tk} for (_sid, tk, nm) in f.tokens_used]
    with open(os.path.join(HERE, "truth.json"), "w") as fh:
        json.dump(truth, fh, indent=1)
    with open(os.path.join(HERE, "merchant_tokens.json"), "w") as fh:
        json.dump(tokens, fh, indent=1)


if __name__ == "__main__":
    build()
