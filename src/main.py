import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))  # so `import config` works

import ahledger
import config
import strategies
import trends
import signals
import opportunities


def main() -> None:
    print(f"Fetching deals for {config.MARKET} (15%+ under 30-day median)...")
    data = ahledger.get_deals(config.MARKET, discount=15, units=5, sells=1, sort= "sales", limit=100)
    deals = data.get("deals", [])
    qualified = [deal for deal in deals if strategies.qualifies(deal)]
    watch = [deal for deal in deals if strategies.classify(deal) == "WATCH"]
    verify = [deal for deal in deals if strategies.classify(deal) == "VERIFY"]
    ranked = sorted(
    deals,
    key=lambda deal: strategies.expected_daily_profit_copper(deal),
    reverse=True,
    )
    

    # Freshness matters more than the deals: stale scan = stale advice.
    if(config.DETAILED):
        print("Market status :", data.get("marketStatus"))
        print("Prices as of  :", data.get("pricesAsOf"))
        print("Top-level keys:", list(data.keys()))
        print()
    print(f"Qualified: {len(qualified)} of {len(deals)}")
    print(f"Watch: {len(watch)}")
    print(f"Verify: {len(verify)}")
    print()
    for deal in (ranked[:10]):
        name = deal["item"]["name"]
        buy = deal["minBuyout"]
        median = deal["median"]
        profit = round(median * 0.95 - buy)
        margin = profit / buy if buy else 0
        verdict = strategies.classify(deal)
        quantity = deal.get("quantity")
        score = strategies.expected_daily_profit_copper(deal)

        print(
            f"{verdict:6} {name:28} "
            f"buy {strategies.copper_to_gold(buy):>14}  "
            f"median {strategies.copper_to_gold(median):>14}  "
            f"profit {strategies.copper_to_gold(profit):>14}  "
            f"margin {margin:6.1%}  "
            f"sales/day {deal.get('salesPerDay')}  "
            f"qty {quantity}  "
            f"est/day {strategies.copper_to_gold(score):>12}  "
        )
    print()
    candidate = next(
    (deal for deal in ranked if strategies.classify(deal) == "PASS"),
    ranked[0] if ranked else None,
    )

    if candidate:
        item = candidate["item"]
        print()
        print(f"Trend candidate: {item['name']} (item id {item['id']})")

        history = ahledger.get_price_history(
            config.MARKET,
            item["id"],
            range_="7d",
        )
        series = history.get("series", [])

        print("History keys:", list(history.keys()))
        print("Latest:", json.dumps(history.get("latest"), indent=2))
        print("Sales:", json.dumps(history.get("sales"), indent=2))
        print("Series points:", len(series))
        if series:
            print("First point:", json.dumps(series[0], indent=2))
            print("Last point:", json.dumps(series[-1], indent=2))
        summary = trends.summarize_trend(series)
        print("Trend summary:")
        print(f"  points: {summary.get('points')}")
        print(f"  median change: {summary.get('median_change', 0):.1%}")
        print(f"  min change: {summary.get('min_change', 0):.1%}")
        print(f"  quantity change: {summary.get('quantity_change', 0):.1%}")
        print(
            "  recent 24h vs prior 24h median: "
            f"{summary.get('recent_vs_prior_median', 0):.1%}"
        )
        print(f"  volatility: {summary.get('volatility', 0):.1%}")
        print(f"  last p25-p75 spread: {summary.get('last_spread', 0):.1%}")

        print(f"  trend verdict: {trends.trend_verdict(summary)}")

        print()
        print("Signals inspection:")
        signals_data = ahledger.get_signals(config.MARKET, discount=20, days=7)
        print("Signals keys:", list(signals_data.keys()))
        for key, value in signals_data.items():
            if isinstance(value, list):
                print(f"{key}: {len(value)} rows")
                if value:
                    print(json.dumps(value[0], indent=2)[:2000])
            elif isinstance(value, dict):
                print(f"{key}: {json.dumps(value, indent=2)[:1000]}")
            else:
                print(f"{key}: {value}")
        candidate_item = history.get("item") or {}
        candidate_id = candidate_item.get("id")
        signal_by_id = signals.index_signals(signals_data.get("signals", []))
        candidate_signal = signal_by_id.get(candidate_id)
        print()
        print(f"Candidate signal for item {candidate_id}:")
        print(json.dumps(signals.summarize_signal(candidate_signal), indent=2))
        packet = opportunities.build_opportunity_packet(
            candidate,
            summary,
            signals.summarize_signal(candidate_signal),
            prices_as_of=data.get("pricesAsOf"),
            history_observed_at=(history.get("latest") or {}).get("observedAt"),
            signals_prices_as_of=signals_data.get("pricesAsOf"),
        )
        print()
        print("Opportunity packet:")
        print(json.dumps(packet, indent=2))

        #Saving packet data to json
        packet_path = Path("data") / "latest_packet.json"
        packet_path.parent.mkdir(parents=True, exist_ok=True)
        packet_path.write_text(json.dumps(packet, indent=2), encoding="utf-8")
        print(f"Packet saved: {packet_path}")

if __name__ == "__main__":
    main()
