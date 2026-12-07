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


def test_parse_changes_table_with_wikipedia_headers():
    raw = pd.DataFrame(
        [["March 1, 2024", "NEW", "New Corp", "OLD", "Old Corp", "Grund"],
         ["January 5, 2023", "ABC", "Abc Inc", None, None, "Grund"]],
        columns=pd.MultiIndex.from_tuples([
            ("Effective Date", "Effective Date"), ("Added", "Ticker"), ("Added", "Security"),
            ("Removed", "Ticker"), ("Removed", "Security"), ("Reason", "Reason")]),
    )
    navbox = pd.DataFrame({"vteS&P 500 companies": ["a"], "vteS&P 500 companies.1": ["b"]})
    changes = universe.find_changes_table([pd.DataFrame({"Symbol": ["A"]}), navbox, raw])
    assert list(changes["added"]) == ["ABC", "NEW"]           # nach Datum sortiert
    assert pd.isna(changes["removed"].iloc[0])
    assert changes["removed"].iloc[1] == "OLD"


def test_membership_mask_rewinds_changes():
    dates = pd.bdate_range("2024-01-01", "2024-03-29")
    changes = pd.DataFrame({
        "date": pd.to_datetime(["2024-02-01", "2024-03-01"]),
        "added": ["B", "C"],
        "removed": ["X", "B"],
    })
    mask = universe.membership_mask(dates, current=["A", "C"], changes=changes)
    day = lambda d: mask.loc[pd.Timestamp(d)]
    # Januar: A und X, B noch nicht
    assert day("2024-01-15")[["A", "X"]].all() and not day("2024-01-15")[["B", "C"]].any()
    # ab 1. Februar: B statt X
    assert day("2024-02-01")[["A", "B"]].all() and not day("2024-02-01")[["X", "C"]].any()
    # ab 1. März: C statt B, das ist die heutige Zusammensetzung
    assert day("2024-03-01")[["A", "C"]].all() and not day("2024-03-01")[["B", "X"]].any()
    assert universe.historical_symbols(["A", "C"], changes, pd.Timestamp("2024-02-15")) == ["A", "B", "C"]
