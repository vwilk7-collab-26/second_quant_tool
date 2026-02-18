"""Binance OHLCV provider backed by CCXT."""

from __future__ import annotations

from pathlib import Path

import ccxt
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from quant_tool.config.constants import CACHE_DIR, SUPPORTED_TIMEFRAMES
from quant_tool.data.provider import DataProvider


class BinanceCCXTProvider(DataProvider):
    """Fetches OHLCV data from Binance via CCXT with local Parquet caching."""

    COLUMNS = ["timestamp", "open", "high", "low", "close", "volume"]

    def __init__(self, cache_dir: str = CACHE_DIR) -> None:
        self._exchange = ccxt.binance({"enableRateLimit": True})
        self._cache_dir = Path(cache_dir)
        self._cache_dir.mkdir(parents=True, exist_ok=True)

    def fetch_ohlcv(
        self,
        symbol: str,
        timeframe: str,
        since: int | None = None,
        limit: int | None = None,
    ) -> pd.DataFrame:
        if timeframe not in SUPPORTED_TIMEFRAMES:
            raise ValueError(
                f"Unsupported timeframe: {timeframe}. Choose from {SUPPORTED_TIMEFRAMES}"
            )

        cache_file = self._cache_path(symbol, timeframe)
        if cache_file.exists():
            return self._read_cache(cache_file)

        raw = self._exchange.fetch_ohlcv(symbol, timeframe, since=since, limit=limit)
        df = pd.DataFrame(raw, columns=self.COLUMNS)
        df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms", utc=True)
        self._write_cache(df, cache_file)
        return df

    def _cache_path(self, symbol: str, timeframe: str) -> Path:
        safe_symbol = symbol.replace("/", "_")
        return self._cache_dir / f"{safe_symbol}_{timeframe}.parquet"

    @staticmethod
    def _read_cache(path: Path) -> pd.DataFrame:
        return pq.read_table(path).to_pandas()

    @staticmethod
    def _write_cache(df: pd.DataFrame, path: Path) -> None:
        table = pa.Table.from_pandas(df)
        pq.write_table(table, path)
