# ADR_002_ui-framework-pyside6

## 상태
- Accepted

## 결정
- 데스크탑 UI 프레임워크는 `PySide6 (Qt for Python)`를 기본으로 채택한다.

## 근거
- macOS에서 로컬 데스크탑 앱 형태로 실행 가능
- Python 기반 코어 엔진과 직접 연동이 쉬움
- Streamlit 대비 상태 관리/네비게이션/UI 제어 범위가 넓음
- SwiftUI 대비 초기 개발/유지보수 복잡도와 비용이 낮음

## 결과
- UI 구현은 PySide6 중심으로 진행한다.
- 특정 UI 요구사항이 구현 난이도/복잡도로 인해 일정 또는 품질 리스크를 만들면 즉시 사용자와 재의사결정한다.
