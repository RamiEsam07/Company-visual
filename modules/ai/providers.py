from __future__ import annotations
import json
from typing import Any

from modules.ai.config import AISettings, settings


class AIProviderError(RuntimeError):
    pass


class NemotronProvider:
    """NVIDIA NIM client; never executes ERP actions by itself."""
    def __init__(self, config: AISettings = settings):
        self.config = config
        self._client = None

    def _client_or_raise(self):
        if not self.config.configured:
            raise AIProviderError("Nemotron is not configured: set NVIDIA_API_KEY and NEMOTRON_ENABLED=1")
        if self._client is None:
            try:
                from openai import OpenAI
            except ImportError as exc:
                raise AIProviderError("Install the openai package to use NVIDIA NIM") from exc
            self._client = OpenAI(
                api_key=self.config.api_key,
                base_url=self.config.base_url,
                timeout=self.config.timeout_seconds,
            )
        return self._client

    def decide(self, *, system_prompt: str, user_prompt: str, tools: list[dict[str, Any]]):
        client = self._client_or_raise()
        return client.chat.completions.create(
            model=self.config.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            tools=tools,
            tool_choice="required",
            temperature=0.1,
            top_p=0.95,
            max_tokens=1200,
            extra_body={"chat_template_kwargs": {"enable_thinking": True, "force_nonempty_content": True}},
        )

    def summarize_tool_result(self, *, system_prompt: str, user_prompt: str, tool_name: str, result: dict[str, Any]):
        client = self._client_or_raise()
        return client.chat.completions.create(
            model=self.config.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
                {"role": "tool", "tool_call_id": "erp-action", "name": tool_name,
                 "content": json.dumps(result, ensure_ascii=False, default=str)},
            ],
            temperature=0.1,
            top_p=0.95,
            max_tokens=600,
            extra_body={"chat_template_kwargs": {"enable_thinking": False, "force_nonempty_content": True}},
        )
