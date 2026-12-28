"""Terminal chat loop over the latest opportunity packet."""

import json
from pathlib import Path

import model_client
import prompts

PACKET_PATH = Path("data") / "latest_packet.json"


def load_packet() -> dict | None:
    if not PACKET_PATH.exists():
        return None
    return json.loads(PACKET_PATH.read_text(encoding="utf-8"))


def main() -> None:
    client = model_client.get_model_client()
    packet = load_packet()
    history: list[dict] = []

    if packet:
        item = packet.get("item", {})
        print(f"Loaded packet: {item.get('name')} (id {item.get('id')})")
    else:
        print("No packet found. Run python src/main.py first for market context.")
    print("Ask about the packet, or /quit to exit.")

    while True:
        user_text = input("\nyou> ").strip()
        if not user_text:
            continue
        if user_text.lower() in {"/quit", "/exit", "quit", "exit"}:
            break

        history.append({"role": "user", "content": user_text})
        reply = client.chat(prompts.build_messages(packet, history))
        history.append({"role": "assistant", "content": reply})
        print(f"\nmodel> {reply}")


if __name__ == "__main__":
    main()