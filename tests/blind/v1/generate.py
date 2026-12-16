#!/usr/bin/env python3
"""Generate synthetic bank/card statement CSVs with labelled subscription series.

All people, accounts and small businesses are fictional. Seeded, so reruns give
identical output. Writes s01..s34 CSV files and truth.json into this folder.
"""
import csv
import io
import json
import os
import random
import string
from calendar import monthrange
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
SEED = 20261213
N_FILES = 34

# ---------------------------------------------------------------- helpers

def digits(rng, n):
    return "".join(rng.choice(string.digits) for _ in range(n))


def alnum(rng, n):
    return "".join(rng.choice(string.ascii_uppercase + string.digits) for _ in range(n))


def fill(rng, tpl, ctx):
    """Fill placeholders: {n4} digits, {a8} alnum, {CITY} {ST} {INDN} {store} ..."""
    out = tpl
    for k, v in ctx.items():
        out = out.replace("{" + k + "}", v)
    while "{n" in out:
        i = out.index("{n")
        j = out.index("}", i)
        n = int(out[i + 2:j])
        out = out[:i] + digits(rng, n) + out[j + 1:]
    while "{a" in out:
        i = out.index("{a")
        j = out.index("}", i)
        n = int(out[i + 2:j])
        out = out[:i] + alnum(rng, n) + out[j + 1:]
    return out


def add_months(y, m, k):
    t = y * 12 + (m - 1) + k
    return t // 12, t % 12 + 1


def month_day(y, m, d):
    return date(y, m, min(d, monthrange(y, m)[1]))


def money(x):
    return f"{x:.2f}"


def bal_fmt(x):
    return f"{x:,.2f}"


CITIES = [("AUSTIN", "TX"), ("DENVER", "CO"), ("COLUMBUS", "OH"), ("RALEIGH", "NC"),
          ("PORTLAND", "OR"), ("TAMPA", "FL"), ("MADISON", "WI"), ("SACRAMENTO", "CA"),
          ("CHARLOTTE", "NC"), ("PHOENIX", "AZ"), ("MINNEAPOLIS", "MN"), ("SEATTLE", "WA"),
          ("ATLANTA", "GA"), ("BOISE", "ID"), ("RICHMOND", "VA"), ("NASHVILLE", "TN"),
          ("OAKLAND", "CA"), ("PITTSBURGH", "PA"), ("ALBANY", "NY"), ("TUCSON", "AZ")]

FIRST = ["Jordan", "Priya", "Marcus", "Elena", "Tobias", "Keiko", "Dana", "Rafael", "Imani",
         "Owen", "Sofia", "Darnell", "Mei", "Lucas", "Anika", "Grant", "Yesenia", "Hollis",
         "Nadia", "Theo", "Brianna", "Caleb", "Ingrid", "Mateo", "Leah", "Wesley", "Farah",
         "Quinn", "Rosa", "Desmond", "Talia", "Victor", "Juniper", "Malik"]
LAST = ["Halvorsen", "Okafor", "Brightwater", "Delacroix", "Venkataraman", "Pruitt", "Castellano",
        "Whitlock", "Nakamura", "Ferreira", "Abernathy", "Lindqvist", "Mbeki", "Ostrowski",
        "Quintero", "Saffold", "Tremblay", "Underhill", "Vasquez-Lowe", "Winslow", "Yarbrough",
        "Zielinski", "Ashcombe", "Barrowman", "Coldwell", "Dunmore", "Ellery", "Fairbanks",
        "Gallardo", "Hargrove", "Iverson", "Jessup", "Kowalczyk", "Larkspur"]
P2P_NAMES = ["MARIA LOPEZ", "KEVIN TRAN", "ASHLEY BROOKS", "DEVON PRICE", "NINA KAPOOR",
             "SAM ELDRIDGE", "CHLOE RAMSEY", "TYLER OGDEN", "JASMINE COLE", "BEN FORTUNE",
             "OLIVIA STRAND", "ROHAN MEHTA"]

