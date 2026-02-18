"""Gemini-backed AI analysis provider."""

from __future__ import annotations

import os

import google.generativeai as genai

from quant_tool.ai.provider import AIProvider
from quant_tool.backtest.models import BacktestResult

_DEFAULT_MODEL = "gemini-2.0-flash"

_SYSTEM_PROMPT = """You are a quantitative analyst assistant.
Analyse the provided backtest result and give a concise, actionable report covering:
1. Overall performance assessment
2. Risk-adjusted metrics review
3. Key strengths of the strategy
4. Key weaknesses / risks
5. Recommended next steps
"""


class GeminiProvider(AIProvider):
    """Uses Google Gemini to analyse backtest results.

    Parameters
    ----------
    api_key:
        Gemini API key. Falls back to the ``GEMINI_API_KEY`` environment variable.
    model:
        Gemini model name.
    """

    def __init__(
        self,
        api_key: str | None = None,
        model: str = _DEFAULT_MODEL,
    ) -> None:
        key = api_key or os.environ.get("GEMINI_API_KEY", "")
        if not key:
            raise ValueError("Gemini API key is required. Set GEMINI_API_KEY env var.")
        genai.configure(api_key=key)
        self._model = genai.GenerativeModel(model)

    def analyse(self, result: BacktestResult, prompt_hint: str = "") -> str:
        summary = (
            f"Strategy: {result.strategy_id}\n"
            f"Symbol: {result.symbol} | Timeframe: {result.timeframe}\n"
            f"Period: {result.start_date} – {result.end_date}\n"
            f"Total Return: {result.total_return_pct:.2f}%\n"
            f"Max Drawdown: {result.max_drawdown_pct:.2f}%\n"
            f"Sharpe Ratio: {result.sharpe_ratio:.3f}\n"
            f"Win Rate: {result.win_rate:.1f}%\n"
            f"Profit Factor: {result.profit_factor:.3f}\n"
            f"Total Trades: {result.total_trades}\n"
        )
        user_message = f"{_SYSTEM_PROMPT}\n\nBacktest Summary:\n{summary}"
        if prompt_hint:
            user_message += f"\n\nAdditional context: {prompt_hint}"

        response = self._model.generate_content(user_message)
        return response.text
