"""PDF report generator using fpdf2.

Provides both a function-based API (generate_pdf_report) and a
class-based API (PDFReportGenerator) used by the UI layer.
"""

from __future__ import annotations

from pathlib import Path

from fpdf import FPDF

from quant_tool.backtest.models import BacktestResult


class _ReportPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 14)
        self.cell(0, 10, "Quant Strategy Backtest Report", align="C", new_x="LMARGIN", new_y="NEXT")
        self.ln(2)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")


def generate_pdf_report(result: BacktestResult, output_path: str | Path) -> Path:
    """Write a PDF summarising *result* and return the file path."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    pdf = _ReportPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    # --- Section: Run Info ---
    _section_title(pdf, "Run Information")
    _kv_row(pdf, "Run ID", result.run_id)
    _kv_row(pdf, "Project ID", result.project_id)
    _kv_row(pdf, "Strategy", result.strategy_id)
    _kv_row(pdf, "Symbol", result.symbol)
    _kv_row(pdf, "Timeframe", result.timeframe)
    _kv_row(pdf, "Period", f"{result.start_date} - {result.end_date}")
    pdf.ln(4)

    # --- Section: Performance ---
    _section_title(pdf, "Performance Metrics")
    _kv_row(pdf, "Initial Capital", f"${result.initial_capital:,.2f}")
    _kv_row(pdf, "Final Capital", f"${result.final_capital:,.2f}")
    _kv_row(pdf, "Total Return", f"{result.total_return_pct:.2f}%")
    _kv_row(pdf, "Max Drawdown", f"{result.max_drawdown_pct:.2f}%")
    _kv_row(pdf, "Sharpe Ratio", f"{result.sharpe_ratio:.3f}")
    _kv_row(pdf, "Win Rate", f"{result.win_rate:.1f}%")
    _kv_row(pdf, "Profit Factor", f"{result.profit_factor:.3f}")
    _kv_row(pdf, "Total Trades", str(result.total_trades))
    pdf.ln(4)

    # --- Section: Trade Log ---
    if result.trades:
        _section_title(pdf, "Trade Log (first 50)")
        pdf.set_font("Helvetica", size=7)
        headers = ["Entry", "Exit", "Side", "Entry $", "Exit $", "PnL", "Reason"]
        col_widths = [32, 32, 14, 22, 22, 22, 28]
        for h, w in zip(headers, col_widths, strict=True):
            pdf.cell(w, 6, h, border=1, align="C")
        pdf.ln()
        for trade in result.trades[:50]:
            row = [
                str(trade.entry_time)[:16],
                str(trade.exit_time)[:16],
                trade.side,
                f"{trade.entry_price:.4f}",
                f"{trade.exit_price:.4f}",
                f"{trade.pnl:.2f}",
                trade.exit_reason,
            ]
            for val, w in zip(row, col_widths, strict=True):
                pdf.cell(w, 5, str(val), border=1)
            pdf.ln()

    pdf.output(str(output_path))
    return output_path


def _section_title(pdf: FPDF, title: str) -> None:
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_fill_color(31, 78, 121)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(0, 8, title, fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    pdf.ln(1)


def _kv_row(pdf: FPDF, key: str, value: str) -> None:
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(60, 7, key + ":")
    pdf.set_font("Helvetica", size=10)
    pdf.cell(0, 7, value, new_x="LMARGIN", new_y="NEXT")


class PDFReportGenerator:
    """Class-based API for generating PDF reports from Top-N scored results.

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
        """Generate and save the PDF report.

        Returns the saved file path.
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        pdf = _ReportPDF()
        pdf.add_page()
        pdf.set_auto_page_break(auto=True, margin=15)

        # --- Section: Project Info ---
        _section_title(pdf, "Project Information")
        if self._project:
            _kv_row(pdf, "Project Name", self._project.name)
            _kv_row(pdf, "Status", self._project.status)
            _kv_row(pdf, "Strategy Type", getattr(self._project, "strategy_type", "-"))
            _kv_row(pdf, "Created At", getattr(self._project, "created_at", "-")[:19])
        else:
            _kv_row(pdf, "Project Name", "N/A")
        pdf.ln(4)

        # --- Section: Top Results ---
        _section_title(pdf, f"Top {len(self._top_results)} Results")
        pdf.set_font("Helvetica", size=8)

        headers = ["Rank", "Score", "ROI (%)", "MDD (%)", "Trades", "Win Rate", "Sharpe"]
        col_widths = [15, 25, 25, 25, 20, 25, 25]
        for h, w in zip(headers, col_widths, strict=True):
            pdf.cell(w, 7, h, border=1, align="C")
        pdf.ln()

        for rank, scored in enumerate(self._top_results, start=1):
            r = scored.result
            row_vals = [
                str(rank),
                f"{scored.final_score:.1f}",
                f"{r.total_return_pct:+.2f}%",
                f"{r.max_drawdown_pct:.2f}%",
                str(r.total_trades),
                f"{r.win_rate:.1f}%",
                f"{r.sharpe_ratio:.3f}",
            ]
            for val, w in zip(row_vals, col_widths, strict=True):
                pdf.cell(w, 6, val, border=1, align="C")
            pdf.ln()

        pdf.ln(4)

        # --- Section: Top1 Trade Log ---
        if self._top_results:
            top1_result = self._top_results[0].result
            if top1_result.trades:
                _section_title(pdf, "Top 1 Trade Log (first 30)")
                pdf.set_font("Helvetica", size=7)
                t_headers = ["Entry", "Exit", "Side", "Entry $", "Exit $", "PnL", "Reason"]
                t_widths = [30, 30, 12, 22, 22, 20, 24]
                for h, w in zip(t_headers, t_widths, strict=True):
                    pdf.cell(w, 6, h, border=1, align="C")
                pdf.ln()
                for trade in top1_result.trades[:30]:
                    row = [
                        str(trade.entry_time)[:16],
                        str(trade.exit_time)[:16],
                        trade.side,
                        f"{trade.entry_price:.2f}",
                        f"{trade.exit_price:.2f}",
                        f"{trade.pnl:.2f}",
                        trade.exit_reason,
                    ]
                    for val, w in zip(row, t_widths, strict=True):
                        pdf.cell(w, 5, str(val), border=1)
                    pdf.ln()

        pdf.output(str(output_path))
        return output_path
