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
    history = [{"role": "user", "content": "What looks good?"}]

    reply = chat.run_agent_turn(FakeClient(), None, history)

    assert "Thorium Ore" in reply
    assert any(m["role"] == "tool" for m in history)
    assert history[-1]["role"] == "assistant"