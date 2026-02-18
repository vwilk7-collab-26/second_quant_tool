# nl_to_pine_output

## 목적
- 비개발자 사용자를 위해 자연어 입력을 Pine Script로 변환할 때 출력 구조를 고정한다.

## 출력 필드
- `strategy_type`: 패턴/지표/혼합/매크로
- `nl_summary`: 자연어 요약
- `clarification_questions`: AI가 추가로 확인해야 하는 질문 목록
- `resolved_assumptions`: 사용자 답변 기반 확정 가정
- `entry_rule`: 진입 규칙
- `exit_rule`: 청산 규칙
- `risk_rule`: 손절/익절 규칙
- `optimization_params`: 파라미터 후보값 목록
- `pine_script`: 사람이 확인 가능한 Pine 코드
- `warnings`: 모호성/제약 경고

## Pine Script 역할 (확정)

- **Pine Script는 표시용 전용(Display-only)이다.**
- 사용자가 전략 로직을 이해/검토하기 위한 인간 친화적 코드 표현이다.
- 백테스트 엔진은 Pine Script를 실행하지 않는다.
- 백테스트 엔진은 `strategy_001_prev_high_breakout.md`에 정의된 전략 로직을 Python으로 직접 구현하여 실행한다.
- Pine Script와 실제 실행 로직 간의 동등성은 사람이 검토 가능한 수준이어야 한다.

## AI Q&A 호출 순서 (확정)

`코드화` 버튼 클릭 후 다음 순서로 진행한다:

1. **AI 호출 #1**: 자연어 입력 + 전략 유형 → AI가 clarification 질문 생성
2. **UI 표시**: Q&A 질문 영역 활성화. 최적화 항목은 아직 미표시.
3. **사용자 답변 제출** → AI 호출 #2: 답변 기반으로 필수 항목 충족 여부 판단
4. **미충족 시**: 추가 질문 표시 (2→3 반복)
5. **충족 시**: 최적화 항목 체크박스 활성화 + Pine Script 생성 + `코드화 완료` 버튼 활성화

## 전략 타입별 필수 항목 체크리스트 (확정)

AI 응답에 `missing_required_fields: []` 필드를 포함한다.
이 배열이 비어있어야 `코드화 완료` 버튼이 활성화된다.

### 차트 패턴 전략 (Strategy 001 기준)
```
required_fields:
  - timeframe          # 봉 타입 (5분봉/30분봉/1시간봉/1일봉/주봉)
  - lookback_bars      # 직전 고점 계산 기간 (봉수)
  - entry_condition    # 돌파 기준 (종가 상향 돌파 고정이나 사용자 확인)
  - take_profit_pct    # 익절 목표 % 범위
  - stop_loss_pct_after_breakout  # 손절 % 범위
```

### 기술적 지표 전략 (Phase 2 참고)
```
required_fields:
  - indicator_name     # 사용 지표명
  - entry_condition    # 진입 조건 (예: golden cross)
  - exit_condition     # 청산 조건
  - stop_loss_rule     # 손절 규칙
```

## 동작 규칙
- 질문이 남아있으면 코드 최종 확정 상태로 전환하지 않는다.
- `missing_required_fields`가 빈 배열이 될 때까지 질문 상태를 유지한다.
- `missing_required_fields`가 빈 배열이 되면 질문을 종료하고 코드 확정 단계로 전환한다.
- `pine_script`는 화면에서 바로 확인 가능해야 한다.
- 확정된 전략으로 내부 백테스트를 실행하고 결과 표를 제공한다.
- 내부 백테스트는 IS 구간 단독 실행(기본 파라미터 적용, OOS 미포함)이다. Page 2 결과에 "빠른 검증 (OOS 미포함, 기본 파라미터 적용)" 레이블을 표시한다.
