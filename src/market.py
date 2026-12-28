"""Reusable market scanning and packet building."""

import ahledger
import config
import opportunities
import signals
import strategies
import trends


def scan_market() -> dict:
    data = ahledger.get_deals(
        config.MARKET, discount=15, units=5, sells=1, sort="sales", limit=100
    )
    deals = data.get("deals", [])
    ranked = sorted(
        deals,
        key=lambda deal: strategies.expected_daily_profit_copper(deal),
        reverse=True,
    )
    candidate = next(
        (deal for deal in ranked if strategies.classify(deal) == "PASS"),
        ranked[0] if ranked else None,
    )
    return {
        "data": data,
        "deals": deals,
        "ranked": ranked,
        "qualified": [d for d in deals if strategies.qualifies(d)],
        "watch": [d for d in deals if strategies.classify(d) == "WATCH"],
        "verify": [d for d in deals if strategies.classify(d) == "VERIFY"],
        "candidate": candidate,
    }


def build_packet_for_deal(deal: dict, prices_as_of: str | None = None) -> dict:
    item = deal["item"]
    history = ahledger.get_price_history(config.MARKET, item["id"], range_="7d")
    series = history.get("series", [])
    summary = trends.summarize_trend(series)

    signals_data = ahledger.get_signals(config.MARKET, discount=20, days=7)
    signal_by_id = signals.index_signals(signals_data.get("signals", []))
    candidate_signal = signal_by_id.get(item["id"])

    packet = opportunities.build_opportunity_packet(
        deal,
        summary,
        signals.summarize_signal(candidate_signal),
        prices_as_of=prices_as_of,
        history_observed_at=(history.get("latest") or {}).get("observedAt"),
        signals_prices_as_of=signals_data.get("pricesAsOf"),
    )
    return {
        "packet": packet,
        "history": history,
        "series": series,
        "summary": summary,
        "signals_data": signals_data,
        "candidate_signal": candidate_signal,
    }

def build_packet_for_item(item_id: int) -> dict:
    scan = scan_market()
    deal = next(
        (d for d in scan["deals"] if d["item"]["id"] == item_id),
        None,
    )
    if deal is None:
        history = ahledger.get_price_history(config.MARKET, item_id, range_="7d")
        latest = history.get("latest") or {}
        deal = {
            "item": history.get("item") or {"id": item_id},
            "minBuyout": latest.get("minBuyout"),
            "median": latest.get("median"),
            "median30d": latest.get("median30d"),
            "quantity": latest.get("quantity"),
            "salesPerDay": (history.get("sales") or {}).get("estimatedPerDay"),
            "observedAt": latest.get("observedAt"),
        }
    return build_packet_for_deal(
        deal, prices_as_of=scan["data"].get("pricesAsOf")
    )["packet"]