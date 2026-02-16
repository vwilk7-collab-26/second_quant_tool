# 06_ARCHITECTURE

## 아키텍처 원칙
- UI/오케스트레이션과 코어 엔진 분리
- 모듈 경계: strategy, dsl, backtest, optimize, walk_forward, report
- 인터페이스 우선 설계 후 구현체 연결

## 런타임 흐름
- input -> spec validate -> optimize/backtest -> walk-forward -> scoring -> report
