from __future__ import annotations

from config import load_config
from model import PromptSafetyModel
from prompt_gate import PromptGate
from schemas import PromptReviewRequest


_CONFIG = load_config()
_MODEL = PromptSafetyModel(
    _CONFIG.model_path,
    _CONFIG.device,
    api_base=_CONFIG.api_base,
    api_key=_CONFIG.api_key,
    api_model=_CONFIG.api_model,
)
_GATE = PromptGate(model=_MODEL)


def review_prompt_payload(
    payload: dict,
    profile_name: str = "publish_guard",
    extra_rules: list[str] | None = None,
) -> dict:
    request = PromptReviewRequest.from_dict(payload)
    decision = _GATE.review(request=request, profile_name=profile_name, extra_rules=extra_rules)
    return decision.to_dict()


def get_prompt_gate() -> PromptGate:
    return _GATE
