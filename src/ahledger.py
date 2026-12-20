"""
AHLedger Documentation: https://ahledger.com/developers
Money in copper: 10,000 copper = 1 gold
Market: The ruleset and region of our auction house (ie. PVP, US, Alliance, etc)
Discount: Margin between minimum purchase price and 30 day median, in %
Units: Available units to purchase in the AH (supply)
Sells: Sales per day, trade volume (demand)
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
    url = f"{BASE_URL}/v1/deals/{market}"
    params = {"discount": discount, "units": units, "limit": limit, "sells": sells, "sort": sort}
    response = requests.get(url, params=params, headers=_headers(), timeout = 20)
    response.raise_for_status()
    return response.json()