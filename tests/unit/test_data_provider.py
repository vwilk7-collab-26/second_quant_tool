"""Unit tests for the data provider abstraction."""

from __future__ import annotations

import pandas as pd
import pytest

from quant_tool.data.provider import DataProvider


class _MockProvider(DataProvider):
    def fetch_ohlcv(self, symbol, timeframe, since=None, limit=None) -> pd.DataFrame:
        return pd.DataFrame(
            [[1_000_000, 100, 110, 90, 105, 5000]],
            columns=["timestamp", "open", "high", "low", "close", "volume"],
        )


def test_mock_provider_returns_dataframe():
    provider = _MockProvider()
    df = provider.fetch_ohlcv("BTC/USDT", "1h")
    assert isinstance(df, pd.DataFrame)
    assert list(df.columns) == ["timestamp", "open", "high", "low", "close", "volume"]
    assert len(df) == 1


def test_abstract_provider_cannot_be_instantiated():
    with pytest.raises(TypeError):
        DataProvider()