# ---------------------------------------------------------------- subscription pool
# desc: card descriptor templates (first is the main one).
# bofa: "card" (CHECKCARD/PURCHASE wrapper) or an ACH template.
# kinds: monthly [prices] / yearly [prices] / pi [(old,new)] / trial [(trial,full,max_trial_months)]
SUBS = [
    dict(name="Netflix", brand="netflix", cat="Entertainment",
         desc=["NETFLIX.COM", "NETFLIX.COM LOS GATOS CA", "NETFLIX.COM 866-579-7172 CA"],
         monthly=[7.99, 17.99, 24.99], pi=[(15.49, 17.99), (6.99, 7.99), (22.99, 24.99)]),
    dict(name="Spotify", brand="spotify", cat="Entertainment",
         desc=["SPOTIFY USA", "Spotify USA", "SPOTIFY USA NEW YORK NY"],
         monthly=[11.99, 16.99, 5.99], pi=[(10.99, 11.99), (16.99, 19.99), (14.99, 16.99)]),
    dict(name="Hulu", brand="hulu", cat="Entertainment",
         desc=["HLU*HULU {n8}-U HULU.COM/BILL CA", "HLU*Hulu {n8}-U HULU.COM/BILL", "HLU*HULU {n8}-U"],
         monthly=[9.99, 18.99], pi=[(7.99, 9.99), (14.99, 17.99)], trial=[(0.99, 9.99, 3)]),
    dict(name="YouTube Premium", brand="google", cat="Entertainment",
         desc=["GOOGLE *YouTubePremium g.co/helppay#CA", "GOOGLE *YOUTUBEPREMIUM G.CO/HELPPAY#",
               "YOUTUBE RED 855-836-3987 CA"],
         monthly=[13.99, 22.99], pi=[(11.99, 13.99), (17.99, 22.99)], trial=[(0.00, 13.99, 1)]),
    dict(name="Google One", brand="google", cat="Bills & Utilities",
         desc=["GOOGLE *Google One g.co/helppay#CA", "GOOGLE *GOOGLE ONE G.CO/HELPPAY#"],
         monthly=[1.99, 2.99, 9.99], yearly=[19.99, 99.99]),
    dict(name="Apple iCloud+", brand="apple", cat="Bills & Utilities",
         desc=["APPLE.COM/BILL 866-712-7753 CA", "APPLE.COM/BILL", "APPLE.COM/BILL CUPERTINO CA"],
         monthly=[0.99, 2.99, 9.99]),
    dict(name="Adobe Creative Cloud", brand="adobe", cat="Shopping",
         desc=["ADOBE CREATIVE CLOUD", "ADOBE *CREATIVE CLOUD 408-536-6000 CA", "ADOBE CREATIVE CLO"],
         monthly=[59.99, 22.99], pi=[(52.99, 59.99), (19.99, 22.99)], yearly=[263.88]),
    dict(name="Adobe Photography Plan", brand="adobe", cat="Shopping",
         desc=["ADOBE PHOTOGPHY PLAN", "ADOBE *PHOTOGPHY PLAN 408-536-6000 CA", "ADOBE PHOTOGPHY P"],
         monthly=[11.99, 19.99], pi=[(9.99, 11.99), (9.99, 14.99)]),
    dict(name="Dropbox", brand="dropbox", cat="Bills & Utilities",
         desc=["DROPBOX*{a8} DB.TT/CCHELP CA", "Dropbox*{a8} db.tt/cchelp CA", "DROPBOX DB.TT/CCHELP"],
         monthly=[11.99, 19.99], yearly=[119.88, 199.00], pi=[(9.99, 11.99)]),
    dict(name="Microsoft 365", brand="microsoft", cat="Shopping",
         desc=["MICROSOFT*MICROSOFT 365 MSBILL.INFO WA", "MSFT *MICROSOFT 365", "MSFT * E0{n9} MSBILL.INFO WA"],
         monthly=[9.99, 12.99], yearly=[99.99, 129.99, 69.99], pi=[(6.99, 9.99), (9.99, 12.99)]),
    dict(name="Xbox Game Pass", brand="microsoft", cat="Entertainment",
         desc=["MICROSOFT*XBOX MSBILL.INFO WA", "MSFT *XBOX GAME PASS", "Microsoft*Xbox msbill.info WA"],
         monthly=[16.99], pi=[(14.99, 16.99), (16.99, 19.99)], trial=[(1.00, 16.99, 1)]),
    dict(name="ChatGPT Plus", brand="openai", cat="Shopping",
         desc=["OPENAI *CHATGPT SUBSCR", "CHATGPT SUBSCRIPTION", "OPENAI HTTPSOPENAI.C CA"],
         monthly=[20.00]),
    dict(name="Planet Fitness", brand="planetfit", cat="Health & Wellness",
         desc=["ABC*PLANET FITNESS", "PLANET FIT CLUB FEES", "{n4} PLANET FITNESS {CITY} {ST}"],
         bofa="PLANET FIT DES:CLUB FEES ID:{n10} INDN:{INDN} CO ID:1710602737 PPD",
         monthly=[24.99, 10.00], pi=[(10.00, 15.00), (22.99, 24.99)], trial=[(1.00, 15.00, 1)],
         yearly=[49.00, 39.00]),
    dict(name="DoorDash DashPass", brand="doordash", cat="Food & Drink",
         desc=["DOORDASH DASHPASS", "DD *DOORDASHDASHPASS", "DD DOORDASHDASHPASS"],
         monthly=[9.99], yearly=[96.00], trial=[(0.00, 9.99, 1)]),
    dict(name="Tinder", brand="tinder", cat="Personal",
         desc=["TINDER CA", "TINDER", "GOTINDER.COM/HELP"],
         monthly=[24.99, 39.99], pi=[(24.99, 29.99), (29.99, 39.99)]),
    dict(name="Hinge", brand="hinge", cat="Personal",
         desc=["HINGE* SUBSCRIPTION", "HINGE*HNG {n6} NEW YORK NY", "Hinge Subscription"],
         monthly=[29.99, 49.99], trial=[(9.99, 29.99, 1)]),
    dict(name="NordVPN", brand="nordvpn", cat="Shopping",
         desc=["NORDVPN.COM", "NORDVPN* NORDSEC 8444371000", "NORD*NORDVPN.COM"],
         monthly=[12.99], yearly=[99.00, 59.88], pi=[(11.99, 12.99)]),
    dict(name="ExpressVPN", brand="expressvpn", cat="Shopping",
         desc=["EXPRESSVPN.COM", "EXPRESSVPN * {a6}", "PADDLE.NET* EXPRESSVPN"],
         monthly=[12.95], yearly=[99.95, 116.95]),
    dict(name="Disney+", brand="disney", cat="Entertainment",
         desc=["DISNEY PLUS 888-905-7888 CA", "Disney Plus 888-905-7888 CA", "DISNEYPLUS BURBANK CA"],
         monthly=[9.99, 15.99], pi=[(7.99, 10.99), (13.99, 15.99), (9.99, 11.99)]),
    dict(name="Max", brand="max", cat="Entertainment",
         desc=["MAX.COM 855-442-6629 NY", "HBO MAX 855-442-6629 NY", "MAX.COM"],
         monthly=[16.99, 9.99], pi=[(15.99, 16.99), (9.99, 10.99)]),
    dict(name="Paramount+", brand="paramount", cat="Entertainment",
         desc=["PARAMOUNT+ 888-274-5343 CA", "PARAMOUNT PLUS 888-274-5343", "CBS*PARAMOUNT+ 888-274-5343 CA"],
         monthly=[7.99, 12.99], pi=[(5.99, 7.99), (11.99, 12.99)], trial=[(2.99, 7.99, 3)]),
    dict(name="Peacock", brand="peacock", cat="Entertainment",
         desc=["PEACOCK TV", "PEACOCK {a5} NEW YORK NY", "PEACOCKTV.COM NY"],
         monthly=[7.99, 13.99], pi=[(5.99, 7.99), (7.99, 10.99)], trial=[(1.99, 7.99, 2)]),
    dict(name="SiriusXM", brand="siriusxm", cat="Entertainment",
         desc=["SXM*SIRIUSXM.COM/ACCT 888-635-5144 NY", "SIRIUSXM.COM/ACCT 888-635-5144 NY",
               "SXM*SIRIUSXM.CO 888-635-5144 NY"],
         monthly=[10.99, 18.99], pi=[(9.99, 10.99), (17.99, 18.99)], trial=[(1.00, 10.99, 3)]),
    dict(name="Audible", brand="audible", cat="Entertainment",
         desc=["Audible*{a9} Amzn.com/billNJ", "AUDIBLE*{a9} ADBL.CO/PYMT NJ", "Audible*{a9}"],
         monthly=[14.95], trial=[(0.99, 14.95, 3)], yearly=[149.50]),
    dict(name="Kindle Unlimited", brand="kindle", cat="Shopping",
         desc=["Kindle Svcs*{a9} 888-802-3080 WA", "KINDLE SVCS*{a9}", "Kindle Unltd*{a9}"],
         monthly=[11.99], pi=[(9.99, 11.99)], trial=[(0.99, 11.99, 2)]),
    dict(name="Amazon Prime", brand="amazonprime", cat="Shopping",
         desc=["Amazon Prime*{a9} Amzn.com/bill WA", "AMAZONPRIME MEMBER AMZN.COM/PRME WA", "Amazon Prime*{a9}"],
         monthly=[14.99], yearly=[139.00, 119.00], pi=[(12.99, 14.99)]),
    dict(name="Costco Membership", brand="costco", cat="Shopping",
         desc=["COSTCO *ANNUAL RENEWAL", "COSTCO *ANNUAL RENEWAL 800-774-2678 WA"],
         yearly=[65.00, 130.00, 60.00, 120.00]),
    dict(name="Sam's Club Membership", brand="samsclub", cat="Shopping",
         desc=["SAMSCLUB.COM MEMBERSHIP AR", "SAMS CLUB MEMBERSHIP 888-746-7726 AR"],
         yearly=[50.00, 110.00]),
    dict(name="BJ's Membership", brand="bjs", cat="Shopping",
         desc=["BJS MEMBERSHIP FEE 800-257-2582 MA", "BJ'S WHOLESALE MEMBERSHIP"],
         yearly=[55.00, 110.00]),
    dict(name="Norton", brand="norton", cat="Shopping",
         desc=["NORTON *AP{n9}", "NORTON ANNUAL RENEWAL", "NORTONLIFELOCK"],
         yearly=[99.99, 89.99, 119.99]),
    dict(name="McAfee", brand="mcafee", cat="Shopping",
         desc=["MCAFEE.COM 866-622-3911 TX", "MCAFEE *SUBSCRIPTION", "MCAFEE.COM"],
         yearly=[119.99, 89.99]),
    dict(name="1Password", brand="1password", cat="Shopping",
         desc=["1PASSWORD.COM", "1PASSWORD.COM TORONTO ON", "PAYPAL *1PASSWORD 402-935-7733 CA"],
         yearly=[35.88, 59.88], monthly=[2.99, 4.99]),
    dict(name="GoDaddy", brand="godaddy", cat="Shopping",
         desc=["GODADDY.COM 480-5058855 AZ", "DNH*GODADDY.COM 480-505-8855 AZ", "GODADDY.COM"],
         yearly=[21.99, 19.99, 24.17]),
    dict(name="Squarespace", brand="squarespace", cat="Shopping",
         desc=["SQUARESPACE INC. 646-580-3456 NY", "SQUARESPACE INC. NEW YORK NY", "SQUARESPACE INC. HTTPSSQUARESP NY"],
         yearly=[192.00, 276.00], monthly=[23.00, 33.00]),
    dict(name="Calm", brand="calm", cat="Health & Wellness",
         desc=["CALM.COM SAN FRANCISCO CA", "CALM.COM", "CALM APP*SUBSCRIPTION"],
         yearly=[69.99]),
    dict(name="Headspace", brand="headspace", cat="Health & Wellness",
         desc=["HEADSPACE.COM SANTA MONICA CA", "HEADSPACE* SUBSCRIPTION", "HEADSPACE.COM"],
         monthly=[12.99], yearly=[69.99], trial=[(0.00, 12.99, 1)]),
    dict(name="Duolingo", brand="duolingo", cat="Personal",
         desc=["DUOLINGO PITTSBURGH PA", "DUOLINGO.COM", "DUOLINGO INC"],
         monthly=[12.99], yearly=[59.99, 83.99]),
    dict(name="Strava", brand="strava", cat="Health & Wellness",
         desc=["STRAVA* SUBSCRIPTION SAN FRANCISCO CA", "STRAVA.COM", "STRAVA INC"],
         monthly=[11.99], yearly=[79.99, 59.99], pi=[(7.99, 11.99)]),
    dict(name="AllTrails", brand="alltrails", cat="Health & Wellness",
         desc=["ALLTRAILS* PLUS SAN FRANCISCO CA", "ALLTRAILS.COM", "ALLTRAILS INC"],
         yearly=[35.99, 79.99]),
    dict(name="Walmart+", brand="walmart", cat="Shopping",
         desc=["WALMART+ MEMBERSHIP 800-925-6278 AR", "WAL-MART+ MEMBERSHIP", "WALMART.COM+ MEMBERSHIP AR"],
         monthly=[12.95], yearly=[98.00], trial=[(0.00, 12.95, 1)]),
    dict(name="Uber One", brand="uber", cat="Travel",
         desc=["UBER *ONE MEMBERSHIP HELP.UBER.COM CA", "UBER *ONE HELP.UBER.COM", "UBER ONE MEMBERSHIP"],
         monthly=[9.99], yearly=[96.00], trial=[(0.00, 9.99, 1)]),
    dict(name="Instacart+", brand="instacart", cat="Groceries",
         desc=["INSTACART+ MEMBERSHIP SAN FRANCISCO CA", "IC* INSTACART+ MEMBERSHIP", "INSTACART+"],
         monthly=[9.99], yearly=[99.00], trial=[(0.00, 9.99, 1)]),
    dict(name="Patreon", brand="patreon", cat="Entertainment",
         desc=["PATREON* MEMBERSHIP INTERNET CA", "Patreon* Membership", "PATREON* MEMBERSHIP"],
         monthly=[5.00, 10.00, 8.00], drift=True),
    dict(name="Canva", brand="canva", cat="Shopping",
         desc=["CANVA* I0{n7} SURRY HILLS", "CANVA* {a8}", "Canva* I0{n7}"],
         monthly=[14.99, 15.00], yearly=[119.99, 120.00], pi=[(12.99, 14.99)]),
    dict(name="Grammarly", brand="grammarly", cat="Shopping",
         desc=["GRAMMARLY CO* {a7} GRAMMARLY.COM CA", "GRAMMARLY* PREMIUM", "GRAMMARLY.COM CA"],
         monthly=[30.00, 12.00], yearly=[144.00]),
    dict(name="LinkedIn Premium", brand="linkedin", cat="Personal",
         desc=["LINKEDIN.COM 650-687-3555 CA", "LINKEDIN 855-6535653 CA", "LINKEDIN.COM MOUNTAIN VIEWCA"],
         monthly=[39.99, 29.99], pi=[(29.99, 39.99)], trial=[(0.00, 39.99, 1)]),
    dict(name="Peloton App", brand="peloton", cat="Health & Wellness",
         desc=["PELOTON* APP MEMBERSHIP NEW YORK NY", "PELOTON INTERACTIVE NY", "PELOTON*MEMBERSHIP"],
         monthly=[12.99, 24.00], pi=[(12.99, 13.99), (44.00, 49.00)]),
    dict(name="PlayStation Plus", brand="sony", cat="Entertainment",
         desc=["PLAYSTATION NETWORK 877-971-7669 CA", "SONY INTERACTIVE ENTMT", "PlayStation Network"],
         monthly=[9.99, 17.99], yearly=[79.99, 59.99], pi=[(9.99, 10.99), (14.99, 17.99)]),
    dict(name="Crunch Fitness", brand="crunch", cat="Health & Wellness",
         desc=["CRUNCH FITNESS #{n3} {CITY} {ST}", "CRUNCH FITNESS {CITY}", "ABC*CRUNCH FITNESS"],
         bofa="CRUNCH FITNESS DES:DUES ID:{n9} INDN:{INDN} CO ID:{n10} WEB",
         monthly=[29.99, 24.99], pi=[(21.99, 24.99), (24.99, 29.99)], trial=[(1.00, 24.99, 1)]),
    dict(name="Ironside Strength Club", brand="ironside", cat="Health & Wellness",
         desc=["SQ *IRONSIDE STRENGTH CL", "SQ *IRONSIDE STRENGTH CLUB", "SQ *IRONSIDE STRENG"],
         bofa="IRONSIDE STRENGTH DES:DUES ID:{n8} INDN:{INDN} CO ID:{n10} PPD",
         monthly=[79.00, 99.00], pi=[(79.00, 89.00)], drift=True),
    dict(name="Vertex Climbing", brand="vertex", cat="Health & Wellness",
         desc=["ABC*VERTEX CLIMBING", "ABC*VERTEX CLIMBING GYM", "VERTEX CLIMBING {CITY} {ST}"],
         monthly=[85.00, 72.00], trial=[(29.00, 85.00, 1)]),
    dict(name="Wall Street Journal", brand="wsj", cat="Bills & Utilities",
         desc=["WSJ DIGITAL 800-568-7625 NJ", "DOW JONES WSJ 800-568-7625", "WSJ DIGITAL SUB"],
         monthly=[38.99], trial=[(4.00, 38.99, 3)]),
    dict(name="Washington Post", brand="wapo", cat="Bills & Utilities",
         desc=["WP DIGITAL SUBSCRIPTN WASHINGTON DC", "WASHINGTON POST 800-477-4679 DC", "WP DIGITAL SUBSCRIPTN"],
         monthly=[12.00], trial=[(1.00, 12.00, 2)], pi=[(10.00, 12.00)]),
    dict(name="Starz", brand="starz", cat="Entertainment",
         desc=["STARZ ENTERTAINMENT 855-247-9175 CO", "STARZ.COM", "STARZ ENTERTAINMENT"],
         monthly=[9.99], trial=[(2.99, 9.99, 3)], pi=[(8.99, 9.99)]),
    dict(name="Babbel", brand="babbel", cat="Personal",
         desc=["BABBEL.COM BERLIN", "BABBEL GMBH", "BABBEL.COM"],
         monthly=[17.95], yearly=[83.40]),
    dict(name="Notion", brand="notion", cat="Shopping",
         desc=["NOTION LABS, INC. SAN FRANCISCO CA", "NOTION LABS, INC.", "NOTION.SO"],
         monthly=[10.00, 12.00], yearly=[96.00]),
    dict(name="Bitwarden", brand="bitwarden", cat="Shopping",
         desc=["BITWARDEN INC", "BITWARDEN INC SANTA BARBARA CA"], yearly=[10.00, 40.00]),
    dict(name="Proton", brand="proton", cat="Shopping",
         desc=["PROTON AG", "PROTON AG GENEVA", "PROTONMAIL"], yearly=[47.88, 119.88], monthly=[4.99, 9.99]),
    dict(name="Malwarebytes", brand="malwarebytes", cat="Shopping",
         desc=["MALWAREBYTES 408-852-4180 CA", "MALWAREBYTES INC", "MALWAREBYTES.COM"], yearly=[44.99, 79.99]),
    dict(name="AAA Membership", brand="aaa", cat="Travel",
         desc=["AAA MEMBERSHIP {n10}", "AAA CLUB ALLIANCE DUES", "AAA MEMBERSHIP"], yearly=[64.00, 119.00]),
    dict(name="Namecheap", brand="namecheap", cat="Shopping",
         desc=["NAMECHEAP.COM 323-375-2822 AZ", "NAMECHEAP.COM", "NAMECHEAP* {a8}"], yearly=[13.98, 15.16]),
    dict(name="Sweet Sprout Meal Plan", brand="sweetsprout", cat="Food & Drink",
         desc=["SP SWEETSPROUT MEALS", "SP SWEETSPROUT MEALS CHICAGO IL", "SP * SWEETSPROUT MEAL PLAN"],
         monthly=[59.99, 79.99], trial=[(19.99, 59.99, 1)], pi=[(59.99, 64.99)]),
]

