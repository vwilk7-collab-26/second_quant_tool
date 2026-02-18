"""Main application window."""

from __future__ import annotations

from PySide6.QtWidgets import QMainWindow, QStackedWidget

from quant_tool.storage.db import init_db


class MainWindow(QMainWindow):
    """Three-page application: Projects -> Strategy -> Results."""

    PAGE_PROJECTS = 0
    PAGE_STRATEGY = 1
    PAGE_RESULTS = 2

    def __init__(self) -> None:
        super().__init__()
        init_db()
        self.setWindowTitle("퀀트 전략 백테스팅 툴")
        self.resize(1280, 800)

        self._stack = QStackedWidget()
        self.setCentralWidget(self._stack)

        # Lazy imports to avoid circular dependencies
        from quant_tool.ui.pages.page1_projects import Page1Projects
        from quant_tool.ui.pages.page2_strategy import Page2Strategy
        from quant_tool.ui.pages.page3_results import Page3Results

        self._page1 = Page1Projects(self)
        self._page2 = Page2Strategy(self)
        self._page3 = Page3Results(self)

        self._stack.addWidget(self._page1)  # index 0
        self._stack.addWidget(self._page2)  # index 1
        self._stack.addWidget(self._page3)  # index 2

        self._stack.setCurrentIndex(self.PAGE_PROJECTS)

    def show_page(self, index: int, **kwargs) -> None:
        """Navigate to a page, passing optional context kwargs."""
        page = self._stack.widget(index)
        if hasattr(page, "on_enter"):
            page.on_enter(**kwargs)
        self._stack.setCurrentIndex(index)

    def go_to_projects(self) -> None:
        self.show_page(self.PAGE_PROJECTS)

    def go_to_strategy(self, project_id: str) -> None:
        self.show_page(self.PAGE_STRATEGY, project_id=project_id)

    def go_to_results(self, project_id: str) -> None:
        self.show_page(self.PAGE_RESULTS, project_id=project_id)


def main() -> None:
    """Entry point for quant-tool console script."""
    import platform
    import sys

    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication

    app = QApplication(sys.argv)
    app.setApplicationName("퀀트 전략 백테스팅 툴")
    app.setApplicationVersion("0.1.0")

    window = MainWindow()
    window.show()

    # macOS: 창을 확실하게 앞으로 가져오기
    if platform.system() == "Darwin":
        try:
            from AppKit import NSApp  # type: ignore[import]
            NSApp.activateIgnoringOtherApps_(True)
        except Exception:
            pass
        # Qt 이벤트 루프 시작 후 한 번 더 강제 포커스
        QTimer.singleShot(100, window.raise_)
        QTimer.singleShot(150, window.activateWindow)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
