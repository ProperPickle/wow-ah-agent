"""Build one evidence packet per candidate."""

import strategies
import trends
import math


def build_opportunity_packet(
    deal: dict,
    trend_summary: dict,
    signal_summary: dict,
    prices_as_of: str | None = None,
    history_observed_at: str | None = None,
    signals_prices_as_of: str | None = None,
) -> dict:
    item = deal.get("item") or {}
    buy = deal.get("minBuyout")
    median = deal.get("median")

    return {
        "item": {
            "id": item.get("id"),
            "name": item.get("name"),
            "quality": item.get("quality"),
            "url": item.get("url"),
            "chart_url": item.get("chartUrl"),
        },
        "snapshot": {
            "buy_copper": buy,
            "median_copper": median,
            "median_30d_copper": deal.get("median30d"),
            "breakeven_sell_copper": (
                math.ceil(buy / 0.95) if buy is not None else None
            ),
            "max_buy_copper_for_15pct_margin": (
                math.floor(median * 0.95 / 1.15)
                if median is not None
                else None
            ),
            "median_vs_30d": (
                median / deal["median30d"] - 1
                if median is not None and deal.get("median30d")
                else None
            ),
            "quantity": deal.get("quantity"),
            "sales_per_day": deal.get("salesPerDay"),
            "profit_copper": (
                strategies.flip_profit_copper(buy, median)
                if buy is not None and median is not None
                else None
            ),
            "margin": strategies.deal_margin(deal),
            "expected_daily_profit_copper": (
                strategies.expected_daily_profit_copper(deal)
            ),
            "rule_verdict": strategies.classify(deal),
            "observed_at": deal.get("observedAt"),
        },
        "trend": {
            **trend_summary,
            "verdict": trends.trend_verdict(trend_summary),
        },
        "signal": signal_summary,
        "timestamps": {
            "prices_as_of": prices_as_of,
            "history_observed_at": history_observed_at,
            "signals_prices_as_of": signals_prices_as_of,
        },
    }