# 07_DATA_CONTRACTS

## 시장 데이터 계약
- 필수 컬럼: timestamp, open, high, low, close, volume
- timestamp는 정렬 상태 보장
- 타임존 정책(UTC 기준) 명시
- OHLCV 컬럼 누락 데이터는 수집 단계에서 실패 처리
- Phase 1 기본 심볼은 BTC 1개로 고정

## 데이터 소스 선택 정책 (확정)

### 선택된 API
- **라이브러리**: CCXT (다거래소 통합 Python 라이브러리)
- **거래소**: Binance Public API (API 키 불필요, 2017년부터 데이터 제공, 무료)
- **DataProvider 인터페이스**: 추상 클래스로 설계하여 향후 거래소 추가 시 어댑터만 교체

### Phase 1 지원 봉 타입 (확정)
Binance 네이티브 지원 봉만 허용 (10분봉은 지원하지 않으므로 제외):

| UI 표시명 | Binance 심볼 | 비고 |
|---|---|---|
| 5분봉 | `5m` | |
| 30분봉 | `30m` | |
| 1시간봉 | `1h` | |
| 1일봉 | `1d` | |
| 주봉 | `1w` | |

- 10분봉은 UI에서 제거. Phase 2에서 5분봉 2개 집계 방식으로 재검토.

### 날짜 입력 형식 (확정)
- **형식**: `YYMMDD` (6자리, 2자리 연도)
- **예시**: `260101` = 2026년 1월 1일
- **세기 규칙**: `YY >= 00` → 2000년대로 해석 (예: `260101` → `2026-01-01`)
- **타임존**: 모든 날짜 입력은 UTC 기준으로 처리
- UI에 `(UTC 기준)` 레이블을 날짜 입력창 옆에 표시
- 최소 백테스트 기간: 일봉 전략 30일, 분봉 전략 7일

### 로컬 캐시 정책
- 동일 기간/봉 타입 데이터 재요청 시 로컬 캐시 우선 사용
- 캐시 경로: `data/cache/{symbol}_{timeframe}_{start}_{end}.parquet`
- 캐시 형식: Parquet (pandas DataFrame 호환)
- 캐시 없을 시 API 호출 후 저장

## StrategySpec 계약
- 필수 슬롯: market, symbol/universe, timeframe, entry, exit, risk, costs
- 유효성 실패는 구조화된 오류 코드로 반환
