from __future__ import annotations
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class AISettings:
    provider: str = os.getenv("AI_PROVIDER", "nemotron").lower()
    api_key: str = os.getenv("NVIDIA_API_KEY", "")
    base_url: str = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
    model: str = os.getenv("NVIDIA_MODEL", "nvidia/nemotron-3-ultra-550b-a55b")
    timeout_seconds: float = float(os.getenv("NVIDIA_TIMEOUT_SECONDS", "90"))
    enabled: bool = os.getenv("NEMOTRON_ENABLED", "1").lower() in {"1", "true", "yes"}

    @property
    def configured(self) -> bool:
        return self.enabled and self.provider == "nemotron" and bool(self.api_key)


settings = AISettings()
