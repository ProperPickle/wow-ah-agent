import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))  # so `import config` works

import ahledger
import config


def main() -> None:
    print(f"Fetching deals for {config.MARKET} (25%+ under 30-day median)...")
    data = ahledger.get_deals(config.MARKET, discount=25, units=5, limit=20)

    # Freshness matters more than the deals: stale scan = stale advice.
    print("Market status :", data.get("marketStatus"))
    print("Prices as of  :", data.get("pricesAsOf"))
    print("Top-level keys:", list(data.keys()))
    print()
    print(json.dumps(data, indent=2)[:4000])
    print()
    print("Lesson 1 check: pick one item above and find its name, current")
    print("price, 30-day median, and salesPerDay. That's v0 done.")


if __name__ == "__main__":
    main()
