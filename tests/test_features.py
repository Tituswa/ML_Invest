import numpy as np

import pytest

from bot.features import FEATURE_COLUMNS, build_features, build_target, latest_features


def test_features_shape_and_range(prices):
    X = build_features(prices.close, prices.volume)
    assert list(X.columns) == FEATURE_COLUMNS
    assert X.notna().all().all()
    assert X.min().min() > 0 and X.max().max() <= 1  # Ränge zwischen 0 und 1


def test_no_lookahead(prices):
    """Änderungen an zukünftigen Kursen dürfen frühere Merkmale nicht verändern."""
    X1 = build_features(prices.close, prices.volume)
    cut = prices.close.index[700]
    close2 = prices.close.copy()
    close2.loc[close2.index > cut] *= 3.0  # Zukunft verfälschen
    X2 = build_features(close2, prices.volume)
    past = X1.index.get_level_values("date") <= cut
    np.testing.assert_allclose(X1[past].values, X2.loc[X1[past].index].values)


def test_target_uses_future(prices):
    y = build_target(prices.close, horizon=20)
    last_dates = prices.close.index[-20:]
    assert not y.index.get_level_values("date").isin(last_dates).any()


def test_latest_features(prices):
    X = build_features(prices.close, prices.volume)
    latest = latest_features(X)
    assert len(latest) == prices.close.shape[1]


def test_risk_adjusted_target_prefers_calm_stocks():
    """Gleiche Rendite, aber unterschiedliche Schwankung: die ruhige Aktie bekommt den höheren Rang."""
    import pandas as pd
    rng = np.random.default_rng(1)
    n = 120
    calm = 100 * np.exp(np.cumsum(rng.normal(0, 0.005, n)))
    wild = 100 * np.exp(np.cumsum(rng.normal(0, 0.04, n)))
    close = pd.DataFrame({"CALM": calm, "WILD": wild, "MID": calm * 0.5},
                         index=pd.bdate_range("2024-01-01", periods=n))
    # Ab Tag 80 steigen CALM und WILD in den nächsten 20 Tagen jeweils genau um 10 %
    for col in ["CALM", "WILD"]:
        close.loc[close.index[100], col] = close.loc[close.index[80], col] * 1.10
    close.loc[close.index[100], "MID"] = close.loc[close.index[80], "MID"]  # MID bleibt flach
    day = close.index[80]
    y_ret = build_target(close, 20, "return").xs(day, level="date")
    y_adj = build_target(close, 20, "risk_adjusted").xs(day, level="date")
    assert y_ret["CALM"] == y_ret["WILD"]           # reine Rendite: gleich gut
    assert y_adj["CALM"] > y_adj["WILD"]            # je Risiko: ruhige Aktie vorne


def test_unknown_target_raises(prices):
    with pytest.raises(ValueError):
        build_target(prices.close, 20, "magic")
