import json
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import cash, scan
from app.financials import build_years
from app.main import app

DATA = Path(__file__).parent.parent / "demo" / "data"


def years(cik):
    return build_years(json.loads((DATA / f"facts-{cik}.json").read_text()), 6)


@pytest.fixture(scope="module")
def lulu():
    return years(1397187)


@pytest.fixture(scope="module")
def exmp():
    return years(1)


def level(found, name):
    return next(s["level"] for s in found if s["name"] == name)


def test_bridge_always_adds_up(lulu, exmp):
    for ys in (lulu, exmp):
        running = 0
        for s in cash.bridge(ys[-1], ys[-2]):
            if s["kind"] == "total":
                assert s["label"] == "Net income" or running == pytest.approx(s["value"])
                running = s["value"]
            else:
                running += s["value"]


def test_real_figures(lulu):
    y = lulu[-1]
    assert cash.fcf(y) == (1602477 - 680802) * 1000
    c = cash.cycle(y)
    assert c["inventory"] == pytest.approx(1700753 / (11102600 - 6284132) * 364)
    assert c["payables"] == pytest.approx(331421 / (11102600 - 6284132) * 364)
    assert c["receivables"] is None  # not in the feed, so not guessed
    assert y.get("cash") == (1984336 - 177134) * 1000
    v = cash.verdict(lulu, cash.signs(lulu))
    assert v["key"] == "fine"


def test_payouts_above_free_cash_flow_are_noticed(lulu):
    assert level(cash.signs(lulu), "Payouts to shareholders") == "watch"  # 1,178M of buybacks on 922M


def test_profitable_but_short(exmp):
    found = cash.signs(exmp)
    v = cash.verdict(exmp, found)
    assert v["key"] == "short" and "customers owing it $58.6M more" in v["text"]
    assert level(found, "Profit into cash") == "problem"
    assert level(found, "Cash after investment") == "problem"
    assert level(found, "Debt due within a year") == "problem"
    a = cash.ahead(exmp[-1])
    assert a["end"] == (38000 - 31200 - 24500 - 112000) * 1000  # both kinds of debt due are counted


def test_levers_are_one_day_of_sales_and_cost(exmp):
    lv = cash.levers(exmp[-1])
    assert lv["receivables"]["day"] == pytest.approx(957e6 / 365)
    assert lv["inventory"]["day"] == pytest.approx(692e6 / 365)


def test_missing_cash_is_opening_plus_change():
    s, e = ("2024-01-01", "2024-12-31"), ("2025-01-01", "2025-12-31")
    row = lambda p, v, flow=True: {"end": p[1], "val": v, "accn": p[0], "filed": p[1], "fy": int(p[0][:4]), "form": "10-K", **({"start": p[0]} if flow else {})}
    f = {"facts": {"us-gaap": {"NetIncomeLoss": {"units": {"USD": [row(s, 1), row(e, 1)]}}, "CashAndCashEquivalentsAtCarryingValue": {"units": {"USD": [row(s, 50, False)]}},
         "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalentsPeriodIncreaseDecreaseIncludingExchangeRateEffect": {"units": {"USD": [row(e, -20)]}}}}}
    assert build_years(f)[-1].get("cash") == 30


def r(cik, val, end="2025-12-31"):
    return {"cik": cik, "val": val, "end": end}


def test_scan_rules():
    m = lambda *rows: scan.merge([list(rows)])
    jpm, lulu_, other, late = 19617, 1397187, 999999999, 320193
    now = {"net_income": m(r(jpm, 9e9), r(lulu_, 50e6), r(other, 60e6), r(late, 70e6)),
           "cfo": m(r(jpm, -9e9), r(lulu_, -20e6), r(other, 30e6), r(late, -70e6, "2025-06-30")),
           "capex": m(r(other, 45e6)), "receivables_up": m(r(lulu_, 40e6)), "inventory_up": {}}
    before = {"net_income": m(r(lulu_, 40e6)), "cfo": m(r(lulu_, -5e6))}
    out = scan.flag(now, before, {k: (str(k), "x") for k in (jpm, lulu_, other, late)})
    got = {x["ticker"]: x for x in out["rows"]}
    assert str(jpm) not in got  # banks are left out
    assert str(late) not in got  # the two figures cover different years
    assert got[str(lulu_)]["kind"] == "operations" and got[str(lulu_)]["again"] and got[str(lulu_)]["reason"] == "Customers owe more"
    assert got[str(other)]["kind"] == "investment" and got[str(other)]["reason"] == "Heavy investment"


def test_scan_year_waits_for_the_filings():
    assert scan.scan_year(date(2026, 12, 23)) == 2025 and scan.scan_year(date(2026, 2, 1)) == 2024


def test_api():
    with TestClient(app) as c:
        assert c.get("/api/company/EXMP").json()["verdict"]["key"] == "short"
        s = c.get("/api/scan").json()
        assert s["checked"] == 61 and any(x["ticker"] == "EXMP" and x["again"] for x in s["rows"])
        assert c.get("/api/company/NOPE").status_code == 404
        assert c.get("/api/company/%3Cb%3E").status_code == 400
        assert c.get("/api/search?q=lulu").json()[0]["ticker"] == "LULU"
