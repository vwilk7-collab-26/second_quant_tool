"""Unit tests for the scoring module."""

from __future__ import annotations

from quant_tool.backtest.models import BacktestResult
from quant_tool.scoring.scorer import score_results, top_n


def _make_result(roi: float, mdd: float, trades: int = 10, idx: int = 0) -> BacktestResult:
    r = BacktestResult(
        run_id=f"run-{idx}",
        project_id="proj-001",
        strategy_id="strategy_001",
        symbol="BTC/USDT",
        timeframe="1h",
        start_date="240101",
        end_date="241231",
        initial_capital=10_000.0,
        final_capital=10_000.0 * (1 + roi / 100),
        total_return_pct=roi,
        max_drawdown_pct=mdd,
        total_trades=trades,
    )
    return r


class TestScoreResults:
    def test_single_result_gets_perfect_scores(self):
        results = [_make_result(roi=10.0, mdd=5.0)]
        scored = score_results(results)
        assert len(scored) == 1
        assert scored[0].roi_score == 100.0
        assert scored[0].mdd_score == 100.0
        assert scored[0].final_score == 100.0

    def test_higher_roi_gets_higher_roi_score(self):
        results = [
            _make_result(roi=5.0, mdd=3.0),  # lower ROI
            _make_result(roi=20.0, mdd=3.0),  # higher ROI
        ]
        scored = score_results(results)
        # Index 0 has lower ROI -> lower roi_score
        assert scored[0].roi_score < scored[1].roi_score

    def test_lower_mdd_gets_higher_mdd_score(self):
        results = [
            _make_result(roi=10.0, mdd=10.0),  # higher MDD
            _make_result(roi=10.0, mdd=2.0),  # lower MDD
        ]
        scored = score_results(results)
        # Index 0 has higher MDD -> lower mdd_score
        assert scored[0].mdd_score < scored[1].mdd_score

    def test_scores_are_between_0_and_100(self):
        results = [_make_result(roi=float(i), mdd=float(i)) for i in range(10)]
        scored = score_results(results)
        for s in scored:
            assert 0.0 <= s.roi_score <= 100.0
            assert 0.0 <= s.mdd_score <= 100.0
            assert 0.0 <= s.final_score <= 100.0

    def test_final_score_is_50_50_weighted(self):
        results = [_make_result(roi=10.0, mdd=5.0), _make_result(roi=5.0, mdd=10.0)]
        scored = score_results(results)
        for s in scored:
            assert abs(s.final_score - (s.roi_score * 0.5 + s.mdd_score * 0.5)) < 1e-9

    def test_empty_list_returns_empty(self):
        assert score_results([]) == []


class TestTopN:
    def test_top_n_returns_correct_count(self):
        results = [_make_result(roi=float(i), mdd=1.0) for i in range(10)]
        top = top_n(results, n=5)
        assert len(top) == 5

    def test_top_n_sorted_by_final_score_desc(self):
        results = [_make_result(roi=float(i), mdd=float(10 - i)) for i in range(10)]
        top = top_n(results, n=5)
        scores = [s.final_score for s in top]
        assert scores == sorted(scores, reverse=True)

    def test_top_n_default_is_five(self):
        results = [_make_result(roi=float(i), mdd=1.0) for i in range(20)]
        top = top_n(results)
        assert len(top) == 5

    def test_tiebreak_lower_mdd_wins(self):
        # Same final_score but different MDD
        r_high_mdd = _make_result(roi=10.0, mdd=8.0)
        r_low_mdd = _make_result(roi=10.0, mdd=2.0)
        top = top_n([r_high_mdd, r_low_mdd], n=1)
        assert top[0].result is r_low_mdd

    def test_tiebreak_reproducibility_by_sim_index(self):
        # Identical results: lower sim_index should win
        results = [_make_result(roi=10.0, mdd=5.0, trades=10) for _ in range(3)]
        top = top_n(results, n=1)
        assert top[0].sim_index == 0
