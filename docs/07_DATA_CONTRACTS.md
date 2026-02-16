# 07_DATA_CONTRACTS

## 시장 데이터 계약
- 필수 컬럼: timestamp, open, high, low, close, volume
- timestamp는 정렬 상태 보장
- 타임존 정책(UTC 기준) 명시

## StrategySpec 계약
- 필수 슬롯: market, symbol/universe, timeframe, entry, exit, risk, costs
- 유효성 실패는 구조화된 오류 코드로 반환
