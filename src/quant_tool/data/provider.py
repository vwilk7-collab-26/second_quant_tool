"""Abstract base class for OHLCV data providers."""

from __future__ import annotations

from abc import ABC, abstractmethod

import pandas as pd


class DataProvider(ABC):
    """Fetch and cache OHLCV candlestick data."""

    @abstractmethod
    def fetch_ohlcv(
        self,
        symbol: str,
        timeframe: str,
        since: int | None = None,
        limit: int | None = None,
    ) -> pd.DataFrame:
        """Return a DataFrame with columns [timestamp, open, high, low, close, volume]."""
