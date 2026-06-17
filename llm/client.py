import json
import urllib.error
import urllib.request

import config
from llm.schemas import LLMEnhancement, LLMResult


class LLMClient:
    def enhance_report(self, payload: dict) -> LLMResult:
        if not config.USE_LLM:
            return LLMResult(enabled=False, success=False, warning="LLM disabled")
        if not config.LLM_BASE_URL or not config.LLM_API_KEY or not config.LLM_MODEL:
            return LLMResult(enabled=True, success=False, warning="LLM config missing")

        try:
            raw = self._call(payload)
            enhancement = LLMEnhancement.model_validate(raw)
            return LLMResult(enabled=True, success=True, enhancement=enhancement)
        except Exception as exc:
            return LLMResult(enabled=True, success=False, warning=f"LLM fallback: {str(exc)[:200]}")

    def _call(self, payload: dict) -> dict:
        body = {
            "model": config.LLM_MODEL,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "你只能基于给定结构化输入润色交易研究报告。不得覆盖 decision、stop_loss、buy_zone、"
                        "risk_level、data_status、source、updated_at，不得编造行情、新闻、公告或目标价。"
                    ),
                },
                {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
            ],
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
        }
        request = urllib.request.Request(
            config.LLM_BASE_URL.rstrip("/") + "/chat/completions",
            data=json.dumps(body).encode("utf-8"),
            headers={"Authorization": f"Bearer {config.LLM_API_KEY}", "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            raise RuntimeError(exc) from exc

        content = data["choices"][0]["message"]["content"]
        return json.loads(content)
