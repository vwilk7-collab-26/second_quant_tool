# ADR_007: 데이터 저장 — SQLite

## 상태
Accepted (2026-02-18)

## 결정
프로젝트 메타데이터 및 백테스트 실행 결과 영속성 저장에 **SQLite**를 사용한다.
파일 경로: `data/projects.db`

## 배경
- 요구사항: 앱 재시작 후에도 Page 1 프로젝트 목록 유지
- 요구사항: project_id, created_at, status, run 결과 저장
- 로컬 데스크톱 앱 (서버 불필요)

## 선택한 이유
- 의존성 없음: Python 표준 라이브러리 `sqlite3` 내장
- 로컬 파일 기반: 별도 서버 프로세스 불필요
- 동시 접근 안전: 단일 사용자 데스크톱 앱이므로 SQLite의 동시성 제한 무관
- 쿼리 지원: 프로젝트 정렬, 상태 필터, 비교 리포트 집계에 SQL 활용 가능

## 거절한 대안
- JSON 파일: 동시 쓰기 안전하지 않음, 대용량 시 성능 저하
- In-memory: 앱 재시작 시 데이터 손실

## 스키마

```sql
CREATE TABLE IF NOT EXISTS projects (
    project_id   TEXT PRIMARY KEY,
    name         TEXT NOT NULL,
    created_at   TEXT NOT NULL,   -- ISO 8601 UTC (예: '2026-02-18T10:00:00Z')
    status       TEXT NOT NULL DEFAULT '검토중',  -- '검토중' | '종료됨'
    strategy_type TEXT           -- 'chart_pattern' | 'indicator' | 'hybrid' | 'macro'
);

CREATE TABLE IF NOT EXISTS runs (
    run_id          TEXT PRIMARY KEY,
    project_id      TEXT NOT NULL,
    created_at      TEXT NOT NULL,
    config_snapshot TEXT,   -- JSON: 실행 설정 전체 (seed, params, dates 등)
    result_summary  TEXT,   -- JSON: Top5 결과 + ROI + MDD
    FOREIGN KEY (project_id) REFERENCES projects(project_id)
);
```

## 데이터 위치
- DB 파일: `data/projects.db` (프로젝트 루트 기준)
- 로그 파일: `runs/<run_id>/logs/` (logging_contract.md 기준)
- 데이터 캐시: `data/cache/` (OHLCV Parquet 파일)

## 마이그레이션 정책
- Phase 1: 스키마 변경 시 테이블 재생성 (마이그레이션 라이브러리 불필요)
- Phase 2: Alembic 도입 검토
