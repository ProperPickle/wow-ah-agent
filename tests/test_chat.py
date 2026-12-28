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
        lambda name, args: {
            "prices_as_of": "t",
            "candidates": [
                {
                    "item_id": 10620,
                    "name": "Thorium Ore",
                    "rule_verdict": "PASS",
                    "buy_copper": 900,
                    "median_copper": 1495,
                    "margin": 0.578,
                    "sales_per_day": 15732.3,
                    "quantity": 7382,
                }
            ],
        },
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

def test_render_candidates_lists_all_rows():
    result = {
        "prices_as_of": "t",
        "candidates": [
            {"item_id": 1, "name": "A", "rule_verdict": "PASS",
             "buy_copper": 100, "median_copper": 200, "margin": 0.9,
             "sales_per_day": 1000.0, "quantity": 50},
            {"item_id": 2, "name": "B", "rule_verdict": "FAIL",
             "buy_copper": 100, "median_copper": 110, "margin": 0.045,
             "sales_per_day": 500.0, "quantity": 20},
        ],
    }
    text = chat.render_candidates(result)
    assert "1. A" in text
    assert "2. B" in text

PACKET = {
    "snapshot": {
        "breakeven_sell_copper": 1053,
        "max_buy_copper_for_15pct_margin": 1365,
    }
}


def test_validate_answer_flags_raw_copper_and_wrong_invalidation():
    answer = "Max buy 1365c. Invalidation: median falls below 1812c."
    problems = chat.validate_answer(answer, PACKET)
    assert len(problems) == 2


def test_validate_answer_accepts_exact_invalidation():
    breakeven = chat.copper_to_gold(1053)
    max_buy = chat.copper_to_gold(1365)
    answer = (
        f"Invalidation: median falls below {breakeven} "
        f"or buy price rises above {max_buy}."
    )
    assert chat.validate_answer(answer, PACKET) == []

FAKE_ITEMS = [
    {"item_id": 13463, "name": "Dreamfoil",
     "item_class": "trade-goods", "subclass": "Herb"},
    {"item_id": 236656, "name": "Frozen Rune",
     "item_class": "trade-goods", "subclass": "Trade Goods"},
    {"item_id": 22682, "name": "Frozen Rune",
     "item_class": "trade-goods", "subclass": "Other"},
]


def test_route_item_name_exact(monkeypatch):
    monkeypatch.setattr(chat.item_index, "load_items", lambda: FAKE_ITEMS)
    calls = chat.route_user_request("Judge Dreamfoil for me")
    assert calls[0].name == "get_item_packet"
    assert calls[0].arguments == {"item_id": 13463}


def test_route_item_name_ambiguous(monkeypatch):
    monkeypatch.setattr(chat.item_index, "load_items", lambda: FAKE_ITEMS)
    calls = chat.route_user_request("Judge Frozen Rune")
    assert calls[0].name == "search_items"
    assert calls[0].arguments == {"query": "Frozen Rune"}


def test_extract_item_name():
    assert chat.extract_item_name("What about Runecloth?") == "Runecloth"
    assert chat.extract_item_name("What looks good?") is None