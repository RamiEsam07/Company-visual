"""Optional live NIM smoke test.

Run explicitly with: NVIDIA_API_KEY=... pytest -q tests/test_nemotron_live.py
"""
import os
import pytest

from modules.ai.providers import NemotronProvider


@pytest.mark.skipif(not os.getenv("NVIDIA_API_KEY"), reason="NVIDIA_API_KEY is not set")
def test_live_nemotron_selects_an_erp_tool():
    provider = NemotronProvider()
    tools = [{
        "type": "function",
        "function": {
            "name": "get_purchase_order",
            "description": "Read a purchase order",
            "parameters": {
                "type": "object",
                "properties": {"purchase_order_id": {"type": "integer"}},
                "required": ["purchase_order_id"],
            },
        },
    }]
    response = provider.decide(
        system_prompt="Select exactly one tool. Do not execute it.",
        user_prompt="Read purchase order 42 status.",
        tools=tools,
    )
    assert response.choices[0].message.tool_calls
    assert response.choices[0].message.tool_calls[0].function.name == "get_purchase_order"
