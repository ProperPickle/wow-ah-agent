"""Terminal chat loop with tool calling over live market data."""

import json

import model_client
import prompts
import tools

MAX_TOOL_STEPS = 5


def run_agent_turn(client, history: list[dict]) -> str:
    for _step in range(MAX_TOOL_STEPS):
        response = client.chat_with_tools(
            prompts.build_messages(None, history),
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
    history: list[dict] = []

    print("Ask about the market, or /quit to exit.")

    while True:
        user_text = input("\nyou> ").strip()
        if not user_text:
            continue
        if user_text.lower() in {"/quit", "/exit", "quit", "exit"}:
            break

        history.append({"role": "user", "content": user_text})
        reply = run_agent_turn(client, history)
        print(f"\nmodel> {reply}")


if __name__ == "__main__":
    main()