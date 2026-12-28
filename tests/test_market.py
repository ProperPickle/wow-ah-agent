import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import market


def test_scan_market_picks_top_pass(monkeypatch):
    deals = [
        {"item": {"id": 1, "name": "Trap"}, "minBuyout": 100, "median": 100,
         "quantity": 10, "salesPerDay": 100},
        {"item": {"id": 2, "name": "Good"}, "minBuyout": 100, "median": 200,
         "quantity": 10, "salesPerDay": 100},
    ]
    monkeypatch.setattr(
        market.ahledger, "get_deals",
        lambda *args, **kwargs: {"deals": deals, "pricesAsOf": "t"},
    )

    scan = market.scan_market()

    assert scan["candidate"]["item"]["name"] == "Good"
    assert len(scan["qualified"]) == 1