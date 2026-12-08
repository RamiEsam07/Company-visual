#!/usr/bin/env python3
"""Stream a plain-text response from Nemotron through NVIDIA NIM."""
from __future__ import annotations

import os
import sys

from openai import OpenAI


def main() -> int:
    api_key = os.getenv("NVIDIA_API_KEY")
    if not api_key:
        print("Missing NVIDIA_API_KEY. Set it before running this file.", file=sys.stderr)
        print('Example: export NVIDIA_API_KEY="nvapi-..."', file=sys.stderr)
        return 2

    client = OpenAI(
        base_url=os.getenv(
            "NVIDIA_BASE_URL",
            "https://integrate.api.nvidia.com/v1",
        ),
        api_key=api_key,
        timeout=float(os.getenv("NVIDIA_TIMEOUT_SECONDS", "90")),
    )

    completion = client.chat.completions.create(
        model=os.getenv(
            "NVIDIA_MODEL",
            "nvidia/nemotron-3-ultra-550b-a55b",
        ),
        messages=[
            {
                "role": "user",
                "content": "Write a limerick about the wonders of GPU computing.",
            }
        ],
        temperature=1,
        top_p=0.95,
        max_tokens=8192,
        extra_body={"chat_template_kwargs": {"enable_thinking": True}},
        stream=True,
    )

    for chunk in completion:
        if not chunk.choices:
            continue
        delta = chunk.choices[0].delta
        reasoning = getattr(delta, "reasoning_content", None)
        if reasoning:
            print(reasoning, end="", flush=True)
        if delta.content is not None:
            print(delta.content, end="", flush=True)

    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
