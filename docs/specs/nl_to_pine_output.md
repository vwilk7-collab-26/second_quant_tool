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

## 동작 규칙
- 질문이 남아있으면 코드 최종 확정 상태로 전환하지 않는다.
- 코드화 필수 항목이 모두 만족될 때까지 질문 상태를 유지한다.
- 코드화 필수 항목이 모두 만족되면 질문을 종료하고 코드 확정 단계로 전환한다.
- `pine_script`는 화면에서 바로 확인 가능해야 한다.
- 확정된 전략으로 내부 백테스트를 실행하고 결과 표를 제공한다.
