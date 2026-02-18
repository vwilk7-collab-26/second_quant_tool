"""Abstract base class for AI analysis providers."""

from __future__ import annotations

from abc import ABC, abstractmethod

from quant_tool.backtest.models import BacktestResult


class AIProvider(ABC):
    """Generates natural-language analysis of backtest results."""

    @abstractmethod
    def analyse(self, result: BacktestResult, prompt_hint: str = "") -> str:
        """Return a textual analysis of *result*.

        Parameters
        ----------
        result:
            The backtest result to analyse.
        prompt_hint:
            Optional additional instructions for the model.
        """
