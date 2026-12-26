import pytest

from src.config import CRISES, TICKERS, USD_ASSETS, WEIGHTS


def test_weights_sum_to_one():
    assert sum(WEIGHTS.values()) == pytest.approx(1.0)


def test_every_asset_has_a_price_source():
    assert set(WEIGHTS) == set(TICKERS) | {"usd_cash"}
    assert set(USD_ASSETS) <= set(WEIGHTS)


def test_crisis_windows_are_in_order():
    assert all(start < end for start, end in CRISES.values())
