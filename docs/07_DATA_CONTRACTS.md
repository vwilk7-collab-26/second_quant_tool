# 07_DATA_CONTRACTS

## 시장 데이터 계약
- 필수 컬럼: timestamp, open, high, low, close, volume
- timestamp는 정렬 상태 보장
- 타임존 정책(UTC 기준) 명시
- OHLCV 컬럼 누락 데이터는 수집 단계에서 실패 처리
- Phase 1 기본 심볼은 BTC 1개로 고정

## 데이터 소스 선택 정책
- 1순위: 무료 API
- 2순위: 데이터 정확성 및 데이터량(OHLCV 완전성 포함)
- 동일 조건에서 공급자 비교 시 정확성과 결측률을 우선 평가

## StrategySpec 계약
- 필수 슬롯: market, symbol/universe, timeframe, entry, exit, risk, costs
- 유효성 실패는 구조화된 오류 코드로 반환
