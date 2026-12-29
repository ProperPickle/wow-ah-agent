"""Fetch Alliance and neutral house tables and report the overlap."""

import config
import umbral
import arbitrage
import strategies


def describe(label: str, payload: dict, table: dict) -> None:
    rows = table["rows"]
    plain = [key for key in rows if key[1] == ""]
    print(f"{label}:")
    print(f"  payload keys: {sorted(payload.keys())}")
    print(f"  updated: {table['updated']}  scanned: {table['scanned']}")
    print(f"  rows: {len(rows)}  plain items: {len(plain)}")


def main() -> None:
    houses = umbral.get_houses()
    ruleset_set = umbral.find_ruleset(houses)
    set_key = ruleset_set["set"]
    print(
        f"Ruleset {config.UMBRAL_RULESET} in "
        f"{config.UMBRAL_REGION}: set {set_key}, "
        f"houses {ruleset_set.get('houses')}"
    )

    alliance_payload = umbral.get_house_items("alliance", set_key)
    neutral_payload = umbral.get_house_items("neutral", set_key)
    alliance = umbral.parse_house_items(alliance_payload)
    neutral = umbral.parse_house_items(neutral_payload)

    describe("Alliance", alliance_payload, alliance)
    describe("Neutral", neutral_payload, neutral)

    alliance_ids = {key[0] for key in alliance["rows"]}
    neutral_ids = {key[0] for key in neutral["rows"]}
    print(f"Items on both houses: {len(alliance_ids & neutral_ids)}")

    for item_id in (13463, 14047, 2589):
        print(f"Item {item_id}:")
        print(f"  alliance: {alliance['rows'].get((item_id, ''))}")
        print(f"  neutral:  {neutral['rows'].get((item_id, ''))}")

    routes = arbitrage.build_routes(alliance, neutral)
    for verdict in ("PASS", "WATCH", "VERIFY"):
        count = sum(
            1 for route in routes if route["verdict"] == verdict
        )
        print(f"{verdict}: {count}")

    for verdict, limit in (("PASS", 15), ("WATCH", 10)):
        print(f"Top {verdict} routes by expected daily profit:")
        shown = 0
        for route in routes:
            if route["verdict"] != verdict:
                continue
            print(
                f"{route['route']:20} "
                f"{route['name']} ({route['item_id']}) "
                f"buy {strategies.copper_to_gold(route['buy_price'])} "
                f"sell {strategies.copper_to_gold(route['sell_price'])} "
                f"margin {route['margin']:.1%} "
                f"profit/unit "
                f"{strategies.copper_to_gold(route['profit_per_unit'])} "
                f"est/day "
                f"{strategies.copper_to_gold(route['expected_daily_profit'])} "
                f"qty {route['source_quantity']}->"
                f"{route['destination_quantity']} "
                f"sold/day {route['sold_per_day']}"
            )
            shown += 1
            if shown >= limit:
                break

if __name__ == "__main__":
    main()