# Collaboration Workflow (Claude + Codex)

## 1. 역할 분리
- Claude: 프로젝트 리딩, 요구사항 정리, 테스트 전략, 의사결정 기록, 우선순위 관리
- Codex CLI: 코드 구현, 테스트 실행, 리팩터링, 품질 게이트 확인, 머지 전 검증

## 2. 단일 소스 오브 트루스(SSOT)
- 기능/요구사항: `docs/PROJECT_VISION.md`
- 구현 계획: `docs/IMPLEMENTATION_PLAN.md` (생성 예정)
- 의사결정 로그: `docs/DECISIONS.md` (생성 예정)
- 작업 로그: `docs/PROGRESS_LOG.md` (생성 예정)

## 3. 브랜치/머지 전략
- 기본 브랜치: `main`
- 기능 브랜치 규칙: `codex/<feature-name>`
- 원칙: 기능 단위 PR, 작은 단위 머지

PR 필수 포함:
- 변경 내용
- 테스트 방법(명령어 + 결과)
- 리스크/롤백 포인트

## 4. 구현 사이클 (1 기능 단위)
1. 기능 요구사항 확정 (입력/출력/에러/비범위)
2. 테스트 기준 먼저 정의 (최소 1개 이상)
3. `codex/<feature-name>` 브랜치 생성
4. 구현 + 테스트 + lint
5. 문서 동기화
6. PR 생성 및 리뷰
7. main 머지 후 스모크 테스트

## 5. 품질 게이트 (머지 조건)
- lint 통과
- 단위 테스트 통과
- 회귀 테스트(관련 범위) 통과
- 재현성(run_id/config snapshot/seed) 확인
- 문서 업데이트 확인

## 6. 기본 명령 규약
```bash
make lint
make test
make format
```

## 7. 결정 원칙
- 불확실한 항목은 가설로 명시
- 작은 실험으로 검증 후 결정
- 결정은 `docs/DECISIONS.md`에 기록

## 8. 초기 우선순위 (Phase 1)
1. StrategySpec 스키마(Pydantic) 고정
2. DSL 파서 MVP
3. 백테스트 엔진 MVP
4. 워크포워드 엔진 MVP
5. 리포트/판정 로직 연결
