"""WalkForwardEngine – single-fold 70 / 30 in-sample / out-of-sample validation."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from quant_tool.backtest.models import BacktestResult
from quant_tool.config.constants import (
    IS_SPLIT_RATIO,
    OOS_MDD_MULTIPLIER,
    OOS_MIN_TRADES,
    OOS_ROI_MULTIPLIER,
)


@dataclass
class WalkForwardResult:
    """Holds IS and OOS results plus a pass/fail flag."""

    in_sample: BacktestResult
    out_of_sample: BacktestResult
    passed: bool
    failure_reason: str | None = None


class WalkForwardEngine:
    """Splits data into IS / OOS portions and validates OOS performance.

    Validation rules (OOS must satisfy ALL):
    1. ``total_trades >= OOS_MIN_TRADES``
    2. ``max_drawdown_pct <= in_sample.max_drawdown_pct * OOS_MDD_MULTIPLIER``
    3. ``total_return_pct >= in_sample.total_return_pct * OOS_ROI_MULTIPLIER``
    """

    def __init__(self, split_ratio: float = IS_SPLIT_RATIO) -> None:
        if not 0 < split_ratio < 1:
            raise ValueError("split_ratio must be between 0 and 1 (exclusive).")
        self.split_ratio = split_ratio

    def split(self, df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Return (in_sample_df, out_of_sample_df)."""
        cutoff = int(len(df) * self.split_ratio)
        return df.iloc[:cutoff].copy(), df.iloc[cutoff:].copy()

    def validate(
        self,
        is_result: BacktestResult,
        oos_result: BacktestResult,
    ) -> WalkForwardResult:
        """Apply OOS validation rules and return a :class:`WalkForwardResult`."""
        if oos_result.total_trades < OOS_MIN_TRADES:
            return WalkForwardResult(
                in_sample=is_result,
                out_of_sample=oos_result,
                passed=False,
                failure_reason=f"OOS trades {oos_result.total_trades} < minimum {OOS_MIN_TRADES}",
            )

        max_allowed_mdd = is_result.max_drawdown_pct * OOS_MDD_MULTIPLIER
        if oos_result.max_drawdown_pct > max_allowed_mdd:
            return WalkForwardResult(
                in_sample=is_result,
                out_of_sample=oos_result,
                passed=False,
                failure_reason=(
                    f"OOS MDD {oos_result.max_drawdown_pct:.2f}% > allowed {max_allowed_mdd:.2f}%"
                ),
            )

        min_required_roi = is_result.total_return_pct * OOS_ROI_MULTIPLIER
        if oos_result.total_return_pct < min_required_roi:
            return WalkForwardResult(
                in_sample=is_result,
                out_of_sample=oos_result,
                passed=False,
                failure_reason=(
                    f"OOS ROI {oos_result.total_return_pct:.2f}% < required {min_required_roi:.2f}%"
                ),
            )

        return WalkForwardResult(
            in_sample=is_result,
            out_of_sample=oos_result,
            passed=True,
        )
