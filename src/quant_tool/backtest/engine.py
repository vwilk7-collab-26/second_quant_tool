"""BacktestEngine - drives a single strategy run over historical OHLCV data."""

from __future__ import annotations

import uuid

import pandas as pd

from quant_tool.backtest.models import BacktestResult, Trade
from quant_tool.strategy.spec import StrategySpec


class BacktestEngine:
    """Bar-by-bar backtester implementing next-bar open fill model.

    Fill model (per strategy_001_prev_high_breakout.md):
    - Signal fires on bar[i] when close > prev_high
    - Entry fills at bar[i+1] OPEN price (next-bar open)
    - Stop-loss / take-profit checked on bar[i+1] using low/high
    - If neither SL nor TP hit on bar[i+1], position carries to bar[i+2], etc.
    """

    def __init__(self, spec: StrategySpec) -> None:
        self.spec = spec

    def run(self, df: pd.DataFrame) -> BacktestResult:
        """Execute the backtest and return a BacktestResult.

        df must contain columns: timestamp, open, high, low, close, signal
        signal column: 1 = breakout confirmed this bar (entry on NEXT bar open)
        """
        spec = self.spec
        capital = spec.initial_capital
        equity_curve: list[float] = [capital]
        trades: list[Trade] = []

        in_position = False
        entry_price: float | None = None
        entry_time = None
        stop_loss_price: float | None = None
        take_profit_price: float | None = None

        rows = list(df.itertuples(index=False))
        n = len(rows)

        for i, row in enumerate(rows):
            # --- Update equity curve with unrealized P&L (mark-to-market at close) ---
            if in_position and entry_price is not None:
                unrealized_pnl = capital * ((row.close - entry_price) / entry_price)
                equity_curve.append(capital + unrealized_pnl)
            else:
                equity_curve.append(capital)

            # --- Check exit conditions for open position ---
            if in_position and entry_price is not None:
                exit_price: float | None = None
                exit_reason: str | None = None

                # Stop-loss check (low touches or goes below SL)
                if row.low <= stop_loss_price:
                    exit_price = stop_loss_price
                    exit_reason = "stop_loss"
                # Take-profit check (high touches or exceeds TP)
                elif row.high >= take_profit_price:
                    exit_price = take_profit_price
                    exit_reason = "take_profit"

                if exit_price is not None:
                    fee = capital * spec.fee_rate
                    slippage_cost = capital * spec.slippage_rate
                    pnl_pct = (exit_price - entry_price) / entry_price
                    gross_pnl = capital * pnl_pct
                    net_pnl = gross_pnl - fee - slippage_cost

                    trades.append(
                        Trade(
                            entry_time=entry_time,
                            exit_time=row.timestamp,
                            symbol=spec.symbol,
                            side="long",
                            entry_price=entry_price,
                            exit_price=exit_price,
                            quantity=capital / entry_price,
                            pnl=net_pnl,
                            pnl_pct=pnl_pct * 100,
                            exit_reason=exit_reason,
                        )
                    )
                    capital += net_pnl
                    # Update equity curve tail with realized capital
                    equity_curve[-1] = capital
                    in_position = False
                    entry_price = None
                    stop_loss_price = None
                    take_profit_price = None

            # --- Check for new entry signal (only when flat) ---
            # Signal on current bar means: enter at NEXT bar's open
            # We set pending via the NEXT iteration where we check the flag
            if not in_position and getattr(row, "signal", 0) == 1 and i + 1 < n:
                # Entry fills at next bar open
                next_row = rows[i + 1]
                fill_price = next_row.open * (1 + spec.slippage_rate)
                entry_fee = capital * spec.fee_rate
                capital -= entry_fee  # deduct entry fee immediately
                entry_price = fill_price
                entry_time = next_row.timestamp
                stop_loss_price = fill_price * (1 - spec.stop_loss_pct)
                take_profit_price = fill_price * (1 + spec.take_profit_pct)
                in_position = True

        # --- Force-close any open position at last bar close ---
        if in_position and entry_price is not None and n > 0:
            last_row = rows[-1]
            exit_price = last_row.close
            pnl_pct = (exit_price - entry_price) / entry_price
            gross_pnl = capital * pnl_pct
            exit_fee = capital * spec.fee_rate
            net_pnl = gross_pnl - exit_fee
            trades.append(
                Trade(
                    entry_time=entry_time,
                    exit_time=last_row.timestamp,
                    symbol=spec.symbol,
                    side="long",
                    entry_price=entry_price,
                    exit_price=exit_price,
                    quantity=capital / entry_price,
                    pnl=net_pnl,
                    pnl_pct=pnl_pct * 100,
                    exit_reason="end_of_data",
                )
            )
            capital += net_pnl
            equity_curve[-1] = capital

        return self._compute_metrics(
            trades=trades,
            equity_curve=equity_curve,
            initial_capital=spec.initial_capital,
            final_capital=capital,
        )

    def _compute_metrics(
        self,
        trades: list[Trade],
        equity_curve: list[float],
        initial_capital: float,
        final_capital: float,
    ) -> BacktestResult:
        spec = self.spec
        total_return_pct = (final_capital - initial_capital) / initial_capital * 100

        # Max drawdown (peak-to-trough on equity curve)
        peak = initial_capital
        mdd = 0.0
        for v in equity_curve:
            if v > peak:
                peak = v
            if peak > 0:
                dd = (peak - v) / peak
                if dd > mdd:
                    mdd = dd

        # Win rate and profit factor
        wins = [t for t in trades if t.pnl > 0]
        losses = [t for t in trades if t.pnl <= 0]
        win_rate = len(wins) / len(trades) * 100 if trades else 0.0
        gross_profit = sum(t.pnl for t in wins)
        gross_loss = abs(sum(t.pnl for t in losses))
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else float("inf")

        result = BacktestResult(
            run_id=str(uuid.uuid4()),
            project_id=spec.project_id,
            strategy_id=spec.strategy_id,
            symbol=spec.symbol,
            timeframe=spec.timeframe,
            start_date=spec.start_date,
            end_date=spec.end_date,
            initial_capital=initial_capital,
            final_capital=final_capital,
            total_return_pct=total_return_pct,
            max_drawdown_pct=mdd * 100,
            win_rate=win_rate,
            profit_factor=profit_factor,
            total_trades=len(trades),
        )
        result.trades = trades
        result.equity_curve = equity_curve
        return result
