import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))  # so `import config` works

import ahledger
import config
import strategies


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

if __name__ == "__main__":
    main()
