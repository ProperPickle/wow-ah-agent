import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from opportunities import build_opportunity_packet


def test_build_opportunity_packet_rugged_leather_shape():
    deal = {
        "item": {"id": 8170, "name": "Rugged Leather", "quality": "COMMON"},
        "minBuyout": 1000,
        "median": 1688,
        "median30d": 1528,
        "quantity": 4850,
        "salesPerDay": 21600.1,
        "observedAt": "2026-12-27T19:39:57.000Z",
    }
    trend_summary = {
        "points": 147,
        "median_change": 0.193,
        "min_change": -0.091,
        "quantity_change": -0.137,
        "recent_vs_prior_median": -0.194,
        "volatility": 0.73,
        "last_spread": 0.344,
    }

    packet = build_opportunity_packet(
        deal,
        trend_summary,
        {"present": False},
        prices_as_of="2026-12-27T19:39:57.000Z",
    )

    assert packet["item"]["id"] == 8170
    assert packet["snapshot"]["rule_verdict"] == "PASS"
    assert packet["snapshot"]["buy_copper"] == 1000
    assert packet["trend"]["verdict"] == "mixed"
    assert packet["signal"] == {"present": False}
    assert packet["timestamps"]["prices_as_of"] == "2026-12-27T19:39:57.000Z"
    assert packet["snapshot"]["breakeven_sell_copper"] == 1053
    assert packet["snapshot"]["max_buy_copper_for_15pct_margin"] == 1394
    assert abs(packet["snapshot"]["median_vs_30d"] - 0.1047) < 0.001