"""Read-only tools the model may request. Python validates and executes."""

import market
import strategies
import item_index

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "get_top_candidates",
            "description": (
                "Scan the auction house now and return the top ranked "
                "candidates with rule verdict, margin, sales/day, quantity, "
                "and expected daily profit. Use for 'what looks good?' "
                "questions."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "How many candidates, 1 to 10.",
                    }
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_item_packet",
            "description": (
                "Build a fresh opportunity packet for one item by numeric "
                "item ID: snapshot prices, margin, trend summary and "
                "verdict, signal state, and timestamps. Use before judging "
                "a specific item."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "item_id": {
                        "type": "integer",
                        "description": "Numeric WoW item ID, e.g. 13463.",
                    }
                },
                "required": ["item_id"],
            },
        },
    },
    {
    "type": "function",
    "function": {
        "name": "search_items",
        "description": (
            "Find item IDs by item name. Use when the user names an "
            "item instead of giving an ID, then call get_item_packet "
            "with the matching item_id. If multiple exact matches "
            "return, ask which one instead of guessing."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Item name or part of it, e.g. Dreamfoil.",
                }
            },
            "required": ["query"],
        },
    },
},
]


def _get_top_candidates(limit: int = 5) -> dict:
    scan = market.scan_market()
    rows = []
    for deal in scan["ranked"][:limit]:
        rows.append(
            {
                "item_id": deal["item"]["id"],
                "name": deal["item"]["name"],
                "rule_verdict": strategies.classify(deal),
                "buy_copper": deal.get("minBuyout"),
                "median_copper": deal.get("median"),
                "margin": strategies.deal_margin(deal),
                "sales_per_day": deal.get("salesPerDay"),
                "quantity": deal.get("quantity"),
                "expected_daily_profit_copper": (
                    strategies.expected_daily_profit_copper(deal)
                ),
            }
        )
    return {
        "prices_as_of": scan["data"].get("pricesAsOf"),
        "qualified": len(scan["qualified"]),
        "watch": len(scan["watch"]),
        "verify": len(scan["verify"]),
        "candidates": rows,
    }


def _get_item_packet(item_id: int) -> dict:
    return market.build_packet_for_item(item_id)

def _search_items(query: str) -> dict:
    items = item_index.load_items()
    return {
        "query": query,
        "matches": item_index.search_items(query, items, limit=10),
    }

_HANDLERS = {
    "get_top_candidates": _get_top_candidates,
    "get_item_packet": _get_item_packet,
    "search_items": _search_items
}


def execute_tool(name: str, arguments: dict) -> dict:
    if name not in _HANDLERS:
        return {"error": f"Unknown tool: {name}"}
    if not isinstance(arguments, dict):
        return {"error": "Tool arguments must be an object."}

    if name == "get_top_candidates":
        limit = arguments.get("limit", 5)
        if isinstance(limit, bool) or not isinstance(limit, int):
            return {"error": "limit must be an integer."}
        if not 1 <= limit <= 10:
            return {"error": "limit must be between 1 and 10."}
        return _HANDLERS[name](limit=limit)

    if name == "get_item_packet":
        item_id = arguments.get("item_id")
        if isinstance(item_id, bool) or not isinstance(item_id, int):
            return {"error": "item_id must be an integer."}
        if item_id <= 0:
            return {"error": "item_id must be positive."}
        return _HANDLERS[name](item_id=item_id)
    
    if name == "search_items":
        query = arguments.get("query")
        if not isinstance(query, str) or not query.strip():
            return {"error": "query must be a non-empty string."}
        if len(query) > 100:
            return {"error": "query must be 100 characters or fewer."}
        return _HANDLERS[name](query=query.strip())

    return {"error": f"Unhandled tool: {name}"}