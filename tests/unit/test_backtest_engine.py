"""Unit tests for the backtest engine."""

from __future__ import annotations

import pandas as pd
import pytest

from quant_tool.backtest.engine import BacktestEngine
from quant_tool.strategy.spec import StrategySpec


def _make_spec(**kwargs) -> StrategySpec:
    defaults = dict(
        project_id="test-proj",
        symbol="BTC/USDT",
        timeframe="1h",
        start_date="240101",
        end_date="241231",
        initial_capital=10_000.0,
        fee_rate=0.001,
        slippage_rate=0.0005,
        lookback_period=5,
        stop_loss_pct=0.02,
        take_profit_pct=0.05,
    )
    defaults.update(kwargs)
    return StrategySpec(**defaults)


def _make_ohlcv(prices: list[tuple]) -> pd.DataFrame:
    """Create a minimal OHLCV DataFrame.

    prices: list of (open, high, low, close, signal)
    """
    from datetime import datetime, timedelta

    import pandas as pd

    base = datetime(2024, 1, 1)
    rows = []
    for i, (o, h, lo, c, sig) in enumerate(prices):
        rows.append(
            {
                "timestamp": base + timedelta(hours=i),
                "open": o,
                "high": h,
                "low": lo,
                "close": c,
                "signal": sig,
            }
        )
    return pd.DataFrame(rows)


class TestNoSignals:
    def test_no_signals_returns_initial_capital(self):
        df = _make_ohlcv(
            [
                (100, 105, 95, 102, 0),
                (102, 108, 100, 106, 0),
                (106, 110, 104, 109, 0),
            ]
        )
        spec = _make_spec()
        result = BacktestEngine(spec).run(df)
        assert result.total_trades == 0
        assert abs(result.total_return_pct) < 1e-9


class TestNextBarOpenFill:
    def test_entry_fills_at_next_bar_open(self):
        """Signal on bar[0] -> entry at bar[1] open."""
        df = _make_ohlcv(
            [
                (100, 105, 95, 102, 1),  # bar 0: signal fires
                (
                    108,
                    120,
                    107,
                    115,
                    0,
                ),  # bar 1: entry fills at open=108, TP=108*1.05=113.4 < high=120
                (115, 120, 113, 118, 0),  # bar 2: not needed
            ]
        )
        spec = _make_spec(take_profit_pct=0.05, stop_loss_pct=0.02)
        result = BacktestEngine(spec).run(df)
        assert result.total_trades == 1
        assert result.trades[0].exit_reason == "take_profit"
        assert result.total_return_pct > 0


class TestStopLoss:
    def test_stop_loss_triggered(self):
        """Entry fills at next bar open; stop-loss triggered when low drops below SL."""
        # SL = 108 * (1 - 0.02) = 105.84
        df = _make_ohlcv(
            [
                (100, 105, 95, 102, 1),  # bar 0: signal fires
                (108, 110, 105, 106, 0),  # bar 1: entry at open=108, SL=105.84, low=105 < SL
                (106, 108, 104, 107, 0),  # bar 2: not needed
            ]
        )
        spec = _make_spec(take_profit_pct=0.10, stop_loss_pct=0.02)
        result = BacktestEngine(spec).run(df)
        assert result.total_trades == 1
        assert result.trades[0].exit_reason == "stop_loss"
        assert result.total_return_pct < 0


class TestNoReentryWhileOpen:
    def test_second_signal_ignored_while_in_position(self):
        """A second signal fires while position is open; no double entry."""
        df = _make_ohlcv(
            [
                (100, 105, 95, 102, 1),  # bar 0: signal 1
                (108, 109, 107, 108, 1),  # bar 1: entry fills at open=108; second signal fires
                (108, 109, 107, 108, 0),  # bar 2: would be entry for signal 2 if not blocked
                (108, 130, 107, 125, 0),  # bar 3: TP hit (108*1.05=113.4 < high=130)
            ]
        )
        spec = _make_spec(take_profit_pct=0.05, stop_loss_pct=0.02)
        result = BacktestEngine(spec).run(df)
        assert result.total_trades == 1


class TestEndOfDataClose:
    def test_open_position_closed_at_end(self):
        """If a position is still open at end of data, it is force-closed."""
        df = _make_ohlcv(
            [
                (100, 105, 95, 102, 1),  # bar 0: signal fires
                (108, 109, 107, 108, 0),  # bar 1: entry fills; no SL/TP hit
                (108, 109, 107, 108, 0),  # bar 2: no exit
            ]
        )
        spec = _make_spec(take_profit_pct=0.20, stop_loss_pct=0.20)  # wide SL/TP
        result = BacktestEngine(spec).run(df)
        assert result.total_trades == 1
        assert result.trades[0].exit_reason == "end_of_data"


class TestLookaheadBias:
    def test_prev_high_excludes_current_bar(self):
        """The lookback window must NOT include the current bar (lookahead check).

        Strategy: if signal fires based on prev_high computed FROM generate_signals,
        the engine itself doesn't compute prev_high -- it just reads the signal column.
        This test verifies the generate_signals function respects the boundary.
        """
        from quant_tool.strategy.strategy_001 import generate_signals

        # 5 bars: bars 0-3 build up the window; bar 4 should see prev_high = max(high[0..3])
        df = pd.DataFrame(
            {
                "timestamp": pd.date_range("2024-01-01", periods=5, freq="1h"),
                "open": [100, 101, 102, 103, 104],
                "high": [
                    105,
                    106,
                    107,
                    108,
                    200,
                ],  # bar 4 has high=200 but current high != prev_high
                "low": [99, 100, 101, 102, 103],
                "close": [102, 103, 104, 105, 150],  # close=150 > prev_high=108 -> signal
                "volume": [1000] * 5,
            }
        )
        spec = _make_spec(lookback_period=3, take_profit_pct=0.10, stop_loss_pct=0.05)
        result_df = generate_signals(df, spec)

        # prev_high at bar 4 = max(high[1], high[2], high[3]) = max(106,107,108) = 108
        # current bar high=200 is NOT used (lookahead)
        assert result_df.loc[4, "prev_high"] == pytest.approx(108.0)
