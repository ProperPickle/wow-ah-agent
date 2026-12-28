"""One-shot check that the configured model answers."""

import model_client


def main() -> None:
    client = model_client.get_model_client()
    reply = client.chat(
        [
            {"role": "system", "content": "You are a concise assistant."},
            {"role": "user", "content": "Say hello and name one WoW profession."},
        ]
    )
    print(reply)


if __name__ == "__main__":
    main()