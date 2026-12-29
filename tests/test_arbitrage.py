import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import arbitrage


def row(**overrides):
    base = {
        "item_id": 13463,
        "name": "Dreamfoil",
        "min_buyout": 3800,
        "market_value": 4000,
        "median": 4200,
        "quantity": 1000,
        "auctions": 50,
        "change_24h_pct": 0.0,
        "sold_per_day": 5000.0,
        "sale_rate": 0.8,
        "avg_sale": 4100,
    }
    base.update(overrides)
    return base


def test_neutral_cut_eats_small_gap():
    route = arbitrage.evaluate_route(
        row(market_value=3894),
        row(market_value=3840),
        "alliance_to_neutral",
        0.15,
    )
    assert route["profit_per_unit"] < 0
    assert route["verdict"] == "FAIL"


def test_clean_route_passes():
    route = arbitrage.evaluate_route(
        row(market_value=1000, median=1100, avg_sale=1500),
        row(market_value=2000, median=2100),
        "neutral_to_alliance",
        0.05,
    )
    assert route["margin"] > 0.15
    assert route["verdict"] == "PASS"


def test_linen_style_anomaly_is_verify():
    route = arbitrage.evaluate_route(
        row(market_value=30, median=35, avg_sale=23),
        row(market_value=44, median=100),
        "neutral_to_alliance",
        0.05,
    )
    assert route["margin"] > 0.15
    assert route["verdict"] == "VERIFY"


def test_build_routes_both_directions_plain_only():
    alliance = {"rows": {(13463, ""): row(), (13463, "bear"): row()}}
    neutral = {"rows": {(13463, ""): row(market_value=6000)}}

    routes = arbitrage.build_routes(alliance, neutral)

    assert len(routes) == 2
    assert {route["route"] for route in routes} == {
        "alliance_to_neutral",
        "neutral_to_alliance",
    }