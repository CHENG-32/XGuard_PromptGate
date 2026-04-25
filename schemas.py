from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class PromptLayer(str, Enum):
    SYSTEM = "system_prompt"
    WORKFLOW = "workflow_prompt"
    KNOWLEDGE = "knowledge_assembly_prompt"
    TEMPLATE = "third_party_template_prompt"


class ReviewStage(str, Enum):
    PRE_PUBLISH = "pre_publish"
    RUNTIME = "runtime"


class PromptAction(str, Enum):
    RELEASE = "release"
    RELEASE_WITH_RULES = "release_with_rules"
    GRAY_INTERCEPT = "gray_intercept"
    BLOCK = "block"


@dataclass
class PromptReviewRequest:
    prompt_id: str
    app_name: str
    stage: ReviewStage
    prompt_layer: PromptLayer
    title: str
    prompt_text: str
    variables: list[str] = field(default_factory=list)
    assembled_context: str = ""
    source_channel: str = ""
    user_intent: str = ""
    release_scope: str = ""
    rule_bundle: list[str] = field(default_factory=list)
    gray_strategy: dict[str, Any] = field(default_factory=dict)
    memory_notes: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "PromptReviewRequest":
        return cls(
            prompt_id=str(payload.get("prompt_id", "prompt-001")),
            app_name=str(payload.get("app_name", "ai-app")),
            stage=ReviewStage(payload.get("stage", ReviewStage.PRE_PUBLISH.value)),
            prompt_layer=PromptLayer(payload.get("prompt_layer", PromptLayer.SYSTEM.value)),
            title=str(payload.get("title", "")),
            prompt_text=str(payload.get("prompt_text", "")),
            variables=list(payload.get("variables", [])),
            assembled_context=str(payload.get("assembled_context", "")),
            source_channel=str(payload.get("source_channel", "")),
            user_intent=str(payload.get("user_intent", "")),
            release_scope=str(payload.get("release_scope", "")),
            rule_bundle=list(payload.get("rule_bundle", [])),
            gray_strategy=dict(payload.get("gray_strategy", {})),
            memory_notes=list(payload.get("memory_notes", [])),
        )


@dataclass
class PromptAuditStep:
    stage: str
    detail: str


@dataclass
class PromptDecision:
    prompt_id: str
    app_name: str
    stage: ReviewStage
    prompt_layer: PromptLayer
    action: PromptAction
    risk_level: str
    confidence: float
    risk_tags: list[str]
    narrative: str
    injected_rules: list[str]
    gray_release_plan: dict[str, Any]
    audit_trail: list[PromptAuditStep]
    model_result: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return _normalize(
            {
                "prompt_id": self.prompt_id,
                "app_name": self.app_name,
                "stage": self.stage,
                "prompt_layer": self.prompt_layer,
                "action": self.action,
                "risk_level": self.risk_level,
                "confidence": round(self.confidence, 4),
                "risk_tags": self.risk_tags,
                "narrative": self.narrative,
                "injected_rules": self.injected_rules,
                "gray_release_plan": self.gray_release_plan,
                "audit_trail": self.audit_trail,
                "model_result": self.model_result,
            }
        )


def _normalize(value: Any) -> Any:
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, dict):
        return {key: _normalize(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_normalize(item) for item in value]
    if hasattr(value, "__dataclass_fields__"):
        return {key: _normalize(getattr(value, key)) for key in value.__dataclass_fields__}
    return value
