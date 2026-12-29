"""Umbral Market client: Alliance and neutral house prices.

Data by Umbral Market (https://umbralmarket.com/forever), sourced
from Blizzard's hourly auction snapshots. Free API, no key.
"""

import requests

import config

BASE_URL = "https://umbralmarket.com/api/forever/v1"
ATTRIBUTION = "Data by Umbral Market"
ATTRIBUTION_URL = "https://umbralmarket.com/forever"
ITEM_URL = "https://umbralmarket.com/forever/item/{item_id}"

HEADERS = {
    "Accept": "application/json",
    "Accept-Encoding": "gzip",
    "User-Agent": "wow-ah-agent (personal project)",
}


def _get(path: str, params: dict) -> dict:
    response = requests.get(
        f"{BASE_URL}{path}",
        params=params,
        headers=HEADERS,
        timeout=60,
    )
    response.raise_for_status()
    return response.json()


def get_houses(region: str | None = None) -> dict:
    """Every ruleset in a region, with its three house IDs."""
    return _get("/houses", {"region": region or config.UMBRAL_REGION})


def find_ruleset(houses: dict, ruleset: str | None = None) -> dict:
    """Return the set dict for one ruleset, e.g. PvP."""
    wanted = (ruleset or config.UMBRAL_RULESET).lower()
    for ruleset_set in houses.get("sets", []):
        if ruleset_set.get("ruleset") == wanted:
            return ruleset_set
    raise ValueError(f"No Umbral ruleset set for {wanted!r}")


def get_house_items(
    faction: str,
    set_key: str,
    region: str | None = None,
) -> dict:
    """Whole latest scan of one house: alliance, horde, or neutral."""
    return _get(
        "/items",
        {
            "region": region or config.UMBRAL_REGION,
            "set": set_key,
            "faction": faction,
        },
    )


def parse_house_items(payload: dict) -> dict:
    """Turn Umbral's compact rows into dicts keyed by (item_id, bkey).

    Rows are arrays; `fields` names each column. bkey identifies a
    random-suffix variant ("" is the plain item), so the key must
    include it or variants would overwrite each other.
    """
    fields = payload.get("fields", [])
    rows = {}
    for raw_row in payload.get("rows", []):
        row = dict(zip(fields, raw_row))
        item_id = row.get("id")
        if item_id is None:
            continue
        rows[(item_id, row.get("bkey") or "")] = {
            "item_id": item_id,
            "bkey": row.get("bkey") or "",
            "suffix": row.get("sfx") or "",
            "name": row.get("name"),
            "quality": row.get("q"),
            "item_class": row.get("cls"),
            "subclass": row.get("sub"),
            "min_buyout": row.get("minp"),
            "market_value": row.get("mkt"),
            "median": row.get("med"),
            "quantity": row.get("qty"),
            "auctions": row.get("n"),
            "change_24h_pct": row.get("chg24"),
            "sold_per_day": row.get("sold_per_day"),
            "sale_rate": row.get("sale_rate"),
            "avg_sale": row.get("avg_sale"),
        }

    return {
        "updated": payload.get("ts"),
        "scanned": payload.get("scanned"),
        "rows": rows,
    }