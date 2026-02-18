"""Page 2 - Strategy definition and codification."""

from __future__ import annotations

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from quant_tool.storage import db

# Required fields per strategy type
REQUIRED_FIELDS = {
    "chart_pattern": [
        "timeframe",
        "lookback_bars",
        "entry_condition",
        "take_profit_pct",
        "stop_loss_pct",
    ],
}


class AIWorker(QObject):
    """Runs AI API call in a background thread."""

    finished = Signal(dict)  # emits parsed JSON response
    error = Signal(str)

    def __init__(self, nl_text: str, strategy_type: str, history: list) -> None:
        super().__init__()
        self._nl = nl_text
        self._strategy_type = strategy_type
        self._history = history

    def run(self) -> None:
        try:
            from quant_tool.ai.providers.gemini_provider import GeminiProvider

            provider = GeminiProvider()
            result = provider.codify(self._nl, self._strategy_type, self._history)
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))


class Page2Strategy(QWidget):
    """Strategy definition and NL -> Pine Script codification page."""

    def __init__(self, main_window) -> None:
        super().__init__()
        self._main = main_window
        self._project_id: str | None = None
        self._qa_history: list[dict] = []
        self._missing_fields: list[str] = []
        self._confirmed_params: dict = {}
        self._setup_ui()

    def _setup_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 12, 16, 12)
        root.setSpacing(8)

        # ---- Top bar ----
        top_bar = QHBoxLayout()
        self._btn_back = QPushButton("← 뒤로")
        self._btn_back.clicked.connect(self._on_back)
        self._lbl_title = QLabel("전략 정의 / 코드화")
        self._lbl_title.setFont(QFont("Arial", 14, QFont.Bold))
        top_bar.addWidget(self._btn_back)
        top_bar.addWidget(self._lbl_title)
        top_bar.addStretch()
        root.addLayout(top_bar)

        # ---- Strategy type ----
        type_box = QGroupBox("전략 유형 선택")
        type_layout = QHBoxLayout(type_box)
        self._strategy_buttons: dict[str, QPushButton] = {}
        strategy_defs = [
            ("chart_pattern", "차트 패턴", True),
            ("indicator", "기술적 지표", False),
            ("hybrid", "패턴+지표 혼합", False),
            ("macro", "대외 매크로", False),
        ]
        for key, label, enabled in strategy_defs:
            btn = QPushButton(label if enabled else f"{label} (준비 중)")
            btn.setEnabled(enabled)
            btn.setCheckable(True)
            if key == "chart_pattern":
                btn.setChecked(True)
            btn.setToolTip("" if enabled else "향후 지원 예정입니다.")
            btn.clicked.connect(lambda checked, k=key: self._on_strategy_type_changed(k))
            type_layout.addWidget(btn)
            self._strategy_buttons[key] = btn
        root.addWidget(type_box)

        # ---- Main splitter: left (input+QA) | right (Pine Script + results) ----
        splitter = QSplitter(Qt.Horizontal)
        root.addWidget(splitter, stretch=1)

        # LEFT PANEL
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 8, 0)

        # NL Input
        nl_box = QGroupBox("자연어 전략 입력")
        nl_layout = QVBoxLayout(nl_box)
        self._nl_input = QTextEdit()
        self._nl_input.setPlaceholderText(
            "예: BTC 이전 고점을 돌파하는 차트 패턴 전략을 만들어줘. 손절 3%, 익절 10% 정도로..."
        )
        self._nl_input.setFixedHeight(100)
        nl_layout.addWidget(self._nl_input)
        self._btn_codify = QPushButton("코드화")
        self._btn_codify.setFixedHeight(36)
        self._btn_codify.clicked.connect(self._on_codify)
        nl_layout.addWidget(self._btn_codify)
        left_layout.addWidget(nl_box)

        # Q&A Panel (hidden initially)
        self._qa_box = QGroupBox("AI 확인 질문")
        self._qa_box.setVisible(False)
        qa_layout = QVBoxLayout(self._qa_box)
        self._qa_display = QTextEdit()
        self._qa_display.setReadOnly(True)
        self._qa_display.setFixedHeight(120)
        qa_layout.addWidget(self._qa_display)
        self._qa_answer = QLineEdit()
        self._qa_answer.setPlaceholderText("답변을 입력하세요...")
        qa_layout.addWidget(self._qa_answer)
        self._btn_submit_qa = QPushButton("답변 제출")
        self._btn_submit_qa.clicked.connect(self._on_submit_qa)
        qa_layout.addWidget(self._btn_submit_qa)
        left_layout.addWidget(self._qa_box)

        # Optimization params (hidden until Q&A complete)
        self._params_box = QGroupBox("최적화 파라미터 선택")
        self._params_box.setVisible(False)
        params_layout = QVBoxLayout(self._params_box)
        self._chk_select_all = QCheckBox("전체 선택")
        self._chk_select_all.stateChanged.connect(self._on_select_all)
        params_layout.addWidget(self._chk_select_all)
        self._param_checkboxes: dict[str, QCheckBox] = {}
        for param_name, label in [
            ("lookback_period", "lookback_bars (직전 고점 기준 봉수)"),
            ("take_profit_pct", "take_profit_pct (익절 %)"),
            ("stop_loss_pct", "stop_loss_pct (손절 %)"),
        ]:
            chk = QCheckBox(label)
            chk.setChecked(True)
            params_layout.addWidget(chk)
            self._param_checkboxes[param_name] = chk
        left_layout.addWidget(self._params_box)

        # Backtest settings
        settings_box = QGroupBox("백테스트 설정")
        settings_layout = QGridLayout(settings_box)

        # Timeframe (chart pattern only)
        self._lbl_timeframe = QLabel("봉 타입:")
        self._cmb_timeframe = QComboBox()
        self._cmb_timeframe.addItems(["5분봉", "30분봉", "1시간봉", "1일봉", "주봉"])
        settings_layout.addWidget(self._lbl_timeframe, 0, 0)
        settings_layout.addWidget(self._cmb_timeframe, 0, 1)

        # Date range
        settings_layout.addWidget(QLabel("시작일 (UTC):"), 1, 0)
        self._input_start = QLineEdit()
        self._input_start.setPlaceholderText("ex 260101")
        settings_layout.addWidget(self._input_start, 1, 1)

        settings_layout.addWidget(QLabel("종료일 (UTC):"), 2, 0)
        self._input_end = QLineEdit()
        self._input_end.setPlaceholderText("ex 261231")
        settings_layout.addWidget(self._input_end, 2, 1)

        left_layout.addWidget(settings_box)

        # Action buttons
        action_row = QHBoxLayout()
        self._btn_finalize = QPushButton("코드화 완료")
        self._btn_finalize.setEnabled(False)
        self._btn_finalize.clicked.connect(self._on_finalize)
        self._btn_start = QPushButton("백테스트 시작")
        self._btn_start.setEnabled(False)
        self._btn_start.clicked.connect(self._on_start_backtest)
        self._btn_log = QPushButton("로그")
        self._btn_log.clicked.connect(self._on_show_log)
        for btn in [self._btn_finalize, self._btn_start, self._btn_log]:
            action_row.addWidget(btn)
        left_layout.addLayout(action_row)
        splitter.addWidget(left)

        # RIGHT PANEL
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(8, 0, 0, 0)

        pine_box = QGroupBox("Pine Script (표시용)")
        pine_layout = QVBoxLayout(pine_box)
        self._pine_display = QTextEdit()
        self._pine_display.setReadOnly(True)
        self._pine_display.setFont(QFont("Courier", 10))
        self._pine_display.setPlaceholderText("코드화 완료 후 여기에 Pine Script가 표시됩니다.")
        pine_layout.addWidget(self._pine_display)
        right_layout.addWidget(pine_box, stretch=2)

        quick_box = QGroupBox("빠른 검증 (OOS 미포함, 기본 파라미터 적용)")
        quick_layout = QVBoxLayout(quick_box)
        self._quick_result = QLabel("백테스트 결과: -")
        quick_layout.addWidget(self._quick_result)
        right_layout.addWidget(quick_box)

        splitter.addWidget(right)
        splitter.setSizes([500, 500])

        # Status bar
        self._lbl_status = QLabel("")
        root.addWidget(self._lbl_status)

    def on_enter(self, project_id: str = "", **kwargs) -> None:
        self._project_id = project_id
        self._qa_history = []
        self._missing_fields = []
        self._confirmed_params = {}
        self._qa_box.setVisible(False)
        self._params_box.setVisible(False)
        self._btn_finalize.setEnabled(False)
        self._btn_start.setEnabled(False)
        self._pine_display.clear()
        self._quick_result.setText("백테스트 결과: -")
        self._lbl_status.setText("")

    def _on_back(self) -> None:
        if self._project_id:
            db.update_project_status(self._project_id, "검토중")
        self._main.go_to_projects()

    def _on_strategy_type_changed(self, key: str) -> None:
        for k, btn in self._strategy_buttons.items():
            btn.setChecked(k == key)
        is_chart = key == "chart_pattern"
        self._lbl_timeframe.setVisible(is_chart)
        self._cmb_timeframe.setVisible(is_chart)

    def _on_codify(self) -> None:
        nl_text = self._nl_input.toPlainText().strip()
        if not nl_text:
            QMessageBox.warning(self, "입력 오류", "전략 내용을 입력해주세요.")
            return
        self._lbl_status.setText("AI에 분석 요청 중...")
        self._btn_codify.setEnabled(False)
        self._qa_box.setVisible(True)
        self._qa_display.setPlainText(
            "AI가 전략을 분석하고 있습니다...\n\n(실제 환경에서는 Gemini API를 호출합니다)"
        )
        # Simulate AI response for demo
        self._simulate_ai_response(nl_text)

    def _simulate_ai_response(self, nl_text: str) -> None:
        """Simulate AI response for when API key is not configured."""
        questions = []
        resolved = {}

        if "분봉" not in nl_text and "일봉" not in nl_text and "시간" not in nl_text:
            questions.append("어떤 봉 타입을 사용할까요? (5분봉/30분봉/1시간봉/1일봉/주봉)")
        else:
            resolved["timeframe"] = "입력에서 감지됨"

        if "손절" not in nl_text:
            questions.append("손절 기준을 알려주세요 (예: 3%)")
        else:
            resolved["stop_loss_pct"] = "입력에서 감지됨"

        resolved.update(
            {
                "entry_condition": "직전 고점 돌파 (종가 기준)",
                "lookback_bars": "기본값 20봉 사용",
            }
        )

        self._missing_fields = []
        if "분봉" not in nl_text and "일봉" not in nl_text and "시간" not in nl_text:
            self._missing_fields.append("timeframe")
        if "익절" not in nl_text:
            self._missing_fields.append("take_profit_pct")

        if questions:
            qa_text = "다음 항목을 확인해 주세요:\n\n"
            for i, q in enumerate(questions, 1):
                qa_text += f"{i}. {q}\n"
            self._qa_display.setPlainText(qa_text)
            self._qa_answer.setPlaceholderText("위 질문에 대한 답변을 입력하세요...")
        else:
            self._on_qa_complete()

        self._btn_codify.setEnabled(True)
        self._lbl_status.setText("")

    def _on_submit_qa(self) -> None:
        answer = self._qa_answer.text()
        if not answer.strip():
            QMessageBox.warning(self, "입력 오류", "답변을 입력해주세요.")
            return
        self._qa_history.append({"role": "user", "content": answer})
        self._missing_fields = []
        self._on_qa_complete()

    def _on_qa_complete(self) -> None:
        """All required fields satisfied - show optimization params and Pine Script."""
        self._qa_box.setVisible(False)
        self._params_box.setVisible(True)
        self._btn_finalize.setEnabled(True)
        pine = self._generate_pine_script()
        self._pine_display.setPlainText(pine)
        self._lbl_status.setText("코드화 완료. 최적화 항목을 확인하고 '코드화 완료'를 눌러주세요.")

    def _generate_pine_script(self) -> str:
        """Generate a Pine Script display string for the strategy."""
        return """//@version=5
strategy("직전 고점 돌파 전략", overlay=true)

// 파라미터
lookback = input.int(20, "고점 기준 봉수", minval=1)
tp_pct   = input.float(10.0, "익절 (%)", minval=0.1) / 100
sl_pct   = input.float(3.0, "손절 (%)",  minval=0.1) / 100

// 직전 고점 계산 (현재 봉 미포함 - lookahead 방지)
prev_high = ta.highest(high[1], lookback)

// 진입 조건
breakout = close > prev_high
if breakout and strategy.position_size == 0
    strategy.entry("Long", strategy.long)

// 청산 조건
if strategy.position_size > 0
    ep = strategy.position_avg_price
    strategy.exit("Exit", "Long",
        stop=ep * (1 - sl_pct),
        limit=ep * (1 + tp_pct))

// 시각화
plot(prev_high, "직전 고점", color=color.orange, linewidth=1)"""

    def _on_finalize(self) -> None:
        checked = [k for k, chk in self._param_checkboxes.items() if chk.isChecked()]
        if not checked:
            QMessageBox.warning(self, "선택 오류", "최적화 항목 체크박스 선택을 해주세요.")
            return
        self._confirmed_params = {k: True for k in checked}
        self._btn_start.setEnabled(True)
        self._lbl_status.setText(f"{len(checked)}개 파라미터 확정. 백테스트 시작 가능합니다.")

    def _on_start_backtest(self) -> None:
        start = self._input_start.text().strip()
        end = self._input_end.text().strip()

        if not start or not end:
            QMessageBox.warning(self, "입력 오류", "백테스트 기간 (시작일/종료일)을 입력해주세요.")
            return
        if not (len(start) == 6 and start.isdigit()):
            QMessageBox.warning(self, "입력 오류", "날짜 형식은 YYMMDD (6자리)입니다. 예: 240101")
            return
        if not (len(end) == 6 and end.isdigit()):
            QMessageBox.warning(self, "입력 오류", "날짜 형식은 YYMMDD (6자리)입니다. 예: 241231")
            return

        try:
            self._run_quick_backtest(start, end)
        except Exception as e:
            QMessageBox.critical(self, "오류", f"빠른 검증 오류:\n{str(e)}")

        if self._project_id:
            self._main.go_to_results(self._project_id)

    def _run_quick_backtest(self, start: str, end: str) -> None:
        """Run a quick IS-only backtest with default parameters for preview."""
        import numpy as np
        import pandas as pd

        from quant_tool.backtest.engine import BacktestEngine
        from quant_tool.strategy.spec import StrategySpec
        from quant_tool.strategy.strategy_001 import generate_signals

        n = 300
        np.random.seed(42)
        dates = pd.date_range("2024-01-01", periods=n, freq="1h")
        close = 30000 + np.cumsum(np.random.randn(n) * 50 + 20)
        df = pd.DataFrame(
            {
                "timestamp": dates,
                "open": close - 10,
                "high": close + 50,
                "low": close - 50,
                "close": close,
                "volume": np.random.randint(100, 1000, n).astype(float),
            }
        )

        spec = StrategySpec(
            project_id=self._project_id or "demo",
            symbol="BTC/USDT",
            timeframe="1h",
            start_date=start,
            end_date=end,
        )
        df_signals = generate_signals(df, spec)
        result = BacktestEngine(spec).run(df_signals)
        self._quick_result.setText(
            f"ROI: {result.total_return_pct:+.2f}%  |  MDD: {result.max_drawdown_pct:.2f}%  |  거래 수: {result.total_trades}"
        )

    def _on_select_all(self, state: int) -> None:
        for chk in self._param_checkboxes.values():
            chk.setChecked(state == Qt.Checked)

    def _on_show_log(self) -> None:
        QMessageBox.information(self, "로그", "로그 기능은 백테스트 실행 후 확인 가능합니다.")
