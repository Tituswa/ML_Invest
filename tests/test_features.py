import numpy as np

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