# ---------------------------------------------------------------- lookalike pool
# ltype drives the cadence/amount model. formats: which file formats it fits.
LOOK = [
    dict(name="Whole Foods", brand="wholefoods", ltype="grocery", cat="Groceries",
         desc=["WHOLEFDS {LOC} #{STORE}", "WHOLEFDS {LOC}#{STORE}", "WHOLEFDS {LOC} {STORE}"],
         lo=18, hi=185, formats="CAB"),
    dict(name="Trader Joe's", brand="traderjoes", ltype="grocery", cat="Groceries",
         desc=["TRADER JOE'S #{STORE} QPS {CITY} {ST}", "TRADER JOE S #{STORE} QPS", "TRADER JOE'S #{STORE}"],
         lo=14, hi=140, formats="CAB"),
    dict(name="Kroger", brand="kroger", ltype="grocery", cat="Groceries",
         desc=["KROGER #{STORE}", "KROGER #{STORE} {CITY} {ST}", "KROGER {STORE}"],
         lo=22, hi=210, formats="CAB"),
    dict(name="Safeway", brand="safeway", ltype="grocery", cat="Groceries",
         desc=["SAFEWAY #{STORE}", "SAFEWAY {STORE} {CITY} {ST}", "SAFEWAY #{STORE} {CITY}"],
         lo=15, hi=175, formats="CAB"),
    dict(name="Publix", brand="publix", ltype="grocery", cat="Groceries",
         desc=["PUBLIX #{STORE}", "PUBLIX SUPER MAR {STORE} {CITY} {ST}", "PUBLIX #{STORE} {CITY}"],
         lo=20, hi=190, formats="CAB"),
    dict(name="H-E-B", brand="heb", ltype="grocery", cat="Groceries",
         desc=["H-E-B #{STORE}", "H-E-B #{STORE} {CITY} {ST}", "HEB FOOD #{STORE}"],
         lo=25, hi=230, formats="CAB"),
    dict(name="Aldi", brand="aldi", ltype="grocery", cat="Groceries",
         desc=["ALDI {STORE}", "ALDI {STORE} {CITY} {ST}", "ALDI #{STORE}"],
         lo=12, hi=110, formats="CAB"),
    dict(name="Walmart", brand="walmart", ltype="grocery", cat="Shopping",
         desc=["WM SUPERCENTER #{STORE}", "WAL-MART #{STORE}", "WM SUPERCENTER #{STORE} {CITY} {ST}"],
         lo=9, hi=160, formats="CAB"),
    dict(name="Costco Warehouse", brand="costco", ltype="grocery_sparse", cat="Shopping",
         desc=["COSTCO WHSE #{STORE}", "COSTCO WHSE #{STORE} {CITY} {ST}", "COSTCO WHSE #{STORE}"],
         lo=60, hi=420, formats="CAB"),
    dict(name="Starbucks", brand="starbucks", ltype="coffee", cat="Food & Drink",
         desc=["STARBUCKS STORE {n5}", "STARBUCKS {n8} {CITY} {ST}", "STARBUCKS STORE {n5} {CITY}"],
         lo=3.95, hi=11.80, formats="CAB"),
    dict(name="Dunkin'", brand="dunkin", ltype="coffee", cat="Food & Drink",
         desc=["DUNKIN #{n6} Q35", "DUNKIN #{n6}", "DD/BR #{n6} Q35"],
         lo=2.89, hi=9.45, formats="CAB"),
    dict(name="Little Ember Coffee", brand="littleember", ltype="coffee", cat="Food & Drink",
         desc=["SQ *LITTLE EMBER COFFEE", "SQ *LITTLE EMBER COFFEE {CITY} {ST}", "SQ *LITTLE EMBER COFF"],
         lo=4.25, hi=13.50, formats="CAB"),
    dict(name="Bluebird Bakehouse", brand="bluebird", ltype="coffee", cat="Food & Drink",
         desc=["TST* BLUEBIRD BAKEHOUSE", "TST* BLUEBIRD BAKEHOUSE {CITY}", "TST*BLUEBIRD BAKEHOUSE"],
         lo=5.10, hi=18.75, formats="CAB"),
    dict(name="Shell", brand="shell", ltype="gas", cat="Gas",
         desc=["SHELL OIL {n11}", "SHELL OIL {n11} {CITY} {ST}", "SHELL SERVICE STATION"],
         lo=24, hi=72, formats="CAB"),
    dict(name="Chevron", brand="chevron", ltype="gas", cat="Gas",
         desc=["CHEVRON {n7}", "CHEVRON {n7} {CITY} {ST}", "CHEVRON 0{n6}"],
         lo=28, hi=78, formats="CAB"),
    dict(name="ExxonMobil", brand="exxon", ltype="gas", cat="Gas",
         desc=["EXXONMOBIL {n8}", "EXXON {n11} {CITY} {ST}", "EXXONMOBIL {n8} {CITY} {ST}"],
         lo=22, hi=68, formats="CAB"),
    dict(name="Wawa", brand="wawa", ltype="gas", cat="Gas",
         desc=["WAWA {n4}", "WAWA {n4} {CITY} {ST}", "WAWA #{n4}"],
         lo=8, hi=61, formats="CAB"),
    dict(name="Chipotle", brand="chipotle", ltype="restaurant", cat="Food & Drink",
         desc=["CHIPOTLE {n4}", "CHIPOTLE ONLINE", "CHIPOTLE {n4} {CITY} {ST}"],
         lo=10.45, hi=34.20, formats="CAB"),
    dict(name="Sweetgreen", brand="sweetgreen", ltype="restaurant", cat="Food & Drink",
         desc=["SWEETGREEN {CITY}", "SWEETGREEN {CITY} {ST}", "SWEETGREEN ONLINE"],
         lo=12.95, hi=31.40, formats="CAB"),
    dict(name="Saffron Table", brand="saffron", ltype="restaurant", cat="Food & Drink",
         desc=["TST* SAFFRON TABLE", "TST* SAFFRON TABLE - {CITY}", "TST*SAFFRON TABLE"],
         lo=22, hi=96, formats="CAB"),
    dict(name="Uber", brand="uber", ltype="ride", cat="Travel",
         desc=["UBER *TRIP HELP.UBER.COM CA", "UBER *TRIP", "UBER   *TRIP HELP.UBER.COM"],
         lo=8.9, hi=52, formats="CAB"),
    dict(name="Lyft", brand="lyft", ltype="ride", cat="Travel",
         desc=["LYFT *RIDE {DOW} {HR}", "LYFT   *RIDE {DOW} {HR}", "LYFT *RIDE {DOW} {HR}"],
         lo=7.5, hi=46, formats="CAB"),
    dict(name="DoorDash", brand="doordash", ltype="ride", cat="Food & Drink",
         desc=["DD *DOORDASH {REST}", "DOORDASH*{REST}", "DD *DOORDASH {REST} 855-973-1040 CA"],
         lo=16, hi=64, formats="CAB"),
    dict(name="Amazon Marketplace", brand="amazonmkt", ltype="amazon", cat="Shopping",
         desc=["AMZN Mktp US*{a9}", "Amazon.com*{a9}", "AMZN Mktp US*{a9} Amzn.com/bill WA"],
         lo=6.49, hi=189.99, formats="CAB"),
    dict(name="PG&E", brand="pge", ltype="utility", cat="Bills & Utilities",
         desc=["PGANDE WEB ONLINE", "PG&E WEBRECURRING", "PGANDE WEB ONLINE {n6}"],
         bofa="PGANDE DES:WEB ONLINE ID:{n11} INDN:{INDN} CO ID:{n10} WEB",
         lo=48, hi=236, formats="CAB"),
    dict(name="Duke Energy", brand="duke", ltype="utility", cat="Bills & Utilities",
         desc=["DUKE ENERGY PAYMENT", "DUKE-ENERGY 800-777-9898 NC", "DUKEENERGY BILL PAY"],
         bofa="DUKE ENERGY DES:BILL PAY ID:{n10} INDN:{INDN} CO ID:{n10} WEB",
         lo=62, hi=244, formats="CAB"),
    dict(name="City Water Utility", brand="citywater", ltype="utility", cat="Bills & Utilities",
         desc=["CITY OF {CITY} UTILITIES", "CITY OF {CITY} UTIL BILLING", "{CITY} WATER UTIL"],
         bofa="CITY OF {CITY} DES:UTILITY ID:{n9} INDN:{INDN} CO ID:{n10} PPD",
         lo=31, hi=118, formats="CAB"),
    # bank-only lookalikes
    dict(name="RENT_PM", brand="rent", ltype="rent", cat="", desc=[], formats="B"),
    dict(name="RENT_ZELLE", brand="rentz", ltype="rent_zelle", cat="", desc=[], formats="B"),
    dict(name="Toyota Financial Services", brand="toyota", ltype="loan", cat="",
         desc=[], bofa="TOYOTA MOTOR CR DES:TMCC PMT ID:{n10} INDN:{INDN} CO ID:{n10} PPD",
         lo=289, hi=612, formats="B"),
    dict(name="Capstone Auto Finance", brand="capstone", ltype="loan", cat="",
         desc=[], bofa="CAPSTONE AUTO FIN DES:AUTO PMT ID:{n8} INDN:{INDN} CO ID:{n10} WEB",
         lo=245, hi=530, formats="B"),
    dict(name="Nelnet", brand="nelnet", ltype="loan", cat="",
         desc=[], bofa="NELNET DES:NELNET LN ID:{n10} INDN:{INDN} CO ID:{n10} PPD",
         lo=180, hi=420, formats="B"),
    dict(name="MOHELA", brand="mohela", ltype="loan", cat="",
         desc=[], bofa="MOHELA DES:STUDNTLOAN ID:{n10} INDN:{INDN} CO ID:{n10} PPD",
         lo=150, hi=390, formats="B"),
    dict(name="Rocket Mortgage", brand="rocket", ltype="loan", cat="",
         desc=[], bofa="ROCKET MORTGAGE DES:MTG PYMT ID:{n10} INDN:{INDN} CO ID:{n10} PPD",
         lo=1450, hi=2950, formats="B"),
    dict(name="ZELLE_P2P", brand="zellep2p", ltype="p2p", cat="", desc=[], formats="B"),
    dict(name="Venmo", brand="venmo", ltype="venmo", cat="", desc=[],
         bofa="VENMO DES:PAYMENT ID:{n10} INDN:{INDN} CO ID:{n10} WEB", lo=12, hi=240, formats="B"),
    dict(name="Chase Card Payment", brand="chasecard", ltype="cardpay", cat="", desc=[],
         bofa="CHASE CREDIT CRD DES:EPAY ID:{n10} INDN:{INDN} CO ID:{n10} WEB", lo=180, hi=2400, formats="B"),
    dict(name="American Express Payment", brand="amexcard", ltype="cardpay", cat="", desc=[],
         bofa="AMERICAN EXPRESS DES:ACH PMT ID:{a5}{n6} INDN:{INDN} CO ID:{n10} CCD", lo=150, hi=2100, formats="B"),
    dict(name="Citi Card Payment", brand="citicard", ltype="cardpay", cat="", desc=[],
         bofa="CITI CARD ONLINE DES:PAYMENT ID:{n15} INDN:{INDN} CO ID:CITICARDAP WEB", lo=90, hi=1500, formats="B"),
]

