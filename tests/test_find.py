from datetime import date, timedelta

from subscription_finder.find import cadence_of, find, runs
from subscription_finder.statement import Charge

SUB = {"name": "Netflix", "kind": "subscription"}


def series(prices, step=30, text="NETFLIX.COM", start=date(2024, 1, 3)):
    return [Charge(10 + i, start + timedelta(days=step * i), text, p) for i, p in enumerate(prices)]


def one(prices, step=30, kind="subscription"):
    cs = series(prices, step)
    return find(cs, {"NETFLIX.COM": {"name": "Netflix", "kind": kind}})


def test_monthly_cost_and_lines():
    [f] = one([15.49] * 5)
    assert (f.cadence, f.monthly, f.yearly, f.change) == ("monthly", 15.49, 185.88, "none")
    assert f.lines == [10, 11, 12, 13, 14]


def test_yearly_needs_two_and_costs_a_twelfth():
    [f] = one([139.0, 139.0], step=365)
    assert (f.cadence, f.monthly, f.yearly) == ("yearly", 11.58, 139.0)


def test_weekly():
    [f] = one([12.0] * 5, step=7)
    assert f.cadence == "weekly" and f.yearly == 624.0


def test_price_increase():
    [f] = one([15.49, 15.49, 15.49, 17.99])
    assert (f.change, f.old_price, f.price) == ("price_increase", 15.49, 17.99)


def test_trial_to_paid():
    [f] = one([0.99, 0.99, 10.99, 10.99, 10.99])
    assert (f.change, f.old_price, f.price) == ("trial_to_paid", 0.99, 10.99)


def test_tax_cents_are_same_price():
    assert len(runs([9.99, 10.0, 9.98, 9.99])) == 1


def test_not_subscription_kinds_never_found():
    assert one([1850.0] * 6, kind="bill") == []
    assert one([5.0] * 6, kind="purchase") == []


def test_wandering_price_rejected():
    assert one([40.1, 77.3, 52.0, 91.4, 63.2]) == []


def test_irregular_gaps_rejected():
    assert cadence_of([date(2025, 1, 1), date(2025, 1, 12), date(2025, 3, 1)]) is None


def test_one_skipped_month_allowed():
    days = [date(2025, 1, 5), date(2025, 2, 5), date(2025, 4, 5), date(2025, 5, 5)]
    assert cadence_of(days) == "monthly"


def test_two_plans_same_merchant():
    a = series([2.99] * 5, text="APPLE.COM/BILL")
    b = [Charge(50 + i, date(2024, 1, 10) + timedelta(days=30 * i), "APPLE.COM/BILL", 10.99) for i in range(5)]
    got = find(a + b, {"APPLE.COM/BILL": {"name": "Apple", "kind": "subscription"}})
    assert sorted(f.price for f in got) == [2.99, 10.99]


def test_free_trial_charge_then_monthly():
    cs = [Charge(1, date(2024, 1, 1), "NETFLIX.COM", 0.0)] + \
        [Charge(2 + i, date(2024, 1, 8) + timedelta(days=30 * i), "NETFLIX.COM", 9.99) for i in range(4)]
    [f] = find(cs, {"NETFLIX.COM": {"name": "Netflix", "kind": "subscription"}})
    assert (f.change, f.price, len(f.lines)) == ("trial_to_paid", 9.99, 5)


def test_merchant_kind_read_per_description():
    a = series([85.0] * 3, text="ABC*VERTEX CLIMBING GYM")
    b = series([85.0] * 2, text="VERTEX CLIMBING ATLANTA GA", start=date(2024, 4, 2))
    got = find(a + b, {"ABC*VERTEX CLIMBING GYM": {"name": "Vertex Climbing", "kind": "subscription"},
                       "VERTEX CLIMBING ATLANTA GA": {"name": "Vertex Climbing", "kind": "purchase"}})
    assert len(got) == 1 and len(got[0].lines) == 5
    rent = find(a, {"ABC*VERTEX CLIMBING GYM": {"name": "Vertex", "kind": "bill"}})
    assert rent == []


def test_two_free_months_then_paid():
    cs = [Charge(i, date(2024, 1, 5) + timedelta(days=30 * i), "PATREON* MEMBERSHIP", 0.0 if i < 2 else 5.0) for i in range(6)]
    [f] = find(cs, {"PATREON* MEMBERSHIP": {"name": "Patreon", "kind": "subscription"}})
    assert (f.change, len(f.lines)) == ("trial_to_paid", 6)


