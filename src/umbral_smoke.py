"""Fetch Alliance and neutral house tables and report the overlap."""

import config
import umbral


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


if __name__ == "__main__":
    main()