PROP_MGRS = ["AVALON PROPERTY MGMT", "CEDAR RIDGE APTS", "BELLWETHER RESIDENTIAL", "NORTHGATE LOFTS LLC",
             "PINECREST PROPERTY GR", "HARBORVIEW LEASING"]
LANDLORDS = ["GLORIA FENWICK", "HAROLD PEMBERTON", "LINDA OKONKWO", "RAY CASTELLANOS"]
RESTAURANTS = ["THAI BASIL KITCHEN", "PAPA LUIGIS", "SHAKE SHACK", "PANDA EXPRESS", "GOLDEN WOK",
               "TACO LIBRE", "BURGER BARN", "PHO SAIGON", "WINGSTOP", "SUSHI ZEN"]
WF_LOC = ["DLA", "QUE", "ALM", "KAO", "MDT", "SCA", "WTP", "ACD"]

# ---------------------------------------------------------------- noise pool
CHAINS = [
    ("TARGET 000{n5}", "Shopping", 6, 140), ("TARGET.COM *", "Shopping", 12, 95),
    ("CVS/PHARMACY #0{n4}", "Health & Wellness", 4, 62), ("WALGREENS #{n4}", "Health & Wellness", 3, 48),
    ("THE HOME DEPOT #{n4}", "Home", 9, 310), ("LOWES #0{n4}*", "Home", 12, 260),
    ("BEST BUY 0000{n4}", "Shopping", 19, 640), ("MCDONALD'S F{n5}", "Food & Drink", 5, 16),
    ("T.J. MAXX #{n4}", "Shopping", 14, 88), ("ULTA #{n3}", "Personal", 11, 74),
    ("SEPHORA.COM 877-737-4672", "Personal", 18, 120), ("IKEA {CITY}", "Home", 24, 410),
    ("REI #{n3} {CITY}", "Shopping", 22, 230), ("BARNES & NOBLE #{n4}", "Shopping", 9, 58),
    ("AMC {n4} ONLINE", "Entertainment", 14, 46), ("DELTA AIR 006{n10}", "Travel", 149, 612),
    ("UNITED 016{n10}", "Travel", 129, 540), ("MARRIOTT {CITY} {ST}", "Travel", 140, 480),
    ("AIRBNB * HM{a8}", "Travel", 160, 720), ("USPS PO {n10}", "Shopping", 4, 32),
    ("TICKETMASTER", "Entertainment", 38, 260), ("PETSMART #{n4}", "Shopping", 12, 96),
    ("OLD NAVY ON-LINE", "Shopping", 18, 110), ("NIKE.COM", "Shopping", 45, 180),
    ("GAMESTOP #{n4}", "Entertainment", 15, 70),
    ("DICK'S SPORTING #{n4}", "Shopping", 20, 160), ("HOBBY LOBBY #{n3}", "Shopping", 8, 64),
    ("JIFFY LUBE #{n4}", "Automotive", 49, 129), ("FIRESTONE #{n6}", "Automotive", 89, 640),
    ("PANERA BREAD #{n6}", "Food & Drink", 9, 28), ("OLIVE GARDEN {n4}", "Food & Drink", 31, 96),
    ("FIVE GUYS {n4} QSR", "Food & Drink", 11, 34), ("MICHAELS STORES {n4}", "Shopping", 7, 72),
    ("ETSY.COM - {SHOP}", "Shopping", 12, 85), ("EBAY O*{n2}-{n5}-{n5}", "Shopping", 9, 140),
    ("SPIRIT HALLOWEEN {n4}", "Shopping", 15, 70), ("HERTZ RENT-A-CAR", "Travel", 120, 460),
    ("EXPEDIA {n13}", "Travel", 90, 780), ("PARKMOBILE", "Travel", 2, 18),
    ("SOUTHWES 526{n10}", "Travel", 89, 410), ("BED BATH BEYOND.COM", "Home", 15, 140),
    ("WAYFAIR*{a8}", "Home", 39, 520), ("CHEWY.COM", "Shopping", 21, 130),
]
PREFIXES = ["SQ *", "TST* ", "PY *", "SP ", "APLPAY ", "", "PAYPAL *", "SQ *"]
BIZ_A = ["COPPER", "MAPLE", "NORTH", "GOLDEN", "RIVER", "OLD TOWN", "LUCKY", "BLUE DOOR", "IRON",
         "WILLOW", "HONEY", "STONE", "CEDAR", "FOX", "LANTERN", "SILVER", "HIGHLAND", "MOSS",
         "PRAIRIE", "HARBOR", "ORCHARD", "SUMMIT", "ASPEN", "TIDEWATER", "CANYON", "BRASS"]
