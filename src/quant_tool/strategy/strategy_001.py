"""Strategy 001 – Previous High Breakout.

Logic
-----
1. For each bar, compute the highest *high* over the previous ``lookback_period`` bars.
2. If the current close exceeds that high, enter long.
3. Exit on stop-loss or take-profit.
"""

from __future__ import annotations

import pandas as pd

from quant_tool.strategy.spec import StrategySpec


def generate_signals(df: pd.DataFrame, spec: StrategySpec) -> pd.DataFrame:
    """Annotate *df* with signal columns and return a copy.

    New columns added
    -----------------
    prev_high   : rolling max of 'high' over lookback_period bars (exclusive of current)
    signal      : 1 = go long, 0 = no position
    entry_price : closing price when signal fires
    stop_loss   : computed stop price
    take_profit : computed target price
    """
    df = df.copy()
    df["prev_high"] = df["high"].shift(1).rolling(spec.lookback_period).max()

    df["signal"] = (df["close"] > df["prev_high"]).astype(int)
    df["entry_price"] = df["close"].where(df["signal"] == 1)
    df["stop_loss"] = df["entry_price"] * (1 - spec.stop_loss_pct)
    df["take_profit"] = df["entry_price"] * (1 + spec.take_profit_pct)
    return df
