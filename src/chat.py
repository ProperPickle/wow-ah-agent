"""Terminal chat loop with tool calling over live market data."""

import json
import re

import model_client
from model_client import ToolCall
from strategies import copper_to_gold
import prompts
import tools
import item_index

MAX_TOOL_STEPS = 5


def run_agent_turn(client, history: list[dict], user_text: str) -> str:
    history.append({"role": "user", "content": user_text})
    executed = []
    last_packet = None

    for call in route_user_request(user_text):
        result = _append_tool_result(history, call)
        executed.append(call.name)
        if call.name == "get_item_packet" and "snapshot" in result:
            last_packet = result

    wants_recommendation = any(
        word in user_text.lower()
        for word in ("paper-buy", "paper buy", "recommend", "should i buy")
    )
    correction_sent = False
    answer_correction_sent = False

    for _step in range(MAX_TOOL_STEPS):
        response = client.chat_with_tools(
            prompts.build_messages(None, history),
            tools=tools.TOOL_SCHEMAS,
        )
        if response.tool_calls:
            history.append(
                response.raw_message
                or {"role": "assistant", "content": response.content}
            )
            for call in response.tool_calls:
                print(f"[tool] {call.name}({call.arguments})")
                result = tools.execute_tool(call.name, call.arguments)
                _print_tool_facts(call, result)
                executed.append(call.name)
                if call.name == "get_item_packet" and "snapshot" in result:
                    last_packet = result
                history.append({"role": "tool", "content": json.dumps(result)})
            continue

        if (
            wants_recommendation
            and "get_item_packet" not in executed
            and not correction_sent
        ):
            correction_sent = True
            history.append(
                {
                    "role": "user",
                    "content": (
                        "Correction: before recommending a paper-buy, call "
                        "get_item_packet for your chosen candidate and judge "
                        "from that packet. Do not invent trend, signal, or "
                        "price levels."
                    ),
                }
            )
            continue

        if last_packet is not None and not answer_correction_sent:
            problems = validate_answer(response.content, last_packet)
            if problems:
                answer_correction_sent = True
                history.append(
                    {"role": "assistant", "content": response.content}
                )
                history.append(
                    {
                        "role": "user",
                        "content": (
                            "Correction: rewrite your answer fixing these "
                            "problems: " + " ".join(problems)
                        ),
                    }
                )
                continue

        history.append({"role": "assistant", "content": response.content})
        return response.content

    fallback = "I hit the tool-step limit for that question. Try asking more narrowly."
    history.append({"role": "assistant", "content": fallback})
    return fallback

def route_user_request(user_text: str) -> list[ToolCall]:
    text = user_text.lower()

    item_match = re.search(r"\bitem\s+(\d+)\b", text)
    if item_match:
        return [ToolCall("get_item_packet", {"item_id": int(item_match.group(1))})]

    item_name = extract_item_name(user_text)
    if item_name:
        items = item_index.load_items()
        matches = item_index.search_items(item_name, items, limit=10)
        exact = [
            row for row in matches
            if item_index.normalize_name(row["name"])
            == item_index.normalize_name(item_name)
        ]
        if len(exact) == 1:
            return [
                ToolCall(
                    "get_item_packet",
                    {"item_id": exact[0]["item_id"]},
                )
            ]
        return [ToolCall("search_items", {"query": item_name})]

    if "top" in text and "candidate" in text:
        limit_match = re.search(r"\btop\s+(\d+)\b", text)
        limit = int(limit_match.group(1)) if limit_match else 5
        return [ToolCall("get_top_candidates", {"limit": limit})]

    return []

_NAME_PATTERNS = [
    r"^judge\s+(.+?)(?:\s+for me)?[?.!]?$",
    r"^what about\s+(.+?)[?.!]?$",
    r"^how is\s+(.+?)(?:\s+doing)?[?.!]?$",
    r"^(?:what(?:'s| is) the price of|price of)\s+(.+?)[?.!]?$",
    r"^should i buy\s+(.+?)[?.!]?$",
]


def extract_item_name(user_text: str) -> str | None:
    text = user_text.strip()
    for pattern in _NAME_PATTERNS:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            name = match.group(1).strip()
            if name and not name.lower().startswith("item "):
                return name
    return None

