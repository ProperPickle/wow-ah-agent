import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import tools


def test_execute_tool_rejects_unknown():
    assert "error" in tools.execute_tool("buy_item", {})


def test_execute_tool_validates_limit():
    assert "error" in tools.execute_tool("get_top_candidates", {"limit": 999})
    assert "error" in tools.execute_tool("get_top_candidates", {"limit": "5"})


def test_execute_tool_validates_item_id():
    assert "error" in tools.execute_tool("get_item_packet", {})
    assert "error" in tools.execute_tool("get_item_packet", {"item_id": -1})


def test_get_top_candidates_shape(monkeypatch):
    fake_scan = {
        "data": {"pricesAsOf": "t"},
        "ranked": [
            {"item": {"id": 2, "name": "Good"}, "minBuyout": 100,
             "median": 200, "quantity": 10, "salesPerDay": 100}
        ],
        "qualified": [1],
        "watch": [],
        "verify": [],
    }
    monkeypatch.setattr(tools.market, "scan_market", lambda: fake_scan)

    result = tools.execute_tool("get_top_candidates", {"limit": 5})

    assert result["candidates"][0]["name"] == "Good"
    assert result["candidates"][0]["rule_verdict"] == "PASS"

def test_execute_tool_validates_search_query():
    assert "error" in tools.execute_tool("search_items", {})
    assert "error" in tools.execute_tool("search_items", {"query": "  "})
    assert "error" in tools.execute_tool("search_items", {"query": 123})