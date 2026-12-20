import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))  # so `import config` works

import ahledger
import config
import strategies


def main() -> None:
    print(f"Fetching deals for {config.MARKET} (25%+ under 30-day median)...")
    data = ahledger.get_deals(config.MARKET, discount=25, units=5, limit=20)

    # Freshness matters more than the deals: stale scan = stale advice.
    print("Market status :", data.get("marketStatus"))
    print("Prices as of  :", data.get("pricesAsOf"))
    print("Top-level keys:", list(data.keys()))
    print()
    print()
    for deal in (data.get("deals", [])[:10] or []):
        name = deal["item"]["name"]
        buy = deal["minBuyout"]
        median = deal["median"]
        profit = round(median * 0.95 - buy)
        margin = profit / buy if buy else 0

        print(
            f"{name:28} "
            f"buy {strategies.copper_to_gold(buy):>14}  "
            f"median {strategies.copper_to_gold(median):>14}  "
            f"profit {strategies.copper_to_gold(profit):>14}  "
            f"margin {margin:6.1%}  "
            f"sales/day {deal.get('salesPerDay')}"
        )
    print()

if __name__ == "__main__":
    main()
