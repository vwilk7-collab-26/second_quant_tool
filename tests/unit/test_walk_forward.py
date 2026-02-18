"""Unit tests for WalkForwardEngine."""

from __future__ import annotations

import pandas as pd
import pytest

from quant_tool.backtest.models import BacktestResult
from quant_tool.walk_forward.engine import WalkForwardEngine


def _make_df(n: int = 100) -> pd.DataFrame:
    return pd.DataFrame({"bar": range(n)})


def _make_result(
    total_trades=10, max_drawdown_pct=10.0, total_return_pct=20.0, **kw
) -> BacktestResult:
    return BacktestResult(
        run_id="r1",
        project_id="p1",
        strategy_id="s1",
        symbol="BTC/USDT",
        timeframe="1h",
        start_date="2022-01-01",
        end_date="2022-12-31",
        initial_capital=10_000.0,
        total_trades=total_trades,
        max_drawdown_pct=max_drawdown_pct,
        total_return_pct=total_return_pct,
        **kw,
    )


def test_split_ratio():
    engine = WalkForwardEngine(split_ratio=0.7)
    df = _make_df(100)
    is_df, oos_df = engine.split(df)
    assert len(is_df) == 70
    assert len(oos_df) == 30


def test_invalid_split_ratio():
    with pytest.raises(ValueError):
        WalkForwardEngine(split_ratio=1.1)


def test_oos_passes_all_rules():
    engine = WalkForwardEngine()
    is_result = _make_result(total_trades=20, max_drawdown_pct=10.0, total_return_pct=30.0)
    oos_result = _make_result(total_trades=8, max_drawdown_pct=12.0, total_return_pct=18.0)
    wf = engine.validate(is_result, oos_result)
    assert wf.passed is True


def test_oos_fails_min_trades():
    engine = WalkForwardEngine()
    is_result = _make_result(total_trades=20)
    oos_result = _make_result(total_trades=2)
    wf = engine.validate(is_result, oos_result)
    assert wf.passed is False
    assert "trades" in wf.failure_reason.lower()


def test_oos_fails_mdd():
    engine = WalkForwardEngine()
    is_result = _make_result(max_drawdown_pct=10.0, total_trades=20)
    # OOS MDD = 20% > 10% * 1.5 = 15%
    oos_result = _make_result(max_drawdown_pct=20.0, total_trades=10)
    wf = engine.validate(is_result, oos_result)
    assert wf.passed is False
    assert "MDD" in wf.failure_reason


def test_oos_fails_roi():
    engine = WalkForwardEngine()
    is_result = _make_result(total_return_pct=30.0, total_trades=20)
    # OOS ROI = 5% < 30% * 0.5 = 15%
    oos_result = _make_result(total_return_pct=5.0, total_trades=10, max_drawdown_pct=5.0)
    wf = engine.validate(is_result, oos_result)
    assert wf.passed is False
    assert "ROI" in wf.failure_reason
