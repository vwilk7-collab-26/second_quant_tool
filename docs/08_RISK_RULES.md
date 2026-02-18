# 08_RISK_RULES

## 리스크 규칙
- 포지션 사이징 규칙 명시 필수
- stop loss 필수
- take profit/trailing stop은 선택
- 비용 2배 스트레스 테스트 포함

## Walk-Forward 방식 (확정)

- **Phase 1 MVP**: 단순 70/30 단일 분할
  - IS(In-Sample): 전체 백테스트 기간의 앞 70%
  - OOS(Out-of-Sample): 전체 백테스트 기간의 뒤 30%
  - 최적화는 IS 구간에서 실행
  - OOS 구간에서 최적 파라미터로 검증
- **Phase 2**: 롤링 walk-forward (6개월 윈도우, 1개월 스텝)

## OOS 실패 기준 (확정)

아래 조건 중 하나라도 해당하면 해당 파라미터 조합을 OOS 실패 처리:

| 기준 | 임계값 |
|---|---|
| 최소 거래 횟수 | OOS 구간에서 5회 미만 |
| MDD 한도 | OOS MDD > IS MDD × 1.5 |
| ROI 기준 | OOS ROI < IS ROI × 0.5 |

- OOS 실패 케이스는 Top 5 대상에서 제외
- 모든 케이스가 OOS 실패인 경우: 사용자에게 경고 표시 + 기간 재설정 권유

## 비용 2배 스트레스 테스트 (확정)

- 기본 비용: fee=0.1%, slippage=0.05%
- 스트레스 테스트 비용: fee=0.2%, slippage=0.1%
- Top 1 케이스에 대해 스트레스 테스트 자동 실행
- 스트레스 테스트 결과(ROI/MDD)를 리포트 부록에 포함

## 실패 조건 (구체화)
- MDD 한도 초과 (OOS MDD > IS MDD × 1.5)
- 최소 거래 횟수 미달 (OOS 거래 < 5회)
- OOS 성과 임계값 미달 (OOS ROI < IS ROI × 0.5)
