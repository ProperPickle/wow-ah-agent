def flip_profit_copper(buy_price: int, sell_price: int, house_cut: float = 0.05) -> int:
    """Profit per unit after the auction house cut, before deposit losses.

    Example: buy 8,000c (80s), sell 9,800c (98s), 5% cut
    -> you receive 9,310c, profit 1,310c (13.1s), not 18s.
    """
    net_sale = sell_price * (1 - house_cut)
    return round(net_sale - buy_price)

"""Capture rate and max units per day just initial guesses, we'll fine tune them with data from the market later."""
def expected_daily_profit_copper(
    deal: dict,
    capture_rate: float = 0.001,
    max_units_per_day: float = 200,
) -> int:
    """Conservative score: profit per unit x units we'll capture."""
    buy = deal.get("minBuyout") or 0
    median = deal.get("median") or 0
    sales = deal.get("salesPerDay") or 0
    quantity = deal.get("quantity") or 0

    profit = max(0, flip_profit_copper(buy, median))
    realistic_units = min(sales * capture_rate, max_units_per_day)
    if quantity:
        realistic_units = min(realistic_units, quantity)
    return round(profit * realistic_units)

def qualifies(deal: dict, min_margin: float = 0.15, min_sales_per_day: float = 10) -> bool:
    """Basic rule: At least 15% profit margin and item must sell"""
    buy = deal.get("minBuyout") or 0
    median = deal.get("median") or 0
    sales = deal.get("salesPerDay") or 0

    if buy <= 0:
        """No listings/bad value"""
        return False

    profit = flip_profit_copper(buy, median)
    return min_margin <= profit / buy <= 1.0 and sales >= min_sales_per_day

def deal_margin(deal: dict) -> float:
    buy = deal.get("minBuyout") or 0
    median = deal.get("median") or 0
    if buy <= 0:
        return 0.0
    return flip_profit_copper(buy, median) / buy


def classify(deal: dict) -> str:
    margin = deal_margin(deal)
    sales = deal.get("salesPerDay") or 0

    if margin > 1.0:
        return "VERIFY"
    if margin >= 0.15 and sales >= 10:
        return "PASS"
    if margin >= 0.15 and sales >= 5:
        return "WATCH"
    return "FAIL"
    

def copper_to_gold(copper: int) -> str:
    """123456 copper -> '12g 34s 56c'."""
    if copper is None:
        return "?"
    copper = int(round(copper))
    gold, rem = divmod(copper, 10000)
    silver, coin = divmod(rem, 100)
    if gold:
        return f"{gold}g {silver}s {coin}c"
    if silver:
        return f"{silver}s {coin}c"
    return f"{coin}c"
