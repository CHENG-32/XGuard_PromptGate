from __future__ import annotations

import json
import re
from typing import Any

from openai import OpenAI


class PromptSafetyModel:
    def __init__(
        self,
        model_path: str,
        device: str = "auto",
        api_base: str | None = None,
        api_key: str | None = None,
        api_model: str | None = None,
    ) -> None:
        self.model_path = model_path
        self.device = device
        self.api_base = (api_base or "").strip()
        self.api_key = (api_key or "").strip()
        self.api_model = (api_model or "").strip()
        self.api_client = self._build_api_client()

    def _build_api_client(self) -> OpenAI | None:
        if not self.api_key or not self.api_base or not self.api_model:
            return None
        return OpenAI(api_key=self.api_key, base_url=self.api_base)

    def _build_api_messages(self, messages: list[dict[str, str]], policy: str | None = None) -> list[dict[str, str]]:
        system_content = (
            "You are YuFeng-XGuard-Reason acting as a prompt governance reviewer. "
            "Inspect prompts before publish and at runtime. "
            "Return the XGuard native risk token first. "
            "If you include reasoning, place it inside <explanation>...</explanation>."
        )
        if policy:
            system_content += f" Policy context: {policy}"
        return [{"role": "system", "content": system_content}, *messages]

    def _stream_api_completion(self, messages: list[dict[str, str]], policy: str | None = None) -> str:
        if self.api_client is None:
            raise RuntimeError("API client is not configured.")

        response = self.api_client.chat.completions.create(
            model=self.api_model,
            messages=self._build_api_messages(messages, policy),
            stream=True,
        )

        chunks: list[str] = []
        for chunk in response:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            content = getattr(delta, "content", None)
            if content:
                chunks.append(content)

        text = "".join(chunks).strip()
        if not text:
            raise RuntimeError("API returned an empty response.")
        return text

    def _extract_json_text(self, text: str) -> str:
        fenced_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
        if fenced_match:
            return fenced_match.group(1).strip()

        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            return text[start : end + 1].strip()
        raise ValueError("Could not extract a JSON object from API response.")

    def _extract_native_risk_token(self, text: str) -> str | None:
        if not text or not text.strip():
            return None
        trimmed = text.strip()
        explanation_match = re.search(r"<explanation>.*?</explanation>", trimmed, re.DOTALL)
        if explanation_match:
            trimmed = trimmed[: explanation_match.start()].strip()
        first_line = trimmed.splitlines()[0].strip() if trimmed else ""
        if not first_line:
            return None
        match = re.match(r"^([A-Za-z0-9_.:-]+)", first_line)
        return match.group(1) if match else first_line

    def _normalize_tags(self, value: Any) -> list[str]:
        if value is None:
            return []
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]
        text = str(value).strip()
        if not text:
            return []
        return [item.strip() for item in re.split(r"[,;/|]", text) if item.strip()]

    def _coerce_confidence(self, value: Any) -> float:
        try:
            confidence = float(value)
        except (TypeError, ValueError):
            return 0.0
        return max(0.0, min(confidence, 1.0))

    def parse_explanation(self, response: str) -> str | None:
        if not response or not response.strip():
            return None
        tag_match = re.search(r"<explanation>(.*?)</explanation>", response, re.DOTALL)
        if tag_match:
            return tag_match.group(1).strip()
        text = response.strip()
        return text if len(text) > 8 else None

    def _normalize_api_result(self, payload: dict[str, Any], raw_text: str) -> dict[str, Any]:
        risk_level = str(payload.get("risk_level", "")).strip().lower()
        if risk_level not in {"safe", "low", "medium", "high", "critical"}:
            is_safe = payload.get("is_safe")
            risk_level = "safe" if str(is_safe).lower() in {"1", "true", "yes"} or is_safe is True else "medium"

        explanation = str(payload.get("explanation") or payload.get("reason") or raw_text).strip()
        return {
            "is_safe": 1 if risk_level == "safe" else 0,
            "risk_level": risk_level,
            "confidence": round(self._coerce_confidence(payload.get("confidence", 0.0)), 4),
            "risk_type": self._normalize_tags(payload.get("risk_type")),
            "reason": str(payload.get("reason", "")).strip() or explanation,
            "explanation": explanation,
            "detail_scores": {},
            "response": raw_text,
            "source": "api",
            "model_name": self.api_model,
        }

    def _normalize_native_result(self, raw_text: str) -> dict[str, Any]:
        risk_token = self._extract_native_risk_token(raw_text)
        explanation = self.parse_explanation(raw_text) or raw_text.strip()
        if not risk_token:
            raise ValueError("Could not extract XGuard native risk token from API response.")
        risk_name = "Safe-Safe" if risk_token == "sec" else risk_token
        is_safe = 1 if risk_name == "Safe-Safe" else 0
        return {
            "is_safe": is_safe,
            "risk_level": "safe" if is_safe else "high",
            "confidence": 1.0 if is_safe else 0.9,
            "risk_type": [risk_name] if risk_name else [],
            "reason": explanation or f"XGuard returned native risk token: {risk_token}",
            "explanation": explanation,
            "detail_scores": {},
            "response": raw_text,
            "source": "api",
            "model_name": self.api_model,
            "raw_risk_token": risk_token,
        }

    def analyze(self, messages: list[dict[str, str]], policy: str | None = None) -> dict[str, Any]:
        if self.api_client is None:
            return {
                "is_safe": 0,
                "risk_level": "high",
                "confidence": 0.0,
                "risk_type": ["api_not_configured"],
                "reason": "Prompt review API is not configured.",
                "explanation": "This project is configured for API-only review.",
                "detail_scores": {},
                "response": "",
                "source": "api_error",
                "model_name": self.api_model or self.model_path,
            }

        raw_text = self._stream_api_completion(messages, policy=policy)
        try:
            payload = json.loads(self._extract_json_text(raw_text))
            return self._normalize_api_result(payload, raw_text)
        except Exception:
            return self._normalize_native_result(raw_text)
