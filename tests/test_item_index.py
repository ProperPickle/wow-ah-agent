import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import item_index

ITEMS = [
    {"item_id": 13463, "name": "Dreamfoil"},
    {"item_id": 14047, "name": "Runecloth"},
    {"item_id": 14048, "name": "Bolt of Runecloth"},
    {"item_id": 236656, "name": "Frozen Rune"},
    {"item_id": 22682, "name": "Frozen Rune"},
]

def test_search_exact_match_first():
    results = item_index.search_items("runecloth", ITEMS)
    assert results[0]["item_id"] == 14047


def test_search_preserves_duplicate_names():
    results = item_index.search_items("Frozen Rune", ITEMS)
    assert {row["item_id"] for row in results} == {236656, 22682}


def test_search_fuzzy_typo():
    results = item_index.search_items("dreamfoi", ITEMS)
    assert results[0]["name"] == "Dreamfoil"

def test_search_fuzzy_does_not_repeat_item_ids():
    items = [
        {"item_id": 6149, "name": "Greater Mana Potion"},
        {"item_id": 223914, "name": "Greater Healing Potion"},
        {"item_id": 287977, "name": "Greater Healing Potion"},
        {"item_id": 1710, "name": "Greater Healing Potion"},
    ]
    results = item_index.search_items(
        "uhhh Greater Mana Potions",
        items,
    )
    ids = [row["item_id"] for row in results]
    assert len(ids) == len(set(ids))