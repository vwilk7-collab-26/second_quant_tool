"""Dataclasses representing backtest results."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Trade:
    """A single completed trade."""

    entry_time: datetime
    exit_time: datetime
    symbol: str
    side: str  # "long" | "short"
    entry_price: float
    exit_price: float
    quantity: float
    pnl: float
    pnl_pct: float
    exit_reason: str  # "stop_loss" | "take_profit" | "end_of_data"


@dataclass
class BacktestResult:
    """Aggregated result of a single backtest run."""

    run_id: str
    project_id: str
    strategy_id: str
    symbol: str
    timeframe: str
    start_date: str
    end_date: str
    initial_capital: float

    # --- Core metrics ---
    final_capital: float = 0.0
    total_return_pct: float = 0.0
    annualized_return_pct: float = 0.0
    max_drawdown_pct: float = 0.0
    sharpe_ratio: float = 0.0
    win_rate: float = 0.0
    profit_factor: float = 0.0
    total_trades: int = 0

    trades: list[Trade] = field(default_factory=list)
    equity_curve: list[float] = field(default_factory=list)
