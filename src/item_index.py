"""Local item name -> ID index built from AHledger's catalog."""

import difflib
import json
import re
import time
from pathlib import Path

import requests

CATALOG_URL = "https://ahledger.com/api/catalog"
ITEM_CLASSES = [
    "armor",
    "quest",
    "weapon",
    "recipe",
    "consumable",
    "miscellaneous",
    "trade-goods",
    "key",
    "container",
    "reagent",
    "projectile",
    "quiver",
    "wow-token",
]
CACHE_PATH = Path("data") / "item_index.json"
CACHE_MAX_AGE_SECONDS = 7 * 24 * 60 * 60


def normalize_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", name.lower()).strip()


def fetch_catalog() -> list[dict]:
    items = []
    for item_class in ITEM_CLASSES:
        response = requests.get(
            CATALOG_URL,
            params={"class": item_class},
            timeout=60,
        )
        response.raise_for_status()
        for row in response.json().get("rows", []):
            items.append(
                {
                    "item_id": row[0],
                    "name": row[1],
                    "quality": row[2],
                    "item_class": item_class,
                    "subclass": row[3],
                    "item_level": row[4],
                }
            )
    return items


def load_items(force_refresh: bool = False) -> list[dict]:
    if CACHE_PATH.exists() and not force_refresh:
        cache = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
        age = time.time() - cache.get("fetched_at", 0)
        if age < CACHE_MAX_AGE_SECONDS:
            return cache["items"]

    items = fetch_catalog()
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    CACHE_PATH.write_text(
        json.dumps({"fetched_at": time.time(), "items": items}),
        encoding="utf-8",
    )
    return items


def search_items(query: str, items: list[dict], limit: int = 10) -> list[dict]:
    normalized_query = normalize_name(query)
    if not normalized_query:
        return []

    exact = []
    prefix = []
    substring = []
    for item in items:
        normalized_name = normalize_name(item["name"])
        if normalized_name == normalized_query:
            exact.append(item)
        elif normalized_name.startswith(normalized_query):
            prefix.append(item)
        elif normalized_query in normalized_name:
            substring.append(item)

    results = exact + prefix + substring
    if results:
        return results[:limit]

    by_name = {}
    for item in items:
        by_name.setdefault(item["name"], []).append(item)

    close = difflib.get_close_matches(
        query,
        list(by_name),
        n=limit,
        cutoff=0.7,
    )

    fuzzy = []
    seen_ids = set()
    for name in close:
        for item in by_name.get(name, []):
            if item["item_id"] not in seen_ids:
                seen_ids.add(item["item_id"])
                fuzzy.append(item)
    return fuzzy[:limit]