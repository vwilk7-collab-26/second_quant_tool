# ADR_003: AI 프로바이더 — Google Gemini 1.5 Flash

## 상태
Accepted (2026-02-18)

## 결정
자연어 → Pine Script 코드화를 위한 AI API로 **Google Gemini 1.5 Flash**를 첫 구현체로 선택한다.
소프트웨어 구조는 `AIProvider` 추상 인터페이스로 설계하여 향후 API 교체를 1개 파일 변경으로 처리 가능하게 한다.

## 배경
- 요구사항: 무료 티어 우선, 구조화 JSON 출력 안정성 필요
- AI Q&A 루프에서 다중 턴 대화 + JSON mode 강제가 필요

## 선택한 이유
- 무료 티어: 15 RPM, 1M TPM (개인 사용에 충분)
- JSON mode 지원: `response_schema` 파라미터로 `nl_to_pine_output.md` 스키마를 직접 강제 가능
- Python SDK 제공: `google-generativeai` 패키지
- 다중 턴 대화(conversation history) 지원

## 거절한 대안
- Groq + Llama 3.3 70B: 무료, 빠르나 구조화 출력 안정성 낮음
- OpenAI GPT-4o: 품질 우수하나 유료
- Anthropic Claude: 유료 (무료 티어 부재)

## 구현 계약

```python
# ai/provider.py
from abc import ABC, abstractmethod
from typing import Any

class AIProvider(ABC):
    @abstractmethod
    def generate(
        self,
        system_prompt: str,
        user_message: str,
        conversation_history: list[dict],
        response_schema: dict | None = None
    ) -> dict:
        """
        Returns: parsed JSON dict conforming to nl_to_pine_output schema
        Raises: AIProviderError on API failure
        """
        ...

# ai/providers/gemini_provider.py
# — implements AIProvider using google-generativeai
```

## 오류 처리
- JSON 파싱 실패 시 최대 2회 재시도 후 AIProviderError 발생
- 무료 티어 rate limit 도달 시 사용자에게 명확한 안내 메시지 표시
- 네트워크 오류 시 로그 기록 + 재시도 유도
