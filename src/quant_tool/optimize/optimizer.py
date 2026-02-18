"""ParameterOptimizer – exhaustive grid search over StrategySpec parameter ranges.

Public API
----------
STRATEGY_001_PARAM_GRID
    Default parameter grid for Strategy 001 (220 combinations: 5x11x4).

run_optimization(df, base_spec, param_grid) -> list[BacktestResult]
    Run BacktestEngine for every combination in *param_grid* and return
    all BacktestResult objects.  Raises ValueError when the grid exceeds
    MAX_COMBINATIONS.

ParameterOptimizer
    Low-level iterator that yields one StrategySpec per combination
    (used internally by run_optimization).
"""

from __future__ import annotations

import itertools
from collections.abc import Iterator
from typing import Any

import pandas as pd

from quant_tool.backtest.engine import BacktestEngine
from quant_tool.backtest.models import BacktestResult
from quant_tool.config.constants import MAX_COMBINATIONS
from quant_tool.strategy.spec import StrategySpec
from quant_tool.strategy.strategy_001 import generate_signals

# ---------------------------------------------------------------------------
# Strategy 001 default grid: 5 × 11 × 4 = 220 combinations
# ---------------------------------------------------------------------------
STRATEGY_001_PARAM_GRID: dict[str, list] = {
    "lookback_period": [5, 10, 20, 40, 60],
    "take_profit_pct": [0.05, 0.06, 0.07, 0.08, 0.09, 0.10, 0.11, 0.12, 0.13, 0.14, 0.15],
    "stop_loss_pct": [0.02, 0.03, 0.04, 0.05],
}


def run_optimization(
    df: pd.DataFrame,
    base_spec: StrategySpec,
    param_grid: dict[str, list] | None = None,
) -> list[BacktestResult]:
    """Run BacktestEngine for every parameter combination in *param_grid*.

    Parameters
    ----------
    df:
        Raw OHLCV DataFrame (columns: timestamp, open, high, low, close, volume).
    base_spec:
        Base StrategySpec whose non-grid fields are inherited by every
        combination.
    param_grid:
        Mapping of StrategySpec field name -> list of candidate values.
        Defaults to ``STRATEGY_001_PARAM_GRID`` when *None*.

    Returns
    -------
    list[BacktestResult]
        One entry per parameter combination, in grid-iteration order.

    Raises
    ------
    ValueError
        If the total number of combinations exceeds ``MAX_COMBINATIONS``.
    """
    if param_grid is None:
        param_grid = STRATEGY_001_PARAM_GRID

    optimizer = ParameterOptimizer(base_spec)
    results: list[BacktestResult] = []

    for spec in optimizer.iterate(param_grid):
        df_signals = generate_signals(df, spec)
        engine = BacktestEngine(spec)
        results.append(engine.run(df_signals))

    return results


# ---------------------------------------------------------------------------
# Low-level iterator
# ---------------------------------------------------------------------------


class ParameterOptimizer:
    """Grid-search optimizer that yields one StrategySpec per combination.

    Usage
    -----
    >>> optimizer = ParameterOptimizer(base_spec)
    >>> grid = {
    ...     "lookback_period": [10, 20, 30],
    ...     "stop_loss_pct": [0.01, 0.02],
    ... }
    >>> for spec in optimizer.iterate(grid):
    ...     result = BacktestEngine(spec).run(df_with_signals)
    """

    def __init__(self, base_spec: StrategySpec) -> None:
        self.base_spec = base_spec

    def iterate(self, param_grid: dict[str, list[Any]]) -> Iterator[StrategySpec]:
        """Yield one :class:`StrategySpec` per parameter combination.

        Raises
        ------
        ValueError
            If the total number of combinations exceeds ``MAX_COMBINATIONS``.
        """
        keys = list(param_grid.keys())
        values = list(param_grid.values())
        combos = list(itertools.product(*values))

        if len(combos) > MAX_COMBINATIONS:
            raise ValueError(
                f"Parameter grid produces {len(combos):,} combinations "
                f"which exceeds MAX_COMBINATIONS={MAX_COMBINATIONS:,}. "
                "Please reduce the grid size."
            )

        for combo in combos:
            overrides = dict(zip(keys, combo, strict=True))
            yield self.base_spec.model_copy(update=overrides)

    @staticmethod
    def count_combinations(param_grid: dict[str, list[Any]]) -> int:
        """Return the total number of combinations without iterating."""
        result = 1
        for v in param_grid.values():
            result *= len(v)
        return result
