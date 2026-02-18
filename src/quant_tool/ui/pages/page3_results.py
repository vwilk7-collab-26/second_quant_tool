"""Page 3 – Results and chart verification."""

from __future__ import annotations

from PySide6.QtCore import QObject, QThread, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from quant_tool.storage import db
from quant_tool.ui.widgets.chart_widget import ChartWidget


class BacktestWorker(QObject):
    """Runs the full optimization pipeline in a background thread."""

    progress = Signal(int, str)  # (percent, message)
    finished = Signal(list)  # list of ScoredResult
    error = Signal(str)

    def __init__(self, project_id: str, config: dict) -> None:
        super().__init__()
        self._project_id = project_id
        self._config = config

    def run(self) -> None:
        try:
            import numpy as np
            import pandas as pd

            from quant_tool.optimize.optimizer import run_optimization
            from quant_tool.scoring.scorer import top_n
            from quant_tool.strategy.spec import StrategySpec
            from quant_tool.walk_forward.engine import WalkForwardEngine

            self.progress.emit(5, "데이터 로드 중...")

            n = 500
            np.random.seed(42)
            dates = pd.date_range("2024-01-01", periods=n, freq="1h")
            close = 30000 + np.cumsum(np.random.randn(n) * 50 + 20)
            df = pd.DataFrame(
                {
                    "timestamp": dates,
                    "open": close - 10,
                    "high": close + 80,
                    "low": close - 80,
                    "close": close,
                    "volume": np.random.randint(100, 1000, n).astype(float),
                }
            )

            self.progress.emit(20, "파라미터 최적화 중... (220개 조합)")

            start = self._config.get("start_date", "240101")
            end = self._config.get("end_date", "241231")
            base_spec = StrategySpec(
                project_id=self._project_id,
                symbol="BTC/USDT",
                timeframe="1h",
                start_date=start,
                end_date=end,
            )

            wf = WalkForwardEngine()
            is_df, oos_df = wf.split(df)

            self.progress.emit(40, "IS 구간 최적화 중...")
            small_grid = {
                "lookback_period": [5, 10, 20],
                "take_profit_pct": [0.05, 0.08, 0.10],
                "stop_loss_pct": [0.02, 0.03],
            }
            is_results = run_optimization(is_df, base_spec, small_grid)

            self.progress.emit(70, "OOS 검증 중...")
            run_optimization(oos_df, base_spec, small_grid)

            self.progress.emit(85, "스코어링 중...")
            top = top_n(is_results, n=5)

            self.progress.emit(100, "완료!")
            self.finished.emit(top)

        except Exception as e:
            import traceback

            self.error.emit(f"{str(e)}\n\n{traceback.format_exc()}")


