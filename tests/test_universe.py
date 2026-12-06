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
