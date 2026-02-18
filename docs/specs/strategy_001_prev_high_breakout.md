# strategy_001_prev_high_breakout

## 목적
- 전략 1번(차트 패턴)의 MVP를 `직전 고점 돌파` 규칙으로 고정한다.

## 전략 개요
- 전략명: `직전 고점 돌파`
- 방향: `long only` (MVP)
- 시장/자산: Phase 1 기본값 BTC

## 진입 규칙
- 기준 봉수 `lookback_bars` 내 직전 고점을 계산한다.
- 현재 봉에서 `돌파 캔들`이 발생하면 진입한다.
- 돌파 판정은 "돌파 캔들 발생 후"를 기준으로 한다.
- 돌파 캔들 기준은 `종가(close)`가 직전 고점을 상향 돌파한 경우로 고정한다.
- 체결 모델은 `다음 봉 시가(next bar open)`로 고정한다.

## 청산/리스크 규칙
- 익절은 `%` 기반 최적화 파라미터 `take_profit_pct`를 사용한다.
- 손절은 "직전 고점 돌파 후 -N%" 규칙으로 처리한다.
  - 파라미터명: `stop_loss_pct_after_breakout`

## 최적화 파라미터 (MVP)
- `lookback_bars`: 직전 고점 계산 기준 봉수
  - 후보값: `5`, `10`, `20`, `40`, `60`
- `take_profit_pct`: 익절 퍼센트
  - 후보값: `+5%` ~ `+15%` (1% 간격, 총 11개)
- `stop_loss_pct_after_breakout`: 돌파 후 손절 퍼센트
  - 후보값: `2%` ~ `5%` (1% 간격, 총 4개)

## 포지션 사이징 및 비용 기본값 (확정)

### 포지션 사이징
- MVP 기본값: 가용 자본 100% 투입 (all-in per signal)
- 동시 다중 포지션 없음: 포지션 오픈 중 새 진입 신호 발생 시 무시(skip)
- 롱 전용(long only): 숏 진입 없음

### 거래 비용
- 수수료(fee): 편도 0.1% per trade (Binance 스팟 기준)
- 슬리피지(slippage): 편도 0.05% per fill
- 왕복 총 비용 예시: 수수료 0.2% + 슬리피지 0.1% = 0.3%

### 비용 2배 스트레스 테스트
- fee = 0.2%, slippage = 0.1% 조건으로 동일 시뮬레이션 재실행
- 스트레스 테스트 결과는 리포트 부록으로 제공

## lookback 경계 규칙 (lookahead 방지)

- `lookback_window = bars[-(lookback_bars+1):-1]` — 현재 봉(index 0) **미포함**
- 직전 고점 계산: `max(high[1], high[2], ..., high[lookback_bars])`
  - `high[0]`은 현재 봉 → **포함 금지** (lookahead bias)
- 체결 모델: 돌파 확인 봉의 **다음 봉 시가(next bar open)**
- 이 규칙은 유닛 테스트로 off-by-one 검증 필수

## 구현 메모
- 파라미터 수는 엔진 가드레일에 맞춰 3~4개를 유지한다.
- 추가 파라미터(예: 진입 버퍼, 최대 보유 봉수)는 MVP 이후 단계에서 검토한다.