def test_short_name_joins_its_only_longer_name():
    from subscription_finder.names import join_short_names
    a = {"x": {"name": "Kindle", "kind": "subscription"}, "y": {"name": "Kindle Unlimited", "kind": "subscription"},
         "u": {"name": "Uber", "kind": "subscription"}, "v": {"name": "Uber One", "kind": "subscription"},
         "w": {"name": "Uber Eats", "kind": "subscription"}, "z": {"name": "Amazon", "kind": "purchase"},
         "p": {"name": "Amazon Prime", "kind": "subscription"}}
    got = {k: v["name"] for k, v in join_short_names(a).items()}
    assert got == {"x": "Kindle Unlimited", "y": "Kindle Unlimited", "u": "Uber", "v": "Uber One",
                   "w": "Uber Eats", "z": "Amazon", "p": "Amazon Prime"}


def test_plan_that_stopped_is_not_counted():
    from subscription_finder.find import totals
    net = series([15.49] * 4, text="NETFLIX.COM")
    later = [Charge(100, date(2025, 6, 1), "SAFEWAY", 40.0)]
    [f] = find(net + later, {"NETFLIX.COM": {"name": "Netflix", "kind": "subscription"},
                             "SAFEWAY": {"name": "Safeway", "kind": "purchase"}})
    assert f.stopped and totals([f])["monthly"] == 0


def test_descriptions_with_digit_names_stay_apart():
    from subscription_finder.names import redact, shape
    assert shape(redact("1PASSWORD")) != shape(redact("7-ELEVEN 3321"))
    assert shape(redact("SQ *BLUEBOTTLE 4415")) == shape(redact("SQ *BLUEBOTTLE 4471"))


def test_company_other_name_fills_a_hole_in_the_plan():
    days = [date(2024, 1, 12) + timedelta(days=30 * i) for i in range(7)]
    cs = [Charge(i, d, "MICROSOFT*STORE" if i in (2, 3) else "MICROSOFT*MICROSOFT 365 P", 9.99) for i, d in enumerate(days)]
    names = {"MICROSOFT*STORE": {"name": "Microsoft Store", "kind": "purchase"},
             "MICROSOFT*MICROSOFT 365 P": {"name": "Microsoft 365", "kind": "subscription"}}
    [f] = find(cs, names)
    assert len(f.lines) == 7
    names["MICROSOFT*STORE"]["name"] = "Contoso Store"     # another company never joins
    assert all(len(f.lines) != 7 for f in find(cs, names))


def test_the_is_not_a_company():
    days = [date(2024, 1, 12) + timedelta(days=30 * i) for i in range(7)]
    cs = [Charge(i, d, "ATHLETIC" if i in (2, 3) else "NYTIMES", 9.99) for i, d in enumerate(days)]
    names = {"ATHLETIC": {"name": "The Athletic", "kind": "subscription"},
             "NYTIMES": {"name": "The New York Times", "kind": "subscription"}}
    assert all(len(f.lines) != 7 for f in find(cs, names))


def test_two_names_a_year_apart_do_not_join():
    cs = [Charge(1, date(2023, 8, 22), "SQ *TIDEWATER OPTICAL", 86.72), Charge(2, date(2024, 8, 8), "TIDEWATER BOOKSHOP", 87.30)]
    names = {"SQ *TIDEWATER OPTICAL": {"name": "Tidewater Optical", "kind": "subscription"},
             "TIDEWATER BOOKSHOP": {"name": "Tidewater Bookshop", "kind": "purchase"}}
    assert find(cs, names) == []


def test_shop_with_steady_plan_needs_confirm():
    cs = series([36.0] * 6, text="TST* KETTLE & CRUMB CLUB")
    names = {"TST* KETTLE & CRUMB CLUB": {"name": "Kettle & Crumb", "kind": "purchase"}}
    assert find(cs, names) == []
    asked = []
    got = find(cs, names, confirm=lambda c: asked.extend(c) or {0})
    assert [f.merchant for f in got] == ["Kettle & Crumb"] and asked[0]["cadence"] == "monthly"
    assert find(cs, names, confirm=lambda c: set()) == []
