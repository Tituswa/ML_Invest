import numpy as np
import pandas as pd
import pytest

from bot import fundamentals as fu

REAL_LOAD = fu.load_fundamentals  # conftest ersetzt load_fundamentals in jedem Test, hier brauchen wir das Original


def fake_facts(scale: float = 1.0) -> dict:
    """Eine Firma im Format der SEC companyfacts Schnittstelle: zwei Geschäftsjahre."""
    def flow(val1, val2):
        return [
            {"start": "2019-01-01", "end": "2019-12-31", "val": val1, "filed": "2020-02-20", "form": "10-K"},
            {"start": "2020-01-01", "end": "2020-12-31", "val": val2, "filed": "2021-02-18", "form": "10-K"},
            # Quartalswert: muss ignoriert werden (kein Jahreszeitraum)
            {"start": "2020-01-01", "end": "2020-03-31", "val": 1.0, "filed": "2020-05-01", "form": "10-Q"},
            # Vergleichswert im nächsten Bericht (später veröffentlicht): erster Wert zählt
            {"start": "2019-01-01", "end": "2019-12-31", "val": val1 * 9, "filed": "2021-02-18", "form": "10-K"},
        ]

    def instant(val1, val2):
        return [{"end": "2019-12-31", "val": val1, "filed": "2020-02-20"},
                {"end": "2020-12-31", "val": val2, "filed": "2021-02-18"}]

    return {"facts": {
        "us-gaap": {
            "NetIncomeLoss": {"units": {"USD": flow(10 * scale, 20 * scale)}},
            "Revenues": {"units": {"USD": flow(100 * scale, 120 * scale)}},
            "GrossProfit": {"units": {"USD": flow(40 * scale, 54 * scale)}},
            "Assets": {"units": {"USD": instant(200 * scale, 250 * scale)}},
            "Liabilities": {"units": {"USD": instant(120 * scale, 140 * scale)}},
            "StockholdersEquity": {"units": {"USD": instant(80 * scale, 110 * scale)}},
        },
        "dei": {"EntityCommonStockSharesOutstanding": {"units": {"shares": instant(10, 10)}}},
    }}


def test_extract_facts_keeps_annual_first_filed_values():
    df = fu.extract_facts(fake_facts())
    ni = df[df["metric"] == "net_income"].sort_values("end")
    assert list(ni["val"]) == [10, 20]                       # Quartal ignoriert, Erstmeldung zählt
    assert set(df["metric"]) == {"net_income", "revenue", "gross_profit", "assets",
                                 "liabilities", "equity", "shares"}


def test_parse_ticker_map():
    raw = {"0": {"cik_str": 320193, "ticker": "AAPL", "title": "Apple"},
           "1": {"cik_str": 1067983, "ticker": "BRK-B", "title": "Berkshire"}}
    m = fu.parse_ticker_map(raw)
    assert m["AAPL"] == 320193 and m[fu._sec_symbol("BRK.B")] == 1067983


def test_point_in_time_no_look_ahead_and_staleness():
    df = fu.extract_facts(fake_facts())
    df.insert(0, "symbol", "AAA")
    dates = pd.bdate_range("2020-01-01", "2022-12-30")
    t = fu.point_in_time(df, dates, ["AAA"])
    ni = t["net_income"]["AAA"]
    assert ni.loc[:"2020-02-20"].isna().all()                # am Veröffentlichungstag noch unbekannt
    assert ni.loc["2020-02-21"] == 10                          # ab dem nächsten Werktag
    assert ni.loc["2021-02-19"] == 20
    assert np.isnan(ni.loc["2022-12-30"])                      # mehr als 500 Tage alt: veraltet
    growth = t["asset_growth"]["AAA"]
    assert growth.loc[:"2021-02-18"].isna().all() and growth.loc["2021-02-19"] == pytest.approx(0.25)


def test_fundamental_features_use_raw_price_for_market_cap():
    df = fu.extract_facts(fake_facts())
    df.insert(0, "symbol", "AAA")
    dates = pd.bdate_range("2021-03-01", periods=5)
    close_raw = pd.DataFrame({"AAA": [4.0] * 5}, index=dates)  # Börsenwert = 4 x 10 Aktien = 40
    f = fu.fundamental_features(df, close_raw)
    assert f["fund_earnings_yield"]["AAA"].iloc[0] == pytest.approx(20 / 40)
    assert f["fund_book_to_market"]["AAA"].iloc[0] == pytest.approx(110 / 40)
    assert f["fund_roe"]["AAA"].iloc[0] == pytest.approx(20 / 110)
    assert f["fund_gross_margin"]["AAA"].iloc[0] == pytest.approx(54 / 120)
    assert f["fund_leverage"]["AAA"].iloc[0] == pytest.approx(140 / 250)
    assert fu.coverage_mask(f)["AAA"].all()


def test_download_requires_user_agent(monkeypatch):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    with pytest.raises(RuntimeError, match="SEC_USER_AGENT"):
        fu._user_agent()


def test_download_with_fake_sec(tmp_project, monkeypatch):
    monkeypatch.setenv("SEC_USER_AGENT", "Test Projekt test@example.org")
    monkeypatch.setattr(fu, "REQUEST_PAUSE", 0)
    seen_headers = []

    class Resp:
        def __init__(self, payload, status=200):
            self.payload, self.status_code = payload, status
        def json(self): return self.payload
        def raise_for_status(self): pass

    class Session:
        def __init__(self): self.headers = {}
        def get(self, url, timeout=None):
            seen_headers.append(dict(self.headers))
            if url == fu.TICKER_URL:
                return Resp({"0": {"cik_str": 1, "ticker": "AAA", "title": "A"},
                             "1": {"cik_str": 2, "ticker": "BBB", "title": "B"}})
            return Resp(fake_facts(), 200 if "0000000001" in url else 404)

    monkeypatch.setattr(fu.requests, "Session", Session)
    data = REAL_LOAD(["AAA", "BBB", "GONE"])
    assert set(data["symbol"]) == {"AAA"}
    assert all(h["User-Agent"] == "Test Projekt test@example.org" for h in seen_headers)
    # zweiter Aufruf kommt aus dem Zwischenspeicher
    seen_headers.clear()
    assert len(REAL_LOAD(["AAA", "BBB"])) == len(data) and not seen_headers


def test_shares_fallback_for_multi_class_companies():
    """Firmen mit mehreren Aktiengattungen: Aktienanzahl aus der Gewinn je Aktie Rechnung."""
    facts = fake_facts()
    del facts["facts"]["dei"]                                   # keine Deckblattangabe
    facts["facts"]["us-gaap"]["WeightedAverageNumberOfDilutedSharesOutstanding"] = {"units": {"shares": [
        {"start": "2020-01-01", "end": "2020-12-31", "val": 12, "filed": "2021-02-18"}]}}
    df = fu.extract_facts(facts)
    shares = df[df["metric"] == "shares"]
    assert list(shares["val"]) == [12]
    df.insert(0, "symbol", "AAA")
    close_raw = pd.DataFrame({"AAA": [4.0] * 3}, index=pd.bdate_range("2021-03-01", periods=3))
    f = fu.fundamental_features(df, close_raw)
    assert f["fund_earnings_yield"]["AAA"].iloc[0] == pytest.approx(20 / 48)
