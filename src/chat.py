"""Terminal chat loop with tool calling over live market data."""

import json
from pathlib import Path

import model_client
import prompts
import tools

PACKET_PATH = Path("data") / "latest_packet.json"
MAX_TOOL_STEPS = 5


def load_packet() -> dict | None:
    if not PACKET_PATH.exists():
        return None
    return json.loads(PACKET_PATH.read_text(encoding="utf-8"))


def run_agent_turn(client, packet, history: list[dict]) -> str:
    for _step in range(MAX_TOOL_STEPS):
        response = client.chat_with_tools(
            prompts.build_messages(packet, history),
            tools=tools.TOOL_SCHEMAS,
        )
        if not response.tool_calls:
            history.append({"role": "assistant", "content": response.content})
            return response.content

        history.append(
            response.raw_message
            or {"role": "assistant", "content": response.content}
        )
        for call in response.tool_calls:
            print(f"[tool] {call.name}({call.arguments})")
            result = tools.execute_tool(call.name, call.arguments)
            history.append(
                {"role": "tool", "content": json.dumps(result)}
            )

    fallback = "I hit the tool-step limit for that question. Try asking more narrowly."
    history.append({"role": "assistant", "content": fallback})
    return fallback


def main() -> None:
    client = model_client.get_model_client()
    packet = load_packet()
    history: list[dict] = []

    if packet:
        item = packet.get("item", {})
        print(f"Loaded packet: {item.get('name')} (id {item.get('id')})")
    print("Ask about the market, or /quit to exit.")

    while True:
        user_text = input("\nyou> ").strip()
        if not user_text:
            continue
        if user_text.lower() in {"/quit", "/exit", "quit", "exit"}:
            break

        history.append({"role": "user", "content": user_text})
        reply = run_agent_turn(client, packet, history)
        print(f"\nmodel> {reply}")


if __name__ == "__main__":
    main()