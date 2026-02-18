# 06_ARCHITECTURE

## 아키텍처 원칙
- UI 프레임워크는 PySide6 (Qt for Python)를 기본으로 사용
- UI/오케스트레이션과 코어 엔진 분리
- 모듈 경계: strategy, dsl, backtest, optimize, walk_forward, report
- 인터페이스 우선 설계 후 구현체 연결
- 데이터 소스는 Provider 인터페이스로 추상화하고, 자산군별 어댑터를 플러그인으로 추가 가능하게 설계
- Phase 1은 BTC 단일 공급자 구현에 집중하고, 확장 시 기존 엔진 코드는 수정 최소화
- 비개발자 친화 흐름으로 AI Q&A -> Pine Script 생성 -> 내부 백테스트 검증 루프를 지원

## 런타임 흐름
- input -> spec validate -> optimize/backtest -> walk-forward -> scoring -> report

## Pine 코드화 흐름
- 자연어 입력 후 AI가 누락 정보를 질문하고 StrategySpec/Pine Script를 생성한다.
- 사용자는 생성된 Pine Script와 전략 요약을 검토한다.
- 내부 백테스트 엔진이 ROI/MDD를 계산하고 결과 표를 출력한다.

## 최적화 실행 가드레일
- 조건 폭증 방지를 위해 최적화 파라미터를 3~4개 단위의 그룹으로 나눠 순차 탐색한다.
- 1단계: 그룹별 로컬 최적점 탐색
- 2단계: 그룹 상위 후보만 결합해 축소된 전역 탐색
- 3단계: OOS/제약 조건으로 최종 필터링

## 구현 리스크 운영 원칙
- UI 구현 난이도 또는 복잡도가 과도하다고 판단되면 즉시 사용자에게 공유하고 범위/우선순위를 재합의한다.

## 확장 전략
- Step 1: BTC 단일 자산 + 단일 데이터 공급자
- Step 2: 암호화폐 다종목 공급자 추가
- Step 3: 한국/미국 주식 공급자 추가
