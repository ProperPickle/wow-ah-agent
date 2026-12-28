import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from prompts import build_messages


def test_build_messages_includes_packet_and_history():
    packet = {"item": {"id": 4338, "name": "Mageweave Cloth"}}
    history = [{"role": "user", "content": "Judge this packet."}]

    messages = build_messages(packet, history)

    assert messages[0]["role"] == "system"
    assert "Mageweave Cloth" in messages[1]["content"]
    assert messages[-1] == history[0]


def test_build_messages_without_packet():
    messages = build_messages(None, [])

    assert len(messages) == 1
    assert messages[0]["role"] == "system"