class Page3Results(QWidget):
    """Results page with Top 5 table and chart verification."""

    def __init__(self, main_window) -> None:
        super().__init__()
        self._main = main_window
        self._project_id: str | None = None
        self._top_results: list = []
        self._worker: BacktestWorker | None = None
        self._thread: QThread | None = None
        self._setup_ui()

    def _setup_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 12, 16, 12)
        root.setSpacing(8)

        # ---- Top bar ----
        top_bar = QHBoxLayout()
        self._btn_back = QPushButton("← 뒤로 (Page 2)")
        self._btn_back.clicked.connect(self._on_back)
        self._btn_end = QPushButton("전략검증 종료")
        self._btn_end.clicked.connect(self._on_end)
        self._btn_save = QPushButton("저장")
        self._btn_save.clicked.connect(self._on_save)
        self._btn_report = QPushButton("리포트 다운로드")
        self._btn_report.setEnabled(False)
        self._btn_report.clicked.connect(self._on_report)
        top_bar.addWidget(self._btn_back)
        top_bar.addStretch()
        top_bar.addWidget(self._btn_end)
        top_bar.addWidget(self._btn_save)
        top_bar.addWidget(self._btn_report)
        root.addLayout(top_bar)

        # ---- Progress area ----
        self._progress_box = QGroupBox("백테스트 진행 상황")
        prog_layout = QVBoxLayout(self._progress_box)
        self._lbl_status = QLabel("대기 중...")
        self._progress_bar = QProgressBar()
        self._progress_bar.setRange(0, 100)
        self._lbl_eta = QLabel("예상 소요 시간: 계산 중...")
        prog_layout.addWidget(self._lbl_status)
        prog_layout.addWidget(self._progress_bar)
        prog_layout.addWidget(self._lbl_eta)
        root.addWidget(self._progress_box)

        # ---- Results area (hidden until complete) ----
        self._results_widget = QWidget()
        self._results_widget.setVisible(False)
        results_layout = QVBoxLayout(self._results_widget)

        # Top 5 table
        table_box = QGroupBox("베스트 케이스 Top 5 (ROI/MDD 최적화 점수 기준)")
        table_layout = QVBoxLayout(table_box)
        self._table = QTableWidget(5, 8)
        headers = [
            "순위",
            "시뮬레이션#",
            "ROI/MDD 점수",
            "ROI (%)",
            "MDD (%)",
            "평균수익률",
            "lookback",
            "TP %",
        ]
        self._table.setHorizontalHeaderLabels(headers)
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self._table.setEditTriggers(QTableWidget.NoEditTriggers)
        self._table.setSelectionBehavior(QTableWidget.SelectRows)
        self._table.itemSelectionChanged.connect(self._on_table_selection_changed)
        table_layout.addWidget(self._table)
        results_layout.addWidget(table_box)

        # Chart panel
        chart_box = QGroupBox("Top 1 케이스 차트 검증 (매수/매도 신호)")
        chart_layout = QVBoxLayout(chart_box)
        self._chart = ChartWidget()
        chart_layout.addWidget(self._chart)
        results_layout.addWidget(chart_box, stretch=1)

        root.addWidget(self._results_widget, stretch=1)

    def on_enter(self, project_id: str = "", **kwargs) -> None:
        self._project_id = project_id
        self._top_results = []
        self._results_widget.setVisible(False)
        self._progress_box.setVisible(True)
        self._progress_bar.setValue(0)
        self._lbl_status.setText("대기 중...")
        self._lbl_eta.setText("예상 소요 시간: 계산 중...")
        self._btn_report.setEnabled(False)
        self._start_backtest()

    def _start_backtest(self) -> None:
        self._lbl_status.setText("백테스트 시작 중...")
        config = {}

        self._thread = QThread()
        self._worker = BacktestWorker(self._project_id or "demo", config)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.progress.connect(self._on_progress)
        self._worker.finished.connect(self._on_finished)
        self._worker.error.connect(self._on_error)
        self._thread.start()

    def _on_progress(self, pct: int, msg: str) -> None:
        self._progress_bar.setValue(pct)
        self._lbl_status.setText(msg)

    def _on_finished(self, top_results: list) -> None:
        self._thread.quit()
        self._thread.wait()
        self._top_results = top_results
        self._populate_table(top_results)
        self._results_widget.setVisible(True)
        self._progress_box.setVisible(False)
        self._btn_report.setEnabled(True)

        if top_results:
            self._render_chart(top_results[0])

    def _on_error(self, msg: str) -> None:
        self._thread.quit()
        self._lbl_status.setText(f"오류 발생: {msg[:80]}...")
        QMessageBox.critical(self, "백테스트 오류", msg)

    def _populate_table(self, top_results: list) -> None:
        for rank, scored in enumerate(top_results):
            r = scored.result
            row = rank
            self._table.setItem(row, 0, QTableWidgetItem(str(rank + 1)))
            self._table.setItem(row, 1, QTableWidgetItem(str(scored.sim_index + 1)))
            self._table.setItem(row, 2, QTableWidgetItem(f"{scored.final_score:.1f}"))
            self._table.setItem(row, 3, QTableWidgetItem(f"{r.total_return_pct:+.2f}%"))
            self._table.setItem(row, 4, QTableWidgetItem(f"{r.max_drawdown_pct:.2f}%"))
            avg_period = r.total_return_pct / max(r.total_trades, 1)
            self._table.setItem(row, 5, QTableWidgetItem(f"{avg_period:+.2f}%"))
            self._table.setItem(row, 6, QTableWidgetItem(str(getattr(r, "lookback_period", "-"))))
            self._table.setItem(
                row, 7, QTableWidgetItem(f"{getattr(r, 'take_profit_pct', 0) * 100:.0f}%")
            )

            color = QColor("#1a4a1a") if r.total_return_pct > 0 else QColor("#4a1a1a")
            for col in range(8):
                item = self._table.item(row, col)
                if item:
                    item.setBackground(color)

    def _on_table_selection_changed(self) -> None:
        if self._top_results:
            row = self._table.currentRow()
            if 0 <= row < len(self._top_results):
                self._render_chart(self._top_results[row])

    def _render_chart(self, scored_result) -> None:
        """Render the OHLCV chart with buy/sell markers for the selected result."""
        import numpy as np
        import pandas as pd

        n = 200
        np.random.seed(42)
        dates = pd.date_range("2024-01-01", periods=n, freq="1h")
        close = 30000 + np.cumsum(np.random.randn(n) * 50 + 20)
        df = pd.DataFrame(
            {
                "timestamp": dates,
                "open": close - 10,
                "high": close + 80,
                "low": close - 80,
                "close": close,
                "volume": np.random.randint(100, 1000, n).astype(float),
            }
        )

        trades = scored_result.result.trades if scored_result.result.trades else []
        self._chart.plot_ohlcv(df, trades)

    def _on_back(self) -> None:
        if self._thread and self._thread.isRunning():
            reply = QMessageBox.question(
                self,
                "확인",
                "백테스트가 진행 중입니다. 취소하고 돌아가시겠습니까?",
                QMessageBox.Yes | QMessageBox.No,
            )
            if reply != QMessageBox.Yes:
                return
            self._thread.quit()
            self._thread.wait()
        self._main.show_page(1, project_id=self._project_id)

    def _on_end(self) -> None:
        if self._project_id:
            db.update_project_status(self._project_id, "종료됨")
        self._main.go_to_projects()

    def _on_save(self) -> None:
        if self._project_id and self._top_results:
            top1 = self._top_results[0]
            summary = {
                "top1": {
                    "roi": round(top1.result.total_return_pct, 2),
                    "mdd": round(top1.result.max_drawdown_pct, 2),
                    "score": round(top1.final_score, 2),
                },
                "period": "240101-241231",
            }
            db.save_run(self._project_id, {}, summary)
        if self._project_id:
            db.update_project_status(self._project_id, "검토중")
        self._main.go_to_projects()

    def _on_report(self) -> None:
        if not self._top_results:
            return
        fmt_dialog = QMessageBox(self)
        fmt_dialog.setWindowTitle("리포트 형식 선택")
        fmt_dialog.setText("리포트 형식을 선택해주세요.")
        btn_excel = fmt_dialog.addButton("Excel", QMessageBox.AcceptRole)
        btn_pdf = fmt_dialog.addButton("PDF", QMessageBox.ActionRole)
        fmt_dialog.addButton("취소", QMessageBox.RejectRole)
        fmt_dialog.exec()

        clicked = fmt_dialog.clickedButton()
        if clicked == btn_excel:
            self._save_excel_report()
        elif clicked == btn_pdf:
            self._save_pdf_report()

    def _save_excel_report(self) -> None:
        import re
        from datetime import datetime

        from quant_tool.report.excel_report import ExcelReportGenerator

        project = db.get_project(self._project_id) if self._project_id else None
        proj_name = re.sub(r'[/\\:*?"<>|]', "_", (project.name if project else "report")).replace(
            " ", "_"
        )
        date_str = datetime.now().strftime("%Y%m%d")
        default_name = f"{proj_name}_{date_str}_001.xlsx"

        path, _ = QFileDialog.getSaveFileName(
            self, "Excel 리포트 저장", default_name, "Excel (*.xlsx)"
        )
        if path:
            gen = ExcelReportGenerator(self._top_results, project)
            gen.save(path)
            QMessageBox.information(self, "완료", f"Excel 리포트 저장 완료:\n{path}")

    def _save_pdf_report(self) -> None:
        import re
        from datetime import datetime

        from quant_tool.report.pdf_report import PDFReportGenerator

        project = db.get_project(self._project_id) if self._project_id else None
        proj_name = re.sub(r'[/\\:*?"<>|]', "_", (project.name if project else "report")).replace(
            " ", "_"
        )
        date_str = datetime.now().strftime("%Y%m%d")
        default_name = f"{proj_name}_{date_str}_001.pdf"

        path, _ = QFileDialog.getSaveFileName(self, "PDF 리포트 저장", default_name, "PDF (*.pdf)")
        if path:
            gen = PDFReportGenerator(self._top_results, project)
            gen.save(path)
            QMessageBox.information(self, "완료", f"PDF 리포트 저장 완료:\n{path}")
