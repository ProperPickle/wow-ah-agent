"""
AHLedger Documentation: https://ahledger.com/developers
Money in copper: 10,000 copper = 1 gold
"""

import config

import requests

BASE_URL = "https://api.ahledger.com"


def _headers() -> dict:
    headers = {"Accept": "application/json"}
    if config.AHLEDGER_API_KEY:
        headers["Authorization"] = f"Bearer {config.AHLEDGER_API_KEY}"
    return headers

def get_deals(
        market: str,
        discount: int = 25,
        units: int = 5,
        limit: int = 20,
        sells: int = 0,
        sort: str = "saving",
    ) -> dict:
    """Returns listings under their 30 day median, each with estimated units sold a day

    market: The ruleset and region of our auction house (ie. PVP, US, Alliance, etc) (ex. forever.pvp.alliance.us)
    discount: Minimum percentage below the 30-day median price: 15, 25, 35, 50, 70
    units: Minimum quantity available at that discount: 1, 5, 20, 100
    sells: Minimum estimated units sold per day: 0, 1, 10, 100
    limit: Maximim number of results to return: up to 200
    sort: Order of returned deals: saving (biggest saving first, default), discount(highest percent first), or sales(most sold first)
    """
    url = f"{BASE_URL}/v1/deals/{market}"
    params = {"discount": discount, "units": units, "limit": limit, "sells": sells, "sort": sort}
    response = requests.get(url, params=params, headers=_headers(), timeout = 20)
    response.raise_for_status()
    return response.json()

def get_price_history(
    market: str,
    item_id: int, 
    range_: int
    ) -> dict:
    """Latest prices over time for specified item item_id
    
    range_: 24h or 7d for no key, a free key allows the use of 30d range.
    """
    url = f"{BASE_URL}/v1/prices/{market}/{item_id}"
    params = {"range": range_}
    response = requests.get(url, params=params, headers=_headers(), timeout=20)
    response.raise_for_status()
    return response.json()

def get_signals(market: str, discount: int = 20, days: int = 7) -> dict:
    """Mean-reversion/recovery signals for a market.

    discount: 10, 20, 30 or 40 (percent under 30-day average)
    days:     3, 7 or 14 (recovery range)
    """
    url = f"{BASE_URL}/v1/signals/{market}"
    params = {"discount": discount, "days": days}
    response = requests.get(url, params=params, headers=_headers(), timeout=20)
    response.raise_for_status()
    return response.json()