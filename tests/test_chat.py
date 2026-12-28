import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import chat
from model_client import ModelResponse, ToolCall


class FakeClient:
    def __init__(self):
        self.calls = 0

    def chat_with_tools(self, messages, tools):
        self.calls += 1
        if self.calls == 1:
            return ModelResponse(
                content="",
                tool_calls=[ToolCall("get_top_candidates", {"limit": 5})],
                raw_message={"role": "assistant", "content": "",
                             "tool_calls": [{"function": {
                                 "name": "get_top_candidates",
                                 "arguments": {"limit": 5}}}]},
            )
        return ModelResponse(content="Thorium Ore leads, but trend is falling.")


def test_agent_turn_executes_tool_then_answers(monkeypatch):
    monkeypatch.setattr(
        chat.tools, "execute_tool",
        lambda name, args: {"candidates": [{"name": "Thorium Ore"}]},
    )
    history = []

    reply = chat.run_agent_turn(FakeClient(), history, "What looks good?")

    assert "Thorium Ore" in reply
    assert any(m["role"] == "tool" for m in history)
    assert history[-1]["role"] == "assistant"

def test_route_item_id():
    calls = chat.route_user_request("Judge item 13463 for me.")
    assert calls[0].name == "get_item_packet"
    assert calls[0].arguments == {"item_id": 13463}


def test_route_top_candidates():
    calls = chat.route_user_request("What are the top 5 candidates right now?")
    assert calls[0].name == "get_top_candidates"
    assert calls[0].arguments == {"limit": 5}