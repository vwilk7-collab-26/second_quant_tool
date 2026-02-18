"""StrategySpec Pydantic model – defines all user-configurable strategy parameters."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

from quant_tool.config.constants import (
    DEFAULT_FEE_RATE,
    DEFAULT_SLIPPAGE_RATE,
    SUPPORTED_TIMEFRAMES,
)


class StrategySpec(BaseModel):
    """Validated specification for a strategy run."""

    model_config = ConfigDict(frozen=True)

    # --- Identity ---
    project_id: str = Field(..., description="Unique project identifier.")
    strategy_id: str = Field("strategy_001", description="Strategy module to use.")

    # --- Market ---
    symbol: str = Field(..., examples=["BTC/USDT"])
    timeframe: str = Field("1h", description=f"One of {SUPPORTED_TIMEFRAMES}")
    start_date: str = Field(..., examples=["260101"], description="YYMMDD format (UTC)")
    end_date: str = Field(..., examples=["261231"], description="YYMMDD format (UTC)")

    # --- Capital ---
    initial_capital: float = Field(10_000.0, gt=0)

    # --- Cost model ---
    fee_rate: float = Field(DEFAULT_FEE_RATE, ge=0.0, le=0.05)
    slippage_rate: float = Field(DEFAULT_SLIPPAGE_RATE, ge=0.0, le=0.05)

    # --- Strategy-specific parameters (strategy_001) ---
    lookback_period: int = Field(
        20, ge=1, description="Bars to look back for previous high (current bar excluded)."
    )
    stop_loss_pct: float = Field(
        0.02, gt=0.0, le=1.0, description="Stop-loss as fraction of entry price."
    )
    take_profit_pct: float = Field(
        0.05, gt=0.0, le=10.0, description="Take-profit as fraction of entry price."
    )

    @field_validator("timeframe")
    @classmethod
    def validate_timeframe(cls, v: str) -> str:
        if v not in SUPPORTED_TIMEFRAMES:
            raise ValueError(f"timeframe must be one of {SUPPORTED_TIMEFRAMES}, got '{v}'")
        return v

    @field_validator("start_date", "end_date")
    @classmethod
    def validate_date_format(cls, v: str) -> str:
        if not (len(v) == 6 and v.isdigit()):
            raise ValueError(f"Date must be YYMMDD format (6 digits), got '{v}'")
        month = int(v[2:4])
        day = int(v[4:6])
        if not (1 <= month <= 12):
            raise ValueError(f"Invalid month {month} in date '{v}'")
        if not (1 <= day <= 31):
            raise ValueError(f"Invalid day {day} in date '{v}'")
        return v
