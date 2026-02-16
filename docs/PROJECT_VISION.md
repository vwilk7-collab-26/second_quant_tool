# Quant Strategy Automation & Optimization Engine

## 1. 프로젝트 목적
본 시스템은 자동매매 봇이 아니라, 전략의 생존성을 자동 평가하는 엔진 구축을 1차 목표로 한다.

최종 목표:
- 인간이 아이디어 제시
- 시스템이 전략 구조화
- 자동 파라미터 탐색/최적화
- 워크포워드 + OOS 기반 평가
- 합격 전략만 사람이 승인 후 실전 투입

## 2. End-to-End 워크플로우
1. 인간이 자연어 전략 아이디어 입력
2. StrategySpec(JSON/DSL) 구조화
3. StrategySpec 검증(필수 슬롯/룩어헤드 방지)
4. 파라미터 탐색 공간 정의
5. In-Sample 최적화
6. Out-of-Sample 검증(워크포워드)
7. 전략 안정성 점수 계산
8. 합격/불합격 판정
9. 리포트 생성
10. 사람이 최종 승인

## 3. StrategySpec 필수 구성
### A. 시장 정보
- market
- symbol/universe
- timeframe

### B. 전략 구조
- entry rule
- exit rule
- filter rule (optional)
- direction (long/short/both)

### C. 리스크 관리
- position sizing
- stop loss
- take profit (optional)
- trailing stop (optional)

### D. 비용 모델
- fee
- slippage
- execution model (ex: next bar open)

## 4. DSL 기반 전략 정의
전략은 DSL(도메인 특화 언어)로 표현하며, 조건은 수학적으로 평가 가능해야 한다.

예시:

```text
ENTRY:
  EMA(fast) > EMA(slow)
  AND RET[0] > min_ret

RISK:
  STOP = stop_atr * ATR(14)

PARAM:
  fast = range(10, 40, step=2)
  slow = range(50, 200, step=5)
  min_ret = range(0.001, 0.005, step=0.0005)
  stop_atr = range(1.0, 3.0, step=0.25)
```

## 5. 최적화 설계
목표 함수(Objective):
- maximize(sharpe)
- maximize(cagr)
- multi-objective (sharpe + mdd constraint)

제약 조건(Constraints):
- MDD < X
- OOS Sharpe > Y
- 최소 거래 횟수
- 비용 2배 적용 시 생존
- 파라미터 ±10% 변화에도 성과 유지

## 6. 워크포워드 구조
- train 기간
- test 기간
- sliding or expanding window
- 각 OOS 결과 기록
- 평균 OOS 성과 계산
- IS vs OOS 차이 계산

## 7. 평가 지표
필수:
- ROI
- CAGR
- MDD
- Sharpe
- Profit Factor
- Win Rate
- Trade Count

확장:
- Stability Score
- Robustness Score
- Overfitting Risk Score

## 8. 합격 기준 예시
- OOS 평균 Sharpe > 0.8
- OOS 구간 중 70% 이상 양수
- MDD < 20%
- 비용 2배 적용 시 손실 전략 탈락
- 파라미터 민감도 통과

## 9. 재현성 요구사항
- run_id 생성
- config snapshot 저장
- random seed 고정
- 결과 리포트 저장

## 10. 비목표
- 실시간 자동 주문 실행
- AI 완전 자동 전략 생성
- 고빈도 트레이딩
- 머신러닝 기반 진입 판단

## 11. 장기 로드맵
Phase 1:
- StrategySpec 정의
- DSL 파서
- 백테스트 엔진
- 워크포워드 엔진

Phase 2:
- 자동 파라미터 탐색 강화
- 전략 점수화 고도화
- 전략 랭킹

Phase 3:
- 실시간 실행 엔진
- 리스크 킬스위치
- 소액 실전 테스트
