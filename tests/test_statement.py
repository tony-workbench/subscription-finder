from datetime import date

from subscription_finder.statement import StatementError, read, read_pdf_text
import pytest

CHASE = """Transaction Date,Post Date,Description,Category,Type,Amount,Memo
03/27/2025,03/27/2025,PEACOCK S8CT5 NEW YORK NY,Entertainment,Sale,-13.99,
03/26/2025,03/26/2025,Payment Thank You - Web,,Payment,612.63,
03/24/2025,03/27/2025,"SWEETGREEN, RALEIGH NC",Food & Drink,Sale,-14.26,
03/20/2025,03/21/2025,AMAZON REFUND,Shopping,Return,25.00,
03/02/2025,03/02/2025,DOORDASH DASHPASS,Food & Drink,Sale,0.00,
"""
AMEX = """Date,Description,Amount
12/26/2025,SAFEWAY #9947 MINNEAPOLIS,91.70
12/23/2025,ONLINE PAYMENT - THANK YOU,-419.47
"""
BOFA = '''Description,,Summary Amt.
Beginning balance as of 12/01/2023,,"4,805.08"
Total credits,,"22,668.96"
Total debits,,"-21,510.44"
Ending balance as of 10/31/2025,,"5,963.60"

Date,Description,Amount,Running Bal.
12/01/2023,Beginning balance as of 12/01/2023,,"4,805.08"
12/03/2023,"Zelle payment to SAM ELDRIDGE; Conf# ys4evszxt",-45.00,"4,760.08"
12/05/2023,SUMMIT DES:PAYROLL ID:88 INDN:KEIKO CO ID:69 PPD,441.09,"5,201.17"
'''


def test_chase_card_charges_and_lines():
    layout, cs = read(CHASE)
    assert layout == "chase_card"
    assert [(c.line, c.amount) for c in cs] == [(2, 13.99), (4, 14.26), (6, 0.0)]
    assert cs[1].text == "SWEETGREEN, RALEIGH NC"


def test_amex_positive_charges():
    layout, cs = read(AMEX.encode())
    assert layout == "amex" and [(c.line, c.amount) for c in cs] == [(2, 91.70)]


def test_bofa_preamble_and_credits_skipped():
    layout, cs = read(BOFA)
    assert layout == "bofa_checking"
    assert [(c.line, c.day, c.amount) for c in cs] == [(9, date(2023, 12, 3), 45.0)]


def test_generic_layout():
    layout, cs = read("Date,Merchant,Debit,Credit\n2025-01-02,NETFLIX.COM,15.49,\n2025-01-03,PAYROLL,,900\n")
    assert layout == "generic" and [(c.text, c.amount) for c in cs] == [("NETFLIX.COM", 15.49)]


def test_pdf_lines_with_year_from_period():
    text = "Statement period 01/01/2025 through 12/31/2025\n01/05 NETFLIX.COM 15.49\n01/06 PAYMENT -200.00\n"
    layout, cs = read_pdf_text(text)
    assert [(c.line, c.day, c.amount) for c in cs] == [(2, date(2025, 1, 5), 15.49)]


def test_pdf_sample_matches_csv_twin():
    a = read(open("samples/card_2025.csv", "rb").read())[1]
    b = read(open("samples/card_2025.pdf", "rb").read())[1]
    assert sorted((c.day, c.text, c.amount) for c in a) == sorted((c.day, c.text, c.amount) for c in b)


def test_not_a_statement():
    with pytest.raises(StatementError):
        read("hello there\nhow are you\n")


def test_plain_three_columns_with_charges_negative():
    rows = [f"{m:02d}/03/2024,NETFLIX.COM,-15.49" for m in range(1, 12)] + ["06/15/2024,PAYROLL,2500.00"]
    _, cs = read("Date,Description,Amount\n" + "\n".join(rows) + "\n")
    assert len(cs) == 11 and all(c.amount == 15.49 for c in cs) and cs[0].line == 2


def test_quoted_field_over_two_lines_keeps_line_numbers():
    text = 'Date,Description,Amount\n01/03/2024,"SPOTIFY\nUSA",11.99\n01/05/2024,HULU,7.99\n'
    _, cs = read(text)
    assert [(c.line, c.amount) for c in cs] == [(2, 11.99), (4, 7.99)]


def test_pdf_december_line_on_january_statement():
    text = "Closing date 01/14/2026\n12/20 HULU 7.99\n01/05 NETFLIX.COM 15.49\n"
    _, cs = read_pdf_text(text)
    assert [c.day for c in cs] == [date(2025, 12, 20), date(2026, 1, 5)]


def test_pdf_two_digit_year_period():
    text = "Opening/Closing Date 11/17/24 - 12/16/24\n11/20 HULU 7.99\n12/01 NETFLIX.COM 15.49\n"
    _, cs = read_pdf_text(text)
    assert [c.day for c in cs] == [date(2024, 11, 20), date(2024, 12, 1)]


def test_amex_month_heavy_with_refunds_keeps_charges_positive():
    text = "Date,Description,Amount\n01/03/2024,NETFLIX.COM,15.49\n01/04/2024,REFUND A,-30.00\n01/05/2024,REFUND B,-20.00\n"
    _, cs = read(text)
    assert [(c.text, c.amount) for c in cs] == [("NETFLIX.COM", 15.49)]
