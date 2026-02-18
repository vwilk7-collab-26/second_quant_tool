"""Integration test: full pipeline from signal generation through backtest,
walk-forward validation, optimization, and scoring.

Test inventory
--------------
test_signals_produce_at_least_one_trade
    300-bar synthetic uptrend -> generate_signals -> BacktestEngine must
    record >= 1 trade.

test_optimizer_runs_all_combinations
    Small 2x2x2 = 8-combo grid over IS data; verifies 8 BacktestResult
    objects are returned.

test_walk_forward_pipeline
    WalkForwardEngine with 70/30 split; validates the result carries
    both IS and OOS results and a boolean *passed* flag.

test_top_n_sorted_descending
    scorer.top_n() on 8 IS results returns <= 5 ScoredResult objects
    sorted by final_score descending.

test_scored_results_in_valid_range
    Every ScoredResult.final_score is in [0, 100].
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from quant_tool.backtest.engine import BacktestEngine
from quant_tool.optimize.optimizer import run_optimization
from quant_tool.scoring.scorer import ScoredResult, top_n
from quant_tool.strategy.spec import StrategySpec
from quant_tool.strategy.strategy_001 import generate_signals
from quant_tool.walk_forward.engine import WalkForwardEngine

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_SMALL_PARAM_GRID: dict[str, list] = {
    "lookback_period": [5, 10],
    "take_profit_pct": [0.06, 0.10],
    "stop_loss_pct": [0.02, 0.04],
}  # 2 x 2 x 2 = 8 combinations


def _build_synthetic_ohlcv(n: int = 300, seed: int = 42) -> pd.DataFrame:
    """Generate *n* bars of BTC-like OHLCV data with a clear uptrend.

    The close price follows:  close[i] = 30_000 + i * 10 + noise

    This ensures plenty of "prev_high breakout" signals regardless of the
    lookback window chosen in the optimizer grid.
    """
    rng = np.random.default_rng(seed)
    trend = np.arange(n, dtype=float) * 10.0  # +10 USD per bar
    noise = rng.normal(0, 5, n)
    close = 30_000.0 + trend + noise
    high = close + rng.uniform(2, 15, n)
    low = close - rng.uniform(2, 15, n)
    open_ = close - rng.normal(0, 3, n)
    volume = rng.uniform(500, 5_000, n)
    timestamps = pd.date_range("2024-01-01", periods=n, freq="h", tz="UTC")
    return pd.DataFrame(
        {
            "timestamp": timestamps,
            "open": open_,
            "high": high,
            "low": low,
            "close": close,
            "volume": volume,
        }
    )


@pytest.fixture(scope="module")
def base_spec() -> StrategySpec:
    return StrategySpec(
        project_id="integration-test",
        symbol="BTC/USDT",
        timeframe="1h",
        start_date="240101",
        end_date="241231",
        lookback_period=10,
        stop_loss_pct=0.03,
        take_profit_pct=0.08,
    )


@pytest.fixture(scope="module")
def raw_df() -> pd.DataFrame:
    return _build_synthetic_ohlcv(n=300)


@pytest.fixture(scope="module")
def is_df(raw_df: pd.DataFrame) -> pd.DataFrame:
    """In-sample slice: first 70% of bars (210 bars)."""
    cutoff = int(len(raw_df) * 0.7)
    return raw_df.iloc[:cutoff].copy()


@pytest.fixture(scope="module")
def oos_df(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Out-of-sample slice: last 30% of bars (90 bars)."""
    cutoff = int(len(raw_df) * 0.7)
    return raw_df.iloc[cutoff:].copy()


@pytest.fixture(scope="module")
def is_results(is_df: pd.DataFrame, base_spec: StrategySpec) -> list:
    """8 BacktestResult objects from the small 2x2x2 grid over IS data."""
    return run_optimization(is_df, base_spec, _SMALL_PARAM_GRID)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


def test_signals_produce_at_least_one_trade(raw_df: pd.DataFrame, base_spec: StrategySpec) -> None:
    """With a clear uptrend, strategy_001 must fire at least one trade."""
    df_signals = generate_signals(raw_df, base_spec)
    engine = BacktestEngine(base_spec)
    result = engine.run(df_signals)

    assert result.total_trades >= 1, (
        f"Expected >= 1 trade on a 300-bar uptrend, got {result.total_trades}. "
        "Check generate_signals() or BacktestEngine."
    )


def test_optimizer_runs_all_combinations(is_results: list) -> None:
    """run_optimization must return exactly one BacktestResult per grid combo."""
    expected = 2 * 2 * 2  # _SMALL_PARAM_GRID has 8 combinations
    assert len(is_results) == expected, (
        f"Expected {expected} BacktestResult objects, got {len(is_results)}."
    )


def test_walk_forward_pipeline(
    raw_df: pd.DataFrame,
    base_spec: StrategySpec,
    is_df: pd.DataFrame,
    oos_df: pd.DataFrame,
) -> None:
    """WalkForwardEngine must split, backtest IS/OOS, and return a result with a bool flag."""
    df_signals_is = generate_signals(is_df, base_spec)
    df_signals_oos = generate_signals(oos_df, base_spec)

    bt_engine = BacktestEngine(base_spec)
    is_result = bt_engine.run(df_signals_is)
    oos_result = bt_engine.run(df_signals_oos)

    wf_engine = WalkForwardEngine(split_ratio=0.7)
    wf_result = wf_engine.validate(is_result, oos_result)

    assert hasattr(wf_result, "passed"), "WalkForwardResult must have a 'passed' attribute."
    assert isinstance(wf_result.passed, bool), "'passed' must be a bool."
    assert wf_result.in_sample is is_result, "in_sample must be the IS BacktestResult."
    assert wf_result.out_of_sample is oos_result, "out_of_sample must be the OOS BacktestResult."


def test_top_n_sorted_descending(is_results: list) -> None:
    """top_n() on IS results must return ScoredResult objects sorted by final_score desc."""
    ranked = top_n(is_results, n=5)

    assert len(ranked) <= 5, f"top_n(n=5) must return at most 5 items, got {len(ranked)}."
    assert len(ranked) > 0, "top_n() returned an empty list; expected at least 1 result."

    scores = [s.final_score for s in ranked]
    assert scores == sorted(scores, reverse=True), (
        f"ScoredResult list is not sorted descending by final_score: {scores}"
    )


def test_scored_results_in_valid_range(is_results: list) -> None:
    """Every ScoredResult.final_score must be in the closed interval [0, 100]."""
    from quant_tool.scoring.scorer import score_results

    scored = score_results(is_results)
    assert len(scored) == len(is_results), "score_results must return one entry per input."

    for s in scored:
        assert isinstance(s, ScoredResult), f"Expected ScoredResult, got {type(s)}."
        assert 0.0 <= s.final_score <= 100.0, (
            f"final_score {s.final_score} is outside [0, 100] for sim_index={s.sim_index}."
        )
