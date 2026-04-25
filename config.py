from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass
class Config:
    default_profile: str
    host: str
    port: int
    examples_dir: str
    model_path: str
    device: str
    api_base: str
    api_key: str
    api_model: str


def load_config() -> Config:
    return Config(
        default_profile=os.getenv("XGUARD_PROMPT_PROFILE", "publish_guard"),
        host=os.getenv("XGUARD_HOST", "0.0.0.0"),
        port=int(os.getenv("XGUARD_PORT", "7862")),
        examples_dir=os.getenv("XGUARD_EXAMPLES_DIR", "examples"),
        model_path=os.getenv("XGUARD_MODEL_PATH", "Alibaba-AAIG/YuFeng-XGuard-Reason-0.6B"),
        device=os.getenv("XGUARD_DEVICE", "auto"),
        api_base=os.getenv("XGUARD_API_BASE", "https://ms-ens-d56d356a-7293.api-inference.modelscope.cn/v1"),
        api_key=os.getenv("MODELSCOPE_ACCESS_TOKEN", os.getenv("XGUARD_API_KEY", "")),
        api_model=os.getenv("XGUARD_API_MODEL", "Alibaba-AAIG/YuFeng-XGuard-Reason-0.6B"),
    )