def _append_tool_result(history, call):
    print(f"[tool] {call.name}({call.arguments})")
    result = tools.execute_tool(call.name, call.arguments)
    _print_tool_facts(call, result)
    history.append(
        {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {"function": {"name": call.name, "arguments": call.arguments}}
            ],
        }
    )
    history.append({"role": "tool", "content": json.dumps(result)})
    return result

def render_search_results(result: dict) -> str:
    lines = [f"Item matches for {result.get('query')!r}:"]
    for row in result.get("matches", []):
        lines.append(
            f"  {row['item_id']} {row['name']} "
            f"({row['item_class']}/{row['subclass']})"
        )
    if len(lines) == 1:
        lines.append("  no matches")
    return "\n".join(lines)

def render_candidates(result: dict) -> str:
    lines = [
        f"Candidates (prices as of {result.get('prices_as_of')}):"
    ]
    for i, row in enumerate(result.get("candidates", []), start=1):
        margin = row.get("margin")
        margin_text = f"{margin:.1%}" if margin is not None else "?"
        lines.append(
            f"{i}. {row['name']} (id {row['item_id']}) "
            f"{row['rule_verdict']} buy {copper_to_gold(row['buy_copper'])} "
            f"median {copper_to_gold(row['median_copper'])} "
            f"margin {margin_text} sales/day {row['sales_per_day']:,.1f} "
            f"qty {row['quantity']:,}"
        )
    return "\n".join(lines)


def render_packet_summary(packet: dict) -> str:
    item = packet.get("item", {})
    snap = packet.get("snapshot", {})
    trend = packet.get("trend", {})
    signal = packet.get("signal", {})
    margin = snap.get("margin")
    margin_text = f"{margin:.1%}" if margin is not None else "?"
    return (
        f"Packet: {item.get('name')} (id {item.get('id')}) "
        f"{snap.get('rule_verdict')} margin {margin_text}\n"
        f"  buy {copper_to_gold(snap.get('buy_copper'))} "
        f"median {copper_to_gold(snap.get('median_copper'))} "
        f"median30d {copper_to_gold(snap.get('median_30d_copper'))}\n"
        f"  breakeven {copper_to_gold(snap.get('breakeven_sell_copper'))} "
        f"max buy {copper_to_gold(snap.get('max_buy_copper_for_15pct_margin'))}\n"
        f"  trend {trend.get('verdict')} "
        f"median change {trend.get('median_change', 0):.1%} "
        f"recent {trend.get('recent_vs_prior_median', 0):.1%} "
        f"qty change {trend.get('quantity_change', 0):.1%}\n"
        f"  signal present={signal.get('present')} "
        f"state={signal.get('state')}"
    )

def _print_tool_facts(call, result) -> None:
    if call.name == "get_top_candidates" and "candidates" in result:
        print(render_candidates(result))
    elif call.name == "get_item_packet" and "snapshot" in result:
        print(render_packet_summary(result))
    elif call.name == "search_items" and "matches" in result:
        print(render_search_results(result))

def validate_answer(answer: str, packet: dict) -> list[str]:
    snap = packet.get("snapshot", {})
    problems = []

    if re.search(r"\b\d{3,}c\b", answer):
        problems.append("Prices must be written as gold/silver/copper, "
                        "not raw copper like 1365c.")

    breakeven = copper_to_gold(snap.get("breakeven_sell_copper"))
    max_buy = copper_to_gold(snap.get("max_buy_copper_for_15pct_margin"))
    required = (
        f"Invalidation: median falls below {breakeven} "
        f"or buy price rises above {max_buy}."
    )
    if required.lower() not in answer.lower():
        problems.append(f"Invalidation must read exactly: {required}")

    return problems

def main() -> None:
    client = model_client.get_model_client()
    history: list[dict] = []
    print("Ask about the market, or /quit to exit.")

    while True:
        user_text = input("\nyou> ").strip()
        if not user_text:
            continue
        if user_text.lower() in {"/quit", "/exit", "quit", "exit"}:
            break
        reply = run_agent_turn(client, history, user_text)
        print(f"\nmodel> {reply}")


if __name__ == "__main__":
    main()