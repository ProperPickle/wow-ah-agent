"""Alliance <-> neutral arbitrage routes from Umbral house tables.

Prices are copper per unit. Buy and sell prices use market value
(average of the cheapest 15% of units), not the single lowest
listing, so a route has to work in some size. Deposits are not
included yet; they depend on vendor price and listing duration.
"""

import config

MIN_MARGIN = 0.15
VERIFY_MARGIN = 1.00
MIN_QUANTITY = 20
MIN_AUCTIONS = 5
MIN_SALES_PER_DAY = 10
CAPTURE_RATE = 0.01
MAX_UNITS_PER_DAY = 200


def _is_anomalous(destination: dict, avg_sale) -> bool:
    sell_price = destination.get("market_value") or 0
    median = destination.get("median") or 0
    if avg_sale and sell_price > 1.75 * avg_sale:
        return True
    return sell_price > 0 and median > 4 * sell_price


def classify_route(route: dict) -> str:
    if route["margin"] > VERIFY_MARGIN or route["anomalous"]:
        return "VERIFY"
    if route["margin"] < MIN_MARGIN:
        return "FAIL"
    if (
        route["source_quantity"] >= MIN_QUANTITY
        and route["destination_quantity"] >= MIN_QUANTITY
        and route["destination_auctions"] >= MIN_AUCTIONS
        and (route["sold_per_day"] or 0) >= MIN_SALES_PER_DAY
    ):
        return "PASS"
    return "WATCH"


def evaluate_route(
    source: dict,
    destination: dict,
    route_name: str,
    house_cut: float,
) -> dict | None:
    buy_price = source.get("market_value")
    sell_price = destination.get("market_value")
    if not buy_price or not sell_price:
        return None

    net_sell = sell_price * (1 - house_cut)
    profit = net_sell - buy_price
    margin = profit / buy_price
    sold_per_day = source.get("sold_per_day")

    expected_units = min(
        MAX_UNITS_PER_DAY,
        source.get("quantity") or 0,
        destination.get("quantity") or 0,
        (sold_per_day or 0) * CAPTURE_RATE,
    )

    route = {
        "item_id": source["item_id"],
        "name": source.get("name") or destination.get("name"),
        "route": route_name,
        "house_cut": house_cut,
        "buy_price": buy_price,
        "buy_min": source.get("min_buyout"),
        "sell_price": sell_price,
        "sell_min": destination.get("min_buyout"),
        "net_sell": net_sell,
        "profit_per_unit": profit,
        "margin": margin,
        "breakeven_sell": buy_price / (1 - house_cut),
        "max_buy_for_15pct": net_sell / 1.15,
        "source_quantity": source.get("quantity") or 0,
        "destination_quantity": destination.get("quantity") or 0,
        "destination_auctions": destination.get("auctions") or 0,
        "sold_per_day": sold_per_day,
        "sale_rate": source.get("sale_rate"),
        "avg_sale": source.get("avg_sale"),
        "source_change_24h_pct": source.get("change_24h_pct"),
        "destination_change_24h_pct": destination.get(
            "change_24h_pct"
        ),
        "anomalous": _is_anomalous(
            destination,
            source.get("avg_sale"),
        ),
        "expected_units_per_day": expected_units,
        "expected_daily_profit": profit * expected_units,
    }
    route["verdict"] = classify_route(route)
    return route


def build_routes(alliance: dict, neutral: dict) -> list[dict]:
    """Both directions for plain items listed on both houses."""
    routes = []
    alliance_rows = alliance["rows"]
    neutral_rows = neutral["rows"]

    for key, alliance_row in alliance_rows.items():
        if key[1] != "":
            continue
        neutral_row = neutral_rows.get(key)
        if neutral_row is None:
            continue

        for route in (
            evaluate_route(
                alliance_row,
                neutral_row,
                "alliance_to_neutral",
                config.NEUTRAL_HOUSE_CUT,
            ),
            evaluate_route(
                neutral_row,
                alliance_row,
                "neutral_to_alliance",
                config.HOUSE_CUT,
            ),
        ):
            if route is not None:
                routes.append(route)

    return sorted(
        routes,
        key=lambda route: route["expected_daily_profit"],
        reverse=True,
    )