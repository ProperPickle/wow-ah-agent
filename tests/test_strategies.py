import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from strategies import copper_to_gold, flip_profit_copper, qualifies, classify


def test_flip_profit_after_house_cut():
    # Buy 80s, sell 98s, 5% cut -> keep 93.1s -> profit 13.1s = 1310 copper
    assert flip_profit_copper(8_000, 9_800) == 1_310


def test_flip_can_lose_money():
    # A small discount does not survive the cut
    assert flip_profit_copper(9_800, 10_000) < 0


def test_copper_to_gold():
    assert copper_to_gold(123_456) == "12g 34s 56c"

def test_qualifies_rejects_30_day_trap():
    deal = {"minBuyout": 1_639_999, "median": 1_639_999, "salesPerDay": 8.3}
    assert qualifies(deal) is False


def test_qualifies_accepts_liquid_margin():
    deal = {"minBuyout": 64_900, "median": 80_000, "salesPerDay": 17.4}
    assert qualifies(deal) is True

def test_classify_watch_for_good_margin_slow_sales():
    deal = {"minBuyout": 19_800_000, "median": 25_500_000, "salesPerDay": 7.7}
    assert classify(deal) == "WATCH"

def test_classify_verify_for_absurd_margin():
    deal = {"minBuyout": 11, "median": 163, "salesPerDay": 4228.1}
    assert classify(deal) == "VERIFY"