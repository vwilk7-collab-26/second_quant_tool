# logging_contract

## 목적
- Codex/Claude가 빠르게 원인 분석하고 개선 제안을 할 수 있도록 로그 구조를 표준화한다.

## 필수 필드
- `timestamp_utc`
- `run_id`
- `project_id`
- `stage` (input/spec/optimize/backtest/report/ui)
- `status` (info/warn/error)
- `error_code` (없으면 null)
- `message`
- `context` (핵심 파라미터, timeframe, symbol)
- `action_hint` (다음 조치 제안)
- `stacktrace` (에러 시)

## 저장 규칙
- 경로: `runs/<run_id>/logs/`
- 파일:
  - `events.jsonl` (단일 이벤트 로그)
  - `errors.jsonl` (error 레벨만 분리)
  - `summary.md` (사람/에이전트용 요약)

## 오류 코드 예시
- `DATA_MISSING_OHLCV`
- `SPEC_VALIDATION_FAILED`
- `DSL_PARSE_FAILED`
- `BACKTEST_EXECUTION_FAILED`
- `RESULT_CALCULATION_MISMATCH`
