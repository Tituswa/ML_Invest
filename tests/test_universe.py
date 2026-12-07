import pandas as pd
import pytest

from bot import universe


@pytest.fixture
def fake_wiki(monkeypatch):
    table = pd.DataFrame({"symbol": [f"T{i}" for i in range(450)],
                          "sector": ["Energy" if i % 2 else "Utilities" for i in range(450)]})
    calls = []

    def fetch():
        calls.append(1)
        return table

    monkeypatch.setattr(universe, "fetch_sp500_from_wikipedia", fetch)
    return calls


def test_loads_and_caches_sectors(tmp_project, fake_wiki):
    sectors = universe.load_sp500_sectors()
    assert sectors["T1"] == "Energy"
    universe.load_sp500_tickers()
    assert len(fake_wiki) == 1  # zweiter Aufruf kommt aus dem Zwischenspeicher


def test_old_cache_without_sector_is_refreshed(tmp_project, fake_wiki):
    (tmp_project / "data").mkdir()
    pd.DataFrame({"symbol": ["OLD"]}).to_csv(tmp_project / "data" / "sp500_tickers.csv", index=False)
    assert "T0" in universe.load_sp500_tickers()
    assert len(fake_wiki) == 1


def test_old_cache_used_when_wikipedia_down(tmp_project, monkeypatch):
    (tmp_project / "data").mkdir()
    pd.DataFrame({"symbol": ["OLD"]}).to_csv(tmp_project / "data" / "sp500_tickers.csv", index=False)

    def broken():
        raise ConnectionError("offline")

    monkeypatch.setattr(universe, "fetch_sp500_from_wikipedia", broken)
    assert universe.load_sp500_sectors() == {"OLD": universe.UNKNOWN_SECTOR}


def test_membership_from_history_snapshots():
    raw = pd.DataFrame({"date": ["2024-01-02", "2024-02-01", "2024-03-01"],
                        "tickers": ["A,X", "A,B", "A,C"]})
    history = universe.parse_history(raw)
    dates = pd.bdate_range("2023-12-01", "2024-03-29")
    mask = universe.membership_mask(dates, history)
    day = lambda d: mask.loc[pd.Timestamp(d)]
    assert not day("2023-12-15").any()                       # vor dem ersten Stand: unbekannt
    assert day("2024-01-15")[["A", "X"]].all() and not day("2024-01-15")[["B", "C"]].any()
    assert day("2024-02-01")[["A", "B"]].all() and not day("2024-02-01")[["X", "C"]].any()
    assert day("2024-03-29")[["A", "C"]].all() and not day("2024-03-29")[["B", "X"]].any()
    # Stand zu Beginn (A, X) plus alle späteren Mitglieder
    assert universe.historical_symbols(history, pd.Timestamp("2024-01-20")) == ["A", "B", "C", "X"]


def test_history_download_cached_and_fallback(tmp_project, monkeypatch):
    members = ",".join(f"T{i}" for i in range(500))
    days = pd.bdate_range("2020-01-01", periods=120)
    text = "date,tickers\n" + "\n".join(f'{d.date()},"{members}"' for d in days)
    class Resp:
        def raise_for_status(self): pass
    resp = Resp(); resp.text = text
    calls = []
    monkeypatch.setattr(universe.requests, "get", lambda *a, **k: calls.append(1) or resp)
    h = universe.load_sp500_history()
    assert len(h) >= 100 and len(h["symbols"].iloc[0]) == 500
    universe.load_sp500_history()
    assert len(calls) == 1                                   # zweiter Aufruf aus dem Zwischenspeicher
    def broken(*a, **k): raise ConnectionError("offline")
    monkeypatch.setattr(universe.requests, "get", broken)
    assert len(universe.load_sp500_history(refresh=True)) == len(h)
