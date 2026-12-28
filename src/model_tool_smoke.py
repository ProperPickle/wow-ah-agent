"""Check that the model requests a tool when it needs fresh data."""

import model_client
import tools


def main() -> None:
    client = model_client.get_model_client()
    response = client.chat_with_tools(
        [
            {
                "role": "system",
                "content": "You are an auction-house advisor. Use tools for "
                "current market data; never invent prices.",
            },
            {"role": "user", "content": "What are the top 5 candidates right now?"},
        ],
        tools=tools.TOOL_SCHEMAS,
    )
    print("content:", response.content)
    print("tool_calls:", response.tool_calls)


if __name__ == "__main__":
    main()