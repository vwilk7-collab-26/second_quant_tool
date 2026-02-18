"""Top-5 strategy scorer.

Scoring formula (per docs/specs/scoring.md):

  N = total number of simulation cases
  step = 100 / N

  roi_score:
    - Highest ROI case  = 100 pts
    - Lowest ROI case   = 0 pts
    - Others: 100 - step * rank  (rank 0 = best ROI)

  mdd_score:
    - Lowest MDD case   = 100 pts
    - Highest MDD case  = 0 pts
    - Others: 100 - step * rank  (rank 0 = lowest MDD)

  final_score = roi_score * 0.5 + mdd_score * 0.5

Tie-breaking (descending priority):
  1. Lower MDD
  2. Higher trade count
  3. Higher ROI
  4. Lower simulation index (for full reproducibility)
"""

from __future__ import annotations

from dataclasses import dataclass

from quant_tool.backtest.models import BacktestResult


@dataclass(frozen=True)
class ScoredResult:
    """A backtest result annotated with its ranking scores."""

    sim_index: int  # Original 0-based index in the input list
    roi_score: float  # 0-100
    mdd_score: float  # 0-100
    final_score: float  # roi_score * 0.5 + mdd_score * 0.5
    result: BacktestResult


def score_results(results: list[BacktestResult]) -> list[ScoredResult]:
    """Compute differential ROI/MDD scores for every simulation case."""
    n = len(results)
    if n == 0:
        return []

    if n == 1:
        return [
            ScoredResult(
                sim_index=0, roi_score=100.0, mdd_score=100.0, final_score=100.0, result=results[0]
            )
        ]

    step = 100.0 / n

    # ROI ranking (higher is better -> rank 0 = best ROI = 100 pts)
    roi_sorted = sorted(range(n), key=lambda i: results[i].total_return_pct, reverse=True)
    roi_score_map: dict[int, float] = {}
    for rank, idx in enumerate(roi_sorted):
        roi_score_map[idx] = 100.0 - step * rank

    # MDD ranking (lower is better -> rank 0 = lowest MDD = 100 pts)
    mdd_sorted = sorted(range(n), key=lambda i: results[i].max_drawdown_pct)
    mdd_score_map: dict[int, float] = {}
    for rank, idx in enumerate(mdd_sorted):
        mdd_score_map[idx] = 100.0 - step * rank

    scored: list[ScoredResult] = []
    for i, r in enumerate(results):
        roi_s = roi_score_map[i]
        mdd_s = mdd_score_map[i]
        final = roi_s * 0.5 + mdd_s * 0.5
        scored.append(
            ScoredResult(sim_index=i, roi_score=roi_s, mdd_score=mdd_s, final_score=final, result=r)
        )

    return scored


def top_n(results: list[BacktestResult], n: int = 5) -> list[ScoredResult]:
    """Return the top-n results by final_score (descending).

    Tie-breaking order:
      1. Lower MDD (ascending)
      2. Higher trade count
      3. Higher ROI
      4. Lower sim_index (reproducibility)
    """
    scored = score_results(results)

    scored.sort(
        key=lambda s: (
            -s.final_score,
            s.result.max_drawdown_pct,
            -s.result.total_trades,
            -s.result.total_return_pct,
            s.sim_index,
        )
    )
    return scored[:n]
