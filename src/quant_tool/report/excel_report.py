"""Excel report generator using openpyxl.

Provides both a function-based API (generate_excel_report) and a
class-based API (ExcelReportGenerator) used by the UI layer.
"""

from __future__ import annotations

from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from quant_tool.backtest.models import BacktestResult

_HEADER_FILL = PatternFill("solid", fgColor="1F4E79")
_HEADER_FONT = Font(color="FFFFFF", bold=True)


def generate_excel_report(result: BacktestResult, output_path: str | Path) -> Path:
    """Write an Excel workbook summarising *result* and return the file path.

    Sheets
    ------
    Summary  – key metrics table
    Trades   – individual trade log
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    wb = openpyxl.Workbook()
    _write_summary_sheet(wb.active, result)
    trades_ws = wb.create_sheet("Trades")
    _write_trades_sheet(trades_ws, result)

    wb.save(output_path)
    return output_path


def _write_summary_sheet(ws, result: BacktestResult) -> None:
    ws.title = "Summary"
    metrics = [
        ("Run ID", result.run_id),
        ("Project ID", result.project_id),
        ("Strategy", result.strategy_id),
        ("Symbol", result.symbol),
        ("Timeframe", result.timeframe),
        ("Start Date", result.start_date),
        ("End Date", result.end_date),
        ("Initial Capital", result.initial_capital),
        ("Final Capital", f"{result.final_capital:.2f}"),
        ("Total Return %", f"{result.total_return_pct:.2f}"),
        ("Max Drawdown %", f"{result.max_drawdown_pct:.2f}"),
        ("Sharpe Ratio", f"{result.sharpe_ratio:.3f}"),
        ("Win Rate %", f"{result.win_rate:.1f}"),
        ("Profit Factor", f"{result.profit_factor:.3f}"),
        ("Total Trades", result.total_trades),
    ]
    headers = ["Metric", "Value"]
    for col_idx, h in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx, value=h)
        cell.font = _HEADER_FONT
        cell.fill = _HEADER_FILL
        cell.alignment = Alignment(horizontal="center")

    for row_idx, (metric, value) in enumerate(metrics, start=2):
        ws.cell(row=row_idx, column=1, value=metric)
        ws.cell(row=row_idx, column=2, value=value)

    ws.column_dimensions["A"].width = 25
    ws.column_dimensions["B"].width = 30


def _write_trades_sheet(ws, result: BacktestResult) -> None:
    headers = [
        "Entry Time",
        "Exit Time",
        "Symbol",
        "Side",
        "Entry Price",
        "Exit Price",
        "Quantity",
        "PnL",
        "PnL %",
        "Exit Reason",
    ]
    for col_idx, h in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx, value=h)
        cell.font = _HEADER_FONT
        cell.fill = _HEADER_FILL
        cell.alignment = Alignment(horizontal="center")

    for row_idx, trade in enumerate(result.trades, start=2):
        ws.cell(row=row_idx, column=1, value=str(trade.entry_time))
        ws.cell(row=row_idx, column=2, value=str(trade.exit_time))
        ws.cell(row=row_idx, column=3, value=trade.symbol)
        ws.cell(row=row_idx, column=4, value=trade.side)
        ws.cell(row=row_idx, column=5, value=trade.entry_price)
        ws.cell(row=row_idx, column=6, value=trade.exit_price)
        ws.cell(row=row_idx, column=7, value=round(trade.quantity, 6))
        ws.cell(row=row_idx, column=8, value=round(trade.pnl, 4))
        ws.cell(row=row_idx, column=9, value=round(trade.pnl_pct * 100, 4))
        ws.cell(row=row_idx, column=10, value=trade.exit_reason)

    for col_idx in range(1, len(headers) + 1):
        ws.column_dimensions[get_column_letter(col_idx)].width = 18


class ExcelReportGenerator:
    """Class-based API for generating Excel reports from Top-N scored results.

    Used by the UI layer (page3_results.py) to generate reports with
    project metadata and multiple scored results.
    """

    def __init__(self, top_results: list, project=None) -> None:
        """
        Parameters
        ----------
        top_results:
            List of ScoredResult objects from the scorer module.
        project:
            Optional Project dataclass instance for metadata.
        """
        self._top_results = top_results
        self._project = project

    def save(self, output_path: str | Path) -> Path:
        """Generate and save the Excel report.

        Returns the saved file path.
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        wb = openpyxl.Workbook()

        # --- Sheet 1: Project Info ---
        ws_info = wb.active
        ws_info.title = "프로젝트 정보"
        self._write_project_info(ws_info)

        # --- Sheet 2: Top Results ---
        ws_results = wb.create_sheet("Top 결과")
        self._write_top_results(ws_results)

        # --- Sheet 3: Trade Log for Top1 ---
        if self._top_results:
            ws_trades = wb.create_sheet("Top1 거래내역")
            _write_trades_sheet(ws_trades, self._top_results[0].result)

        wb.save(output_path)
        return output_path

    def _write_project_info(self, ws) -> None:
        ws.cell(row=1, column=1, value="항목").font = _HEADER_FONT
        ws.cell(row=1, column=1).fill = _HEADER_FILL
        ws.cell(row=1, column=2, value="값").font = _HEADER_FONT
        ws.cell(row=1, column=2).fill = _HEADER_FILL

        if self._project:
            rows = [
                ("프로젝트명", self._project.name),
                ("상태", self._project.status),
                ("전략유형", getattr(self._project, "strategy_type", "-")),
                ("생성일", getattr(self._project, "created_at", "-")),
            ]
        else:
            rows = [("프로젝트명", "N/A")]

        for i, (k, v) in enumerate(rows, start=2):
            ws.cell(row=i, column=1, value=k)
            ws.cell(row=i, column=2, value=str(v))

        ws.column_dimensions["A"].width = 20
        ws.column_dimensions["B"].width = 35

    def _write_top_results(self, ws) -> None:
        headers = [
            "순위",
            "ROI/MDD 점수",
            "ROI (%)",
            "MDD (%)",
            "총 거래수",
            "Win Rate (%)",
            "Sharpe",
        ]
        for col_idx, h in enumerate(headers, start=1):
            cell = ws.cell(row=1, column=col_idx, value=h)
            cell.font = _HEADER_FONT
            cell.fill = _HEADER_FILL
            cell.alignment = Alignment(horizontal="center")

        for rank, scored in enumerate(self._top_results, start=1):
            r = scored.result
            ws.cell(row=rank + 1, column=1, value=rank)
            ws.cell(row=rank + 1, column=2, value=round(scored.final_score, 2))
            ws.cell(row=rank + 1, column=3, value=round(r.total_return_pct, 2))
            ws.cell(row=rank + 1, column=4, value=round(r.max_drawdown_pct, 2))
            ws.cell(row=rank + 1, column=5, value=r.total_trades)
            ws.cell(row=rank + 1, column=6, value=round(r.win_rate, 1))
            ws.cell(row=rank + 1, column=7, value=round(r.sharpe_ratio, 3))

        for col_idx in range(1, len(headers) + 1):
            ws.column_dimensions[get_column_letter(col_idx)].width = 18
