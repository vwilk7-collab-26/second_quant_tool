# ADR_004: 데이터 프로바이더 — CCXT + Binance

## 상태
Accepted (2026-02-18)

## 결정
Phase 1 데이터 소스로 **CCXT 라이브러리 + Binance Public API**를 사용한다.
소프트웨어 구조는 `DataProvider` 추상 인터페이스로 설계하여 향후 거래소/데이터 소스 추가를 어댑터 교체로 처리 가능하게 한다.

## 배경
- 요구사항: 무료 API, BTC OHLCV 데이터, 분봉~일봉 지원
- 미래 확장: 암호화폐 다종목 → 한국/미국 주식 Provider 추가 예정

## 선택한 이유
- API 키 불필요: Binance Public REST API 무료 사용 가능
- 풍부한 히스토리: 2017년~현재 BTC OHLCV 제공
- CCXT 라이브러리: 100+ 거래소 통합 인터페이스. Phase 2 멀티 거래소 확장 시 어댑터만 추가
- Python 생태계 통합: pandas DataFrame 출력 지원

## 거절한 대안
- yfinance: BTC 일봉만 안정적, 분봉 데이터 제한적
- CoinGecko API: 히스토리 데이터 제한, 분봉 미지원
- Binance 직접 호출: CCXT 대비 구조적 확장성 부족

## Phase 1 지원 봉 타입 (확정)

Binance 네이티브 봉 타입만 지원. **10분봉 미지원** (UI에서 제거):

| UI 표시 | Binance 심볼 |
|---|---|
| 5분봉 | `5m` |
| 30분봉 | `30m` |
| 1시간봉 | `1h` |
| 1일봉 | `1d` |
| 주봉 | `1w` |

## 구현 계약

```python
# data/provider.py
from abc import ABC, abstractmethod
import pandas as pd

class DataProvider(ABC):
    @abstractmethod
    def fetch_ohlcv(
        self,
        symbol: str,
        timeframe: str,
        start: str,  # YYMMDD format
        end: str     # YYMMDD format
    ) -> pd.DataFrame:
        """
        Returns: DataFrame with columns [timestamp, open, high, low, close, volume]
                 timestamp: UTC, sorted ascending
        Raises: DataFetchError on failure
        """
        ...

# data/providers/binance_ccxt_provider.py
# — implements DataProvider using ccxt.binance
```

## 캐시 정책
- 경로: `data/cache/{symbol}_{timeframe}_{start}_{end}.parquet`
- 형식: Parquet (pandas 호환)
- 로직: 캐시 존재 시 로드. 없으면 API 호출 후 저장.
