def flip_profit_copper(buy_price: int, sell_price: int, house_cut: float = 0.05) -> int:
    """Profit per unit after the auction house cut, before deposit losses.

    Example: buy 8,000c (80s), sell 9,800c (98s), 5% cut
    -> you receive 9,310c, profit 1,310c (13.1s), not 18s.
    """
    net_sale = sell_price * (1 - house_cut)
    return round(net_sale - buy_price)


def copper_to_gold(copper: int) -> str:
    """123456 copper -> '12g 34s 56c'."""
    gold, rem = divmod(abs(copper), 10_000)
    silver, c = divmod(rem, 100)
    sign = "-" if copper < 0 else ""
    return f"{sign}{gold}g {silver}s {c}c"
