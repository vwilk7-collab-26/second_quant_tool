"""Page 1 – Project management."""

from __future__ import annotations

import json
from datetime import datetime

import openpyxl
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from quant_tool.storage import db
from quant_tool.storage.models import Project


class ProjectListItem(QListWidgetItem):
    """A list item that holds a Project reference."""

    def __init__(self, project: Project) -> None:
        status_badge = "● 검토중" if project.status == "검토중" else "○ 종료됨"
        date_str = project.created_at[:10]
        text = f"[{status_badge}]  {project.name}  ({date_str})"
        super().__init__(text)
        self.project = project
        self.setCheckState(Qt.Unchecked)


class Page1Projects(QWidget):
    """Project list and management page."""

    def __init__(self, main_window) -> None:
        super().__init__()
        self._main = main_window
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        # Title
        title = QLabel("퀀트 전략 백테스팅 툴")
        title.setFont(QFont("Arial", 20, QFont.Bold))
        layout.addWidget(title)

        subtitle = QLabel("프로젝트를 선택하거나 새로 만드세요.")
        layout.addWidget(subtitle)

        # Project list
        self._list = QListWidget()
        self._list.setSelectionMode(QListWidget.NoSelection)
        self._list.itemDoubleClicked.connect(self._on_double_click)
        layout.addWidget(self._list)

        # Action buttons
        btn_row = QHBoxLayout()
        self._btn_new = QPushButton("+ 새 프로젝트")
        self._btn_delete = QPushButton("선택 삭제")
        self._btn_compare = QPushButton("비교 리포트 다운로드")
        self._btn_open = QPushButton("프로젝트 열기")

        for btn in [self._btn_new, self._btn_delete, self._btn_compare, self._btn_open]:
            btn_row.addWidget(btn)
        layout.addLayout(btn_row)

        self._btn_new.clicked.connect(self._on_new_project)
        self._btn_delete.clicked.connect(self._on_delete)
        self._btn_compare.clicked.connect(self._on_compare)
        self._btn_open.clicked.connect(self._on_open_project)

    def on_enter(self, **kwargs) -> None:
        """Called when navigating to this page."""
        self._refresh_list()

    def showEvent(self, event) -> None:
        """Refresh list when page is shown for the first time."""
        super().showEvent(event)
        self._refresh_list()

    def _refresh_list(self) -> None:
        self._list.clear()
        for project in db.list_projects():
            item = ProjectListItem(project)
            self._list.addItem(item)

    def _checked_projects(self) -> list[Project]:
        return [
            self._list.item(i).project
            for i in range(self._list.count())
            if self._list.item(i).checkState() == Qt.Checked
        ]

    def _on_double_click(self, item: QListWidgetItem) -> None:
        if isinstance(item, ProjectListItem):
            self._main.go_to_strategy(item.project.project_id)

    def _on_open_project(self) -> None:
        selected = self._checked_projects()
        if len(selected) == 1:
            self._main.go_to_strategy(selected[0].project_id)
        elif len(selected) == 0:
            QMessageBox.information(self, "알림", "프로젝트를 선택해주세요.")
        else:
            QMessageBox.warning(self, "알림", "프로젝트를 하나만 선택해주세요.")

    def _on_new_project(self) -> None:
        name, ok = QInputDialog.getText(self, "새 프로젝트", "프로젝트 이름을 입력하세요:")
        if ok and name.strip():
            db.create_project(name.strip())
            self._refresh_list()

    def _on_delete(self) -> None:
        selected = self._checked_projects()
        if not selected:
            QMessageBox.information(self, "알림", "삭제할 프로젝트를 선택해주세요.")
            return
        names = "\n".join(f"- {p.name}" for p in selected)
        reply = QMessageBox.question(
            self,
            "삭제 확인",
            f"다음 프로젝트를 삭제하시겠습니까?\n\n{names}",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            db.delete_projects([p.project_id for p in selected])
            self._refresh_list()

    def _on_compare(self) -> None:
        selected = self._checked_projects()
        if len(selected) < 2:
            QMessageBox.information(self, "알림", "비교할 프로젝트를 2개 이상 선택해주세요.")
            return
        names = "\n".join(f"- {p.name} ({p.status})" for p in selected)
        reply = QMessageBox.question(
            self,
            "비교 확인",
            f"다음 프로젝트를 비교하시겠습니까?\n\n{names}",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        # Build comparison Excel
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "비교 리포트"
        ws.append(
            ["프로젝트명", "상태", "전략타입", "백테스트기간", "Top1 ROI", "Top1 MDD", "Top1 점수"]
        )

        for proj in selected:
            run = db.get_latest_run(proj.project_id)
            if run and run.result_summary:
                try:
                    summary = json.loads(run.result_summary)
                except (json.JSONDecodeError, AttributeError):
                    summary = {}
                top1 = summary.get("top1", {})
                ws.append(
                    [
                        proj.name,
                        proj.status,
                        proj.strategy_type,
                        summary.get("period", ""),
                        top1.get("roi", "데이터 없음"),
                        top1.get("mdd", "데이터 없음"),
                        top1.get("score", "데이터 없음"),
                    ]
                )
            else:
                ws.append(
                    [
                        proj.name,
                        proj.status,
                        proj.strategy_type,
                        "",
                        "데이터 없음",
                        "데이터 없음",
                        "데이터 없음",
                    ]
                )

        save_path, _ = QFileDialog.getSaveFileName(
            self,
            "비교 리포트 저장",
            f"comparison_{datetime.now().strftime('%Y%m%d')}.xlsx",
            "Excel Files (*.xlsx)",
        )
        if save_path:
            wb.save(save_path)
            QMessageBox.information(self, "완료", f"비교 리포트가 저장되었습니다.\n{save_path}")
