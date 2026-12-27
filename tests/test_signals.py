import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from signals import index_signals, summarize_signal


def test_index_signals_by_item_id():
    rows = [
        {"item": {"id": 4338, "name": "Mageweave Cloth"}},
        {"item": {"id": 13463, "name": "Dreamfoil"}},
        {"item": {}},
    ]
    indexed = index_signals(rows)
    assert indexed[4338]["item"]["name"] == "Mageweave Cloth"
    assert indexed[13463]["item"]["name"] == "Dreamfoil"
    assert len(indexed) == 2


def test_summarize_signal_falling():
    row = {
        "item": {"id": 4338},
        "fires": 10,
        "wins": 7,
        "hitRate": 0.7,
        "firingNow": False,
        "fallingNow": True,
        "tested": True,
        "median": 437,
        "base": 581,
        "listed": 5139,
        "perDay": 23783.9,
    }
    summary = summarize_signal(row)
    assert summary["present"] is True
    assert summary["state"] == "falling"
    assert summary["hit_rate"] == 0.7


def test_summarize_signal_missing():
    assert summarize_signal(None) == {"present": False}