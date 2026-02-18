# 09_RUNBOOK

## 운영 절차
1. 환경 변수 확인
2. 입력 스펙 검증
3. 백테스트/워크포워드 실행
4. 결과 리포트 저장
5. 장애 시 로그 및 run_id로 재현
6. `docs/specs/logging_contract.md` 기준으로 로그 요약 검토

## 장애 대응
- 데이터 누락: 데이터 계약 검증부터 수행
- 파서 오류: DSL 에러 위치/토큰 확인
- 재현 불일치: seed/config snapshot 비교
- 에이전트 분석: `errors.jsonl` -> `events.jsonl` -> `summary.md` 순으로 확인