BIZ_B = ["BARBER CO", "FLORIST", "TAQUERIA", "BOOKSHOP", "NAIL SPA", "PIZZERIA", "RAMEN", "TAILOR",
         "HARDWARE", "VINTAGE", "BREWING", "DELI", "CREAMERY", "PET SUPPLY", "GIFT SHOP", "CYCLES",
         "DENTAL", "FARM STAND", "BBQ", "WINE BAR", "TOY CO", "PRINT SHOP", "LAUNDROMAT", "FRAME SHOP",
         "MARKET", "NOODLE HOUSE", "DONUTS", "OPTICAL", "VET CLINIC", "YOGA POP-UP"]
BIZ_CAT = {"BARBER CO": "Personal", "FLORIST": "Shopping", "TAQUERIA": "Food & Drink", "BOOKSHOP": "Shopping",
           "NAIL SPA": "Personal", "PIZZERIA": "Food & Drink", "RAMEN": "Food & Drink", "TAILOR": "Personal",
           "HARDWARE": "Home", "VINTAGE": "Shopping", "BREWING": "Food & Drink", "DELI": "Food & Drink",
           "CREAMERY": "Food & Drink", "PET SUPPLY": "Shopping", "GIFT SHOP": "Shopping", "CYCLES": "Shopping",
           "DENTAL": "Health & Wellness", "FARM STAND": "Groceries", "BBQ": "Food & Drink", "WINE BAR": "Food & Drink",
           "TOY CO": "Shopping", "PRINT SHOP": "Professional Services", "LAUNDROMAT": "Personal",
           "FRAME SHOP": "Home", "MARKET": "Groceries", "NOODLE HOUSE": "Food & Drink", "DONUTS": "Food & Drink",
           "OPTICAL": "Health & Wellness", "VET CLINIC": "Personal", "YOGA POP-UP": "Health & Wellness"}
SHOPS = ["HANDMADEBYJO", "PAPERFOXSTUDIO", "CLAYANDKILN", "THREADLOOP", "PINEWOODPRINTS"]
EMPLOYERS = ["NORTHWIND LOGISTICS", "BLUE HERON HEALTH", "ACME ROBOTICS INC", "LAKESIDE SCHOOLS",
             "SUMMIT ANALYTICS", "REDLEAF FOODS", "GRANITE BUILDERS", "COVE MEDIA LLC"]

for _m in SUBS + LOOK:
    if _m.get("bofa"):
        _m["bofa"] = _m["bofa"].replace("CO ID:{n10}", "CO ID:{COID}")

