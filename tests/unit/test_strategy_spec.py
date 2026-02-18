"""Unit tests for StrategySpec validation."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from quant_tool.strategy.spec import StrategySpec


def _valid_kwargs() -> dict:
    return {
        "project_id": "proj-001",
        "symbol": "BTC/USDT",
        "timeframe": "1h",
        "start_date": "220101",
        "end_date": "221231",
    }


def test_default_values():
    spec = StrategySpec(**_valid_kwargs())
    assert spec.initial_capital == 10_000.0
    assert spec.fee_rate == 0.001
    assert spec.slippage_rate == 0.0005
    assert spec.lookback_period == 20


def test_custom_values():
    spec = StrategySpec(**_valid_kwargs(), lookback_period=50, stop_loss_pct=0.03)
    assert spec.lookback_period == 50
    assert spec.stop_loss_pct == 0.03


def test_invalid_fee_rate():
    with pytest.raises(ValidationError):
        StrategySpec(**_valid_kwargs(), fee_rate=0.1)  # > 0.05 max


def test_invalid_initial_capital():
    with pytest.raises(ValidationError):
        StrategySpec(**_valid_kwargs(), initial_capital=-1000)


def test_spec_is_immutable():
    spec = StrategySpec(**_valid_kwargs())
    with pytest.raises((TypeError, AttributeError, Exception)):
        spec.symbol = "ETH/USDT"
