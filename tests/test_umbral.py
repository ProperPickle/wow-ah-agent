import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import umbral


HOUSES = {
    "sets": [
        {"set": "A", "ruleset": "normal", "houses": {}},
        {
            "set": "B",
            "ruleset": "pvp",
            "houses": {"alliance": 111, "horde": 112, "neutral": 113},
        },
    ]
}

PAYLOAD = {
    "ts": 1793000000,
    "scanned": 1793000300,
    "fields": [
        "id", "bkey", "sfx", "name", "q", "icon", "cls", "sub",
        "ilvl", "req", "minp", "mkt", "med", "qty", "n", "chg24",
        "inv", "sold_per_day", "sale_rate", "avg_sale",
    ],
    "rows": [
        [13463, "", "", "Dreamfoil", 1, "inv_herb_19", "Trade Goods",
         "Herb", 0, 0, 3800, 4000, 4200, 12000, 300, 2.5,
         "", 24000.0, 0.5, 4100],
        [13463, "bear", "of the Bear", "Dreamfoil", 1, "inv_herb_19",
         "Trade Goods", "Herb", 0, 0, 9000, 9500, 9900, 3, 3,
         None, "", None, None, None],
    ],
}


def test_find_ruleset_picks_pvp():
    ruleset_set = umbral.find_ruleset(HOUSES, "pvp")
    assert ruleset_set["set"] == "B"
    assert ruleset_set["houses"]["neutral"] == 113


def test_parse_house_items_renames_fields():
    table = umbral.parse_house_items(PAYLOAD)
    dreamfoil = table["rows"][(13463, "")]

    assert table["updated"] == 1793000000
    assert dreamfoil["name"] == "Dreamfoil"
    assert dreamfoil["min_buyout"] == 3800
    assert dreamfoil["market_value"] == 4000
    assert dreamfoil["quantity"] == 12000


def test_parse_house_items_keeps_variants_separate():
    table = umbral.parse_house_items(PAYLOAD)

    assert len(table["rows"]) == 2
    assert table["rows"][(13463, "bear")]["suffix"] == "of the Bear"