DOW = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]


class FileGen:
    def __init__(self, idx, fmt, rng):
        self.idx = idx
        self.fmt = fmt  # chase_card / amex / bofa_checking
        self.rng = rng
        self.city, self.st = rng.choice(CITIES)
        self.first = rng.choice(FIRST)
        self.last = rng.choice(LAST)
        self.indn = f"{self.last.upper()} {self.first.upper()}"[:22]
        end_y, end_m = add_months(2024, 9, rng.randint(0, 26))  # 2024-09 .. 2026-11
        self.span = rng.randint(13, 26)
        sy, sm = add_months(end_y, end_m, -(self.span - 1))
        self.start = date(sy, sm, 1)
        self.end = month_day(end_y, end_m, 31)
        self.txns = []  # dict(date, desc, amount(positive=money out), kind, sid, cat, ttype)
        self.series = []
        self.used_brands = set()
        self.noise_chain_uses = {}
        self.ctx = {"CITY": self.city, "ST": self.st, "INDN": self.indn}

    # ---------- descriptor building
    def card_desc(self, m, d, sticky):
        """sticky = per-series dict holding primary variant and fixed fills."""
        rng = self.rng
        variants = m["desc"]
        if "primary" not in sticky:
            sticky["primary"] = rng.randrange(len(variants))
        vi = sticky["primary"] if rng.random() < 0.78 else rng.randrange(len(variants))
        ctx = dict(self.ctx)
        ctx.update(sticky.get("ctx", {}))
        ctx["DOW"] = DOW[d.weekday()]
        h = rng.randint(6, 23)
        ctx["HR"] = f"{(h - 1) % 12 + 1}{'AM' if h < 12 else 'PM'}"
        ctx["REST"] = rng.choice(RESTAURANTS)
        s = fill(rng, variants[vi], ctx)
        if rng.random() < 0.3 and len(s) > 25:
            s = s[: rng.randint(25, max(25, min(40, len(s))))].rstrip()
        return s

    def bank_wrap(self, s, d, recurring):
        rng = self.rng
        mmdd = d.strftime("%m%d")
        r = rng.random()
        if recurring and r < 0.6:
            return f"CHECKCARD {mmdd} {s} 7{digits(rng, 22)} RECURRING"
        if r < 0.8:
            return f"CHECKCARD {mmdd} {s} {self.city} {self.st}" if len(s) < 24 else f"CHECKCARD {mmdd} {s}"
        return f"PURCHASE {mmdd} {s} {self.city} {self.st}"

    def bank_ach(self, tpl):
        return fill(self.rng, tpl, self.ctx)

    # ---------- adding rows
    def add(self, d, desc, amount_out, cat, sid=None, ttype=None):
        self.txns.append(dict(date=d, desc=desc, amt=round(amount_out, 2), cat=cat, sid=sid, ttype=ttype))

    def sub_desc(self, m, d, sticky):
        if self.fmt == "bofa_checking":
            if m.get("bofa"):
                ctx = dict(self.ctx)
                ctx.update(sticky.get("ctx", {}))
                return fill(self.rng, m["bofa"], ctx)
            return self.bank_wrap(self.card_desc(m, d, sticky), d, True)
        return self.card_desc(m, d, sticky)

    # ---------- schedules
    def monthly_dates(self, n_max_from_start=None):
        """Pick a start month and billing day; return list of all possible dates to file end."""
        rng = self.rng
        bd = rng.randint(1, 31) if rng.random() < 0.85 else rng.choice([29, 30, 31])
        months = self.span
        off = 0 if rng.random() < 0.45 else rng.randint(0, max(0, months - 6))
        out = []
        for k in range(off, months):
            y, m = add_months(self.start.year, self.start.month, k)
            d = month_day(y, m, bd)
            if rng.random() < 0.25:
                d += timedelta(days=rng.choice([1, 1, 2]))
            if d < self.start or d > self.end:
                continue
            out.append(d)
        return out

    def new_series(self, kind, m, extra):
        sid = len(self.series)
        s = dict(kind=kind, merchant=m["name"], sid=sid)
        s.update(extra)
        self.series.append(s)
        self.used_brands.add(m["brand"])
        return sid

    def pick(self, pool, key):
        cands = [m for m in pool if m.get(key) and m["brand"] not in self.used_brands]
        return self.rng.choice(cands) if cands else None

    def plant_monthly(self):
        rng = self.rng
        m = self.pick(SUBS, "monthly")
        price = rng.choice(m["monthly"])
        dates = self.monthly_dates()
        if len(dates) < 3:
            return False
        # maybe cancelled before file end
        if rng.random() < 0.25 and len(dates) > 6:
            dates = dates[: rng.randint(4, len(dates) - 1)]
        drift = m.get("drift") or rng.random() < 0.12
        sid = self.new_series("monthly", m, dict(cadence="monthly"))
        sticky = {"ctx": {"STORE": digits(rng, 4), "COID": digits(rng, 10)}}
        for d in dates:
            amt = price + (rng.choice([0, 0, 0.01, -0.01, 0.02, 0.03]) if drift else 0)
            self.add(d, self.sub_desc(m, d, sticky), amt, m["cat"], sid)
        return True

    def plant_pi(self):
        rng = self.rng
        m = self.pick(SUBS, "pi")
        old, new = rng.choice(m["pi"])
        dates = self.monthly_dates()
        if len(dates) < 4:
            return False
        n_old = rng.randint(2, min(10, len(dates) - 1))
        n_new_max = len(dates) - n_old
        n_new = rng.randint(1, n_new_max)
        dates = dates[: n_old + n_new]
        sid = self.new_series("price_increase", m, dict(cadence="monthly", old_price=old))
        sticky = {"ctx": {"STORE": digits(rng, 4), "COID": digits(rng, 10)}}
        for i, d in enumerate(dates):
            self.add(d, self.sub_desc(m, d, sticky), old if i < n_old else new, m["cat"], sid)
        return True

    def plant_trial(self):
        rng = self.rng
        m = self.pick(SUBS, "trial")
        tp, full, mx = rng.choice(m["trial"])
        dates = self.monthly_dates()
        n_tr = rng.randint(1, mx)
        if len(dates) < n_tr + 2:
            return False
        n_full = rng.randint(2, len(dates) - n_tr)
        dates = dates[: n_tr + n_full]
        sid = self.new_series("trial_to_paid", m, dict(cadence="monthly", trial_price=tp))
        sticky = {"ctx": {"STORE": digits(rng, 4), "COID": digits(rng, 10)}}
        for i, d in enumerate(dates):
            self.add(d, self.sub_desc(m, d, sticky), tp if i < n_tr else full, m["cat"], sid)
        return True

    def plant_yearly(self):
        rng = self.rng
        m = self.pick(SUBS, "yearly")
        price = rng.choice(m["yearly"])
        # first charge within first (span-12) months
        latest_first = self.span - 13
        k0 = rng.randint(0, latest_first)
        y, mo = add_months(self.start.year, self.start.month, k0)
        bd = rng.randint(1, 28)
        d0 = date(y, mo, bd)
        dates = []
        for j in range(3):
            yy, mm = add_months(y, mo, 12 * j)
            d = month_day(yy, mm, bd) + timedelta(days=rng.choice([0, 0, 0, 1, 2]))
            if self.start <= d <= self.end:
                dates.append(d)
        if len(dates) < 2:
            return False
        sid = self.new_series("yearly", m, dict(cadence="yearly"))
        sticky = {"ctx": {"STORE": digits(rng, 4), "COID": digits(rng, 10)}}
        for d in dates:
            self.add(d, self.sub_desc(m, d, sticky), price, m["cat"], sid)
        return True

    def plant_lookalike(self):
        rng = self.rng
        code = {"chase_card": "C", "amex": "A", "bofa_checking": "B"}[self.fmt]
        cands = [m for m in LOOK if code in m["formats"] and m["brand"] not in self.used_brands]
        housing = {"rent", "rentz", "rocket"}
        if self.used_brands & housing:
            cands = [m for m in cands if m["brand"] not in housing]
        if code == "B":
            fixed = [m for m in cands if m["ltype"] in ("rent", "rent_zelle", "loan")]
            bank_only = [m for m in cands if m["formats"] == "B"]
            if not (self.used_brands & {m["brand"] for m in LOOK if m["ltype"] in ("rent", "rent_zelle", "loan")}) and fixed:
                cands = fixed
            elif bank_only and rng.random() < 0.5:
                cands = bank_only
        m = rng.choice(cands)
        lt = m["ltype"]
        name = m["name"]
        sticky = {"ctx": {"STORE": rng.choice([digits(rng, 3), digits(rng, 4)]),
                          "LOC": rng.choice(WF_LOC), "COID": digits(rng, 10)}}
        lctx = dict(self.ctx)
        lctx.update(sticky["ctx"])
        if m["brand"] == "wholefoods":
            sticky["ctx"]["STORE"] = "10" + digits(rng, 3)
        rows = []  # (date, desc, amount_out)
        days = (self.end - self.start).days
        bank = self.fmt == "bofa_checking"

        def mkdesc(d):
            if bank:
                if m.get("bofa"):
                    return fill(rng, m["bofa"], lctx)
                return self.bank_wrap(self.card_desc(m, d, sticky), d, False)
            return self.card_desc(m, d, sticky)

        if lt in ("grocery", "grocery_sparse", "coffee", "gas", "restaurant", "ride", "amazon"):
            gap = {"grocery": (5, 10), "grocery_sparse": (18, 45), "coffee": (2, 12), "gas": (6, 15),
                   "restaurant": (7, 30), "ride": (4, 21), "amazon": (5, 25)}[lt]
            # active window: whole file or a part of it
            a = 0 if rng.random() < 0.6 else rng.randint(0, days // 3)
            b = days if rng.random() < 0.7 else rng.randint(a + 60, days)
            t = a + rng.randint(0, gap[1])
            while t <= b:
                d = self.start + timedelta(days=t)
                amt = round(rng.uniform(m["lo"], m["hi"]), 2)
                rows.append((d, mkdesc(d), amt))
                t += rng.randint(*gap)
        elif lt == "utility":
            dates = self.monthly_dates()
            base = rng.uniform(m["lo"], m["hi"])
            for i, d in enumerate(dates):
                season = 1 + 0.35 * (1 if d.month in (1, 2, 7, 8, 12) else -0.3)
                amt = round(base * season * rng.uniform(0.82, 1.18), 2)
                rows.append((d, mkdesc(d), amt))
        elif lt in ("rent", "rent_zelle"):
            amt = float(rng.randrange(1150, 3200, 25))
            bump_at = rng.randint(4, self.span - 2) if rng.random() < 0.4 else None
            bump = round(amt * rng.uniform(1.03, 1.08) / 5) * 5
            if lt == "rent":
                pm = rng.choice(PROP_MGRS)
                name = f"{pm.title()} (rent)"
            else:
                ll = rng.choice(LANDLORDS)
                name = f"Zelle to {ll.title()} (rent)"
            for k in range(self.span):
                y, mo = add_months(self.start.year, self.start.month, k)
                d = date(y, mo, 1) - timedelta(days=rng.choice([0, 0, 1, 2, 3]))
                if d < self.start:
                    d = date(y, mo, rng.randint(1, 3))
                a2 = bump if bump_at is not None and k >= bump_at else amt
                if lt == "rent":
                    desc = f"{pm} DES:WEB PMTS ID:{digits(rng, 10)} INDN:{self.indn} CO ID:{lctx['COID']} WEB"
                else:
                    desc = f"Zelle payment to {ll} for \"rent\"; Conf# {alnum(rng, 9).lower()}"
                rows.append((d, desc, a2))
        elif lt == "loan":
            amt = round(rng.uniform(m["lo"], m["hi"]), 2)
            dates = self.monthly_dates()
            for d in dates:
                rows.append((d, fill(rng, m["bofa"], lctx), amt))
        elif lt == "p2p":
            who = rng.choice(P2P_NAMES)
            name = f"Zelle to {who.title()}"
            t = rng.randint(0, 20)
            while t <= days:
                d = self.start + timedelta(days=t)
                amt = float(rng.choice([20, 25, 30, 40, 45, 50, 60, 75, 80, 100, 120, 150, 200])) + \
                    (round(rng.uniform(0, 1), 2) if rng.random() < 0.3 else 0)
                memo = rng.choice(["dinner", "tickets", "utilities", "groceries", "gas money", "birthday",
                                   "concert", "split", "trip", "", ""])
                desc = f"Zelle payment to {who}" + (f" for \"{memo}\"" if memo else "") + \
                       f"; Conf# {alnum(rng, 9).lower()}"
                rows.append((d, desc, amt))
                t += rng.randint(12, 45)
        elif lt == "venmo":
            t = rng.randint(0, 15)
            while t <= days:
                d = self.start + timedelta(days=t)
                rows.append((d, fill(rng, m["bofa"], lctx), round(rng.uniform(m["lo"], m["hi"]), 2)))
                t += rng.randint(7, 35)
        elif lt == "cardpay":
            dates = self.monthly_dates()
            for d in dates:
                rows.append((d, fill(rng, m["bofa"], lctx), round(rng.uniform(m["lo"], m["hi"]), 2)))
        if len(rows) < 3:
            return False
        sid = len(self.series)
        self.series.append(dict(kind="lookalike", merchant=name, sid=sid))
        self.used_brands.add(m["brand"])
        for d, desc, amt in rows:
            if self.start <= d <= self.end:
                self.add(d, desc, amt, m["cat"] or "", sid)
        return True

    # ---------- noise
    def noise(self, n):
        rng = self.rng
        days = (self.end - self.start).days
        bank = self.fmt == "bofa_checking"
        used_biz = set()
        for _ in range(n):
            d = self.start + timedelta(days=rng.randint(0, days))
            r = rng.random()
            if r < 0.40:
                tpl, cat, lo, hi = rng.choice(CHAINS)
                key = tpl.split(" ")[0]
                if self.noise_chain_uses.get(key, 0) >= 2:
                    r = 0.5
                else:
                    self.noise_chain_uses[key] = self.noise_chain_uses.get(key, 0) + 1
                    ctx = dict(self.ctx)
                    ctx["SHOP"] = rng.choice(SHOPS)
                    s = fill(rng, tpl, ctx)
                    amt = round(rng.uniform(lo, hi), 2)
                    if bank:
                        s = self.bank_wrap(s, d, False)
                    self.add(d, s, amt, cat)
                    continue
            if r < 0.92:
                while True:
                    biz = f"{rng.choice(BIZ_A)} {rng.choice(BIZ_B)}"
                    if biz not in used_biz:
                        used_biz.add(biz)
                        break
                pre = rng.choice(PREFIXES)
                s = pre + biz
                if rng.random() < 0.5:
                    s += f" {self.city.title() if rng.random() < 0.5 else self.city} {self.st}"
                if rng.random() < 0.3:
                    s = s.title() if rng.random() < 0.5 else s
                s = s[:40]
                cat = BIZ_CAT.get(biz.split(" ", 1)[1] if biz.split(" ", 1)[1] in BIZ_CAT else biz.split()[-1], "Shopping")
                for kword, kcat in BIZ_CAT.items():
                    if biz.endswith(kword):
                        cat = kcat
                amt = round(rng.uniform(4, 180), 2)
                if bank:
                    s = self.bank_wrap(s, d, False)
                self.add(d, s, amt, cat)
            else:
                # refund of an earlier noise purchase
                tpl, cat, lo, hi = rng.choice(CHAINS[:20])
                key = tpl.split(" ")[0]
                if self.noise_chain_uses.get(key, 0) >= 2:
                    continue
                self.noise_chain_uses[key] = self.noise_chain_uses.get(key, 0) + 1
                ctx = dict(self.ctx)
                ctx["SHOP"] = rng.choice(SHOPS)
                s = fill(rng, tpl, ctx)
                amt = round(rng.uniform(lo, hi) * 0.6, 2)
                if bank:
                    s = f"{s} REFUND" if rng.random() < 0.5 else f"CHECKCARD RETURN {d.strftime('%m%d')} {s}"
                self.add(d, s, -amt, cat, ttype="Return")
        if bank:
            # ATM, mobile deposits, transfers to savings (varying amounts)
            for _ in range(rng.randint(3, 8)):
                d = self.start + timedelta(days=rng.randint(0, days))
                self.add(d, f"BKOFAMERICA ATM {d.strftime('%m/%d')} #00000{digits(rng, 4)} WITHDRWL "
                            f"{rng.choice(['MAIN ST', 'MARKET SQ', 'UNIVERSITY', 'DOWNTOWN'])} {self.city} {self.st}",
                         float(rng.choice([40, 60, 80, 100, 120, 200, 300])), "")
            for _ in range(rng.randint(1, 5)):
                d = self.start + timedelta(days=rng.randint(0, days))
                self.add(d, f"BKOFAMERICA MOBILE {d.strftime('%m/%d')} {digits(rng, 10)} DEPOSIT *MOBILE {self.st}",
                         -round(rng.uniform(25, 900), 2), "")
            for _ in range(rng.randint(1, 4)):
                d = self.start + timedelta(days=rng.randint(0, days))
                self.add(d, f"Online Banking transfer to SAV {digits(rng, 4)} Confirmation# {digits(rng, 10)}",
                         round(rng.uniform(50, 1500), 0), "")

    def payroll(self):
        """Bank only: biweekly payroll sized to roughly cover debits."""
        rng = self.rng
        debits = sum(t["amt"] for t in self.txns if t["amt"] > 0)
        credits = -sum(t["amt"] for t in self.txns if t["amt"] < 0)
        emp = rng.choice(EMPLOYERS)
        first = self.start + timedelta(days=rng.randint(0, 13))
        n = 0
        d = first
        while d <= self.end:
            n += 1
            d += timedelta(days=14)
        per = max(300.0, (debits - credits) * rng.uniform(1.0, 1.06) / n)
        coid = digits(rng, 10)
        d = first
        while d <= self.end:
            amt = round(per * rng.uniform(0.985, 1.015), 2)
            self.add(d, f"{emp} DES:PAYROLL ID:{digits(rng, 9)} INDN:{self.indn} CO ID:{coid} PPD", -amt, "")
            d += timedelta(days=14)

    def card_payments(self):
        """Card files: monthly payment of roughly the previous month's charges (unlabelled)."""
        rng = self.rng
        k = 1
        while True:
            y, m = add_months(self.start.year, self.start.month, k)
            d = month_day(y, m, rng.randint(18, 26))
            if d > self.end:
                break
            py, pm = add_months(y, m, -1)
            prev = sum(t["amt"] for t in self.txns
                       if t["amt"] > 0 and t["date"].year == py and t["date"].month == pm)
            amt = round(max(25.0, prev * rng.uniform(0.95, 1.0)), 2)
            if self.fmt == "chase_card":
                desc = rng.choice(["Payment Thank You-Mobile", "AUTOMATIC PAYMENT - THANK", "Payment Thank You - Web"])
            else:
                desc = rng.choice(["AUTOPAY PAYMENT - THANK YOU", "AUTOPAY PAYMENT - THANK YOU", "ONLINE PAYMENT - THANK YOU"])
            self.add(d, desc, -amt, "", ttype="Payment")
            k += 1

    # ---------- writing
    def write(self, path):
        rng = self.rng
        txns = self.txns
        for i, t in enumerate(txns):
            t["tie"] = rng.random()
        newest_first = self.fmt in ("chase_card", "amex")
        txns.sort(key=lambda t: (t["date"], t["tie"]), reverse=newest_first)
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        line_of = {}
        if self.fmt == "chase_card":
            w.writerow(["Transaction Date", "Post Date", "Description", "Category", "Type", "Amount", "Memo"])
            ln = 1
            for t in txns:
                ln += 1
                post = t["date"] + timedelta(days=rng.choice([0, 1, 1, 1, 2, 2, 3]))
                if t["ttype"] == "Payment":
                    typ, cat, amt = "Payment", "", -t["amt"]
                elif t["ttype"] == "Return" or t["amt"] < 0:
                    typ, cat, amt = "Return", t["cat"], -t["amt"]
                else:
                    typ, cat, amt = "Sale", t["cat"] or "Shopping", -t["amt"]
                memo = "" if rng.random() < 0.97 else "Recurring"
                amt_s = money(amt) if amt != 0 else "0.00"
                w.writerow([t["date"].strftime("%m/%d/%Y"), post.strftime("%m/%d/%Y"), t["desc"], cat, typ,
                            amt_s, memo])
                t["line"] = ln
        elif self.fmt == "amex":
            w.writerow(["Date", "Description", "Amount"])
            ln = 1
            for t in txns:
                ln += 1
                desc = t["desc"]
                amt_s = money(t["amt"]) if t["amt"] != 0 else "0.00"
                w.writerow([t["date"].strftime("%m/%d/%Y"), desc, amt_s])
                t["line"] = ln
        else:
            begin = round(rng.uniform(900, 7800), 2)
            credits = round(-sum(t["amt"] for t in txns if t["amt"] < 0), 2)
            debits = round(sum(t["amt"] for t in txns if t["amt"] > 0), 2)
            endb = round(begin + credits - debits, 2)
            s0 = self.start.strftime("%m/%d/%Y")
            e0 = self.end.strftime("%m/%d/%Y")
            w.writerow(["Description", "", "Summary Amt."])
            w.writerow([f"Beginning balance as of {s0}", "", bal_fmt(begin)])
            w.writerow(["Total credits", "", bal_fmt(credits)])
            w.writerow(["Total debits", "", bal_fmt(-debits)])
            w.writerow([f"Ending balance as of {e0}", "", bal_fmt(endb)])
            buf.write("\n")
            w.writerow(["Date", "Description", "Amount", "Running Bal."])
            w.writerow([s0, f"Beginning balance as of {s0}", "", bal_fmt(begin)])
            ln = 8
            bal = begin
            for t in txns:
                ln += 1
                amt = -t["amt"]
                bal = round(bal + amt, 2)
                amt_s = money(amt) if amt != 0 else "0.00"
                w.writerow([t["date"].strftime("%m/%d/%Y"), t["desc"], amt_s, bal_fmt(bal)])
                t["line"] = ln
        with open(path, "w", newline="") as f:
            f.write(buf.getvalue())
        return ln

    def truth(self):
        out = []
        for s in self.series:
            rows = sorted([t for t in self.txns if t["sid"] == s["sid"]], key=lambda t: (t["date"], t["tie"]))
            e = {"kind": s["kind"], "merchant": s["merchant"]}
            if s["kind"] != "lookalike":
                e["cadence"] = s["cadence"]
                e["current_price"] = round(abs(rows[-1]["amt"]), 2)
                if s["kind"] == "price_increase":
                    e["old_price"] = s["old_price"]
                if s["kind"] == "trial_to_paid":
                    e["trial_price"] = s["trial_price"]
            e["lines"] = sorted(t["line"] for t in rows)
            out.append(e)
        return out


def build_file(idx, fmt, seed):
    for attempt in range(50):
        rng = random.Random(seed * 1000 + attempt)
        g = FileGen(idx, fmt, rng)
        ok = True
        plan = []
        # kind counts per file: rotate so every kind lands well above 30 overall
        plan += ["monthly"] * rng.choice([1, 2, 2])
        plan += ["yearly"] * rng.choice([1, 1, 2])
        plan += ["price_increase"] * rng.choice([1, 1, 2])
        plan += ["trial_to_paid"] * rng.choice([1, 1, 2])
        plan += ["lookalike"] * (rng.choice([2, 3, 3]) if fmt == "bofa_checking" else rng.choice([2, 2, 3]))
        rng.shuffle(plan)
        fn = {"monthly": g.plant_monthly, "yearly": g.plant_yearly, "price_increase": g.plant_pi,
              "trial_to_paid": g.plant_trial, "lookalike": g.plant_lookalike}
        for k in plan:
            done = False
            for _ in range(8):
                if fn[k]():
                    done = True
                    break
            if not done:
                ok = False
                break
        if not ok:
            continue
        n_series_rows = len(g.txns)
        if n_series_rows > 330:
            continue
        target = rng.randint(max(90, n_series_rows + 25), 385)
        extra_bank = 0
        if fmt == "bofa_checking":
            extra_bank = 14 + g.span * 26 // 12  # atm/deposits/transfers + payroll estimate
        g.noise(max(15, target - n_series_rows - extra_bank))
        if fmt == "bofa_checking":
            g.payroll()
        else:
            g.card_payments()
        if not (80 <= len(g.txns) + (8 if fmt == "bofa_checking" else 1) <= 400):
            continue
        return g
    raise RuntimeError(f"could not build file {idx}")


def main():
    fmts = ["chase_card", "amex", "bofa_checking"]
    truth = {}
    for i in range(1, N_FILES + 1):
        fmt = fmts[(i - 1) % 3]
        g = build_file(i, fmt, SEED + i)
        name = f"s{i:02d}_{fmt}.csv"
        g.write(os.path.join(HERE, name))
        truth[name] = {"format": fmt, "series": g.truth()}
    with open(os.path.join(HERE, "truth.json"), "w") as f:
        json.dump(truth, f, indent=1)
    counts = {}
    for v in truth.values():
        for s in v["series"]:
            counts[s["kind"]] = counts.get(s["kind"], 0) + 1
    print("files:", len(truth), "series per kind:", counts)


if __name__ == "__main__":
    main()
