"""Terminal chat loop with tool calling over live market data."""

import json
import re

import model_client
from model_client import ToolCall
import prompts
import tools

MAX_TOOL_STEPS = 5


def run_agent_turn(client, history: list[dict], user_text: str) -> str:
    history.append({"role": "user", "content": user_text})
    executed = []

    for call in route_user_request(user_text):
        _append_tool_result(history, call)
        executed.append(call.name)

    wants_recommendation = any(
        word in user_text.lower()
        for word in ("paper-buy", "paper buy", "recommend", "should i buy")
    )
    correction_sent = False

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
                executed.append(call.name)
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

    if "top" in text and "candidate" in text:
        limit_match = re.search(r"\btop\s+(\d+)\b", text)
        limit = int(limit_match.group(1)) if limit_match else 5
        return [ToolCall("get_top_candidates", {"limit": limit})]

    return []

def _append_tool_result(history, call):
    print(f"[tool] {call.name}({call.arguments})")
    result = tools.execute_tool(call.name, call.arguments)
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