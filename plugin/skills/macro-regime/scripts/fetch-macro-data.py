#!/usr/bin/env python3
"""
Fetch macroeconomic indicator data from the FMP API and cache to disk.

Fetches:
  - Economic indicators: GDP, CPI, federalFunds, unemploymentRate, industrialProductionTotalIndex
  - Treasury rates (trailing 5 years)
  - SPY 12-month price return (equity momentum proxy)

Output:
  .data/saa/{DATE}/macro/macro-indicators.json
  .data/saa/{DATE}/macro/treasury-rates.json
  .data/saa/{DATE}/macro/spy-prices.json
"""

import os
import json
import sys
import requests
from datetime import date, timedelta
from dateutil.relativedelta import relativedelta


FMP_API_KEY = os.environ.get("FMP_API_KEY", "")
FMP_BASE = "https://financialmodelingprep.com/stable"
DATE = os.environ.get("SAA_DATE", date.today().strftime("%Y%m%d"))

INDICATORS = [
    "GDP",
    "CPI",
    "federalFunds",
    "unemploymentRate",
    "industrialProductionTotalIndex",
]

TREASURY_LOOKBACK_YEARS = 5


def validate_api_key():
    if not FMP_API_KEY:
        print("[fetch-macro-data] ERROR: FMP_API_KEY environment variable is not set.", file=sys.stderr)
        sys.exit(1)


def get_output_dir():
    workspace_root = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "../../../../../../..")
    )
    output_dir = os.path.join(workspace_root, ".data", "saa", DATE, "macro")
    os.makedirs(output_dir, exist_ok=True)
    return output_dir


def fmp_get(path, params=None):
    """Make a GET request to the FMP stable API and return parsed JSON."""
    if params is None:
        params = {}
    params["apikey"] = FMP_API_KEY
    url = f"{FMP_BASE}{path}"
    response = requests.get(url, params=params, timeout=30)
    if response.status_code != 200:
        print(
            f"[fetch-macro-data] HTTP {response.status_code} for {url}: {response.text[:200]}",
            file=sys.stderr,
        )
        return None
    try:
        return response.json()
    except json.JSONDecodeError as exc:
        print(f"[fetch-macro-data] JSON decode error for {url}: {exc}", file=sys.stderr)
        return None


def fetch_economic_indicators(output_dir):
    """Fetch each economic indicator and save combined to macro-indicators.json."""
    output_path = os.path.join(output_dir, "macro-indicators.json")
    if os.path.exists(output_path):
        print(f"[fetch-macro-data] macro-indicators.json already cached — skipping.")
        return

    result = {}
    for name in INDICATORS:
        print(f"[fetch-macro-data] Fetching economic indicator: {name}")
        data = fmp_get("/economic-indicators", params={"name": name})
        if data is None:
            print(f"[fetch-macro-data] WARNING: No data returned for {name}")
            result[name] = []
        else:
            # FMP returns a list of {"date": "...", "value": ...} dicts
            # Sort ascending by date
            if isinstance(data, list):
                data_sorted = sorted(data, key=lambda x: x.get("date", ""))
                result[name] = data_sorted
            else:
                result[name] = data

    with open(output_path, "w") as f:
        json.dump(result, f, indent=2)
    print(f"[fetch-macro-data] Saved macro-indicators.json ({len(result)} indicators)")


def fetch_treasury_rates(output_dir):
    """Fetch treasury yield curve data for the past TREASURY_LOOKBACK_YEARS years."""
    output_path = os.path.join(output_dir, "treasury-rates.json")
    if os.path.exists(output_path):
        print(f"[fetch-macro-data] treasury-rates.json already cached — skipping.")
        return

    today = date.today()
    from_date = (today - relativedelta(years=TREASURY_LOOKBACK_YEARS)).strftime("%Y-%m-%d")
    print(f"[fetch-macro-data] Fetching treasury rates from {from_date}")

    data = fmp_get("/treasury-rates", params={"from": from_date})
    if data is None:
        print("[fetch-macro-data] ERROR: Failed to fetch treasury rates.", file=sys.stderr)
        data = []

    if isinstance(data, list):
        data_sorted = sorted(data, key=lambda x: x.get("date", ""))
    else:
        data_sorted = data

    with open(output_path, "w") as f:
        json.dump(data_sorted, f, indent=2)
    print(f"[fetch-macro-data] Saved treasury-rates.json ({len(data_sorted)} records)")


def fetch_spy_prices(output_dir):
    """Fetch SPY daily prices for the past 13 months to compute 12M momentum."""
    output_path = os.path.join(output_dir, "spy-prices.json")
    if os.path.exists(output_path):
        print(f"[fetch-macro-data] spy-prices.json already cached — skipping.")
        return

    today = date.today()
    from_date = (today - relativedelta(months=14)).strftime("%Y-%m-%d")
    to_date = today.strftime("%Y-%m-%d")

    print(f"[fetch-macro-data] Fetching SPY prices from {from_date} to {to_date}")
    data = fmp_get(
        "/historical-price-eod/full",
        params={"symbol": "SPY", "from": from_date, "to": to_date},
    )
    if data is None:
        print("[fetch-macro-data] ERROR: Failed to fetch SPY prices.", file=sys.stderr)
        data = []

    if isinstance(data, list):
        data_sorted = sorted(data, key=lambda x: x.get("date", ""))
    else:
        data_sorted = data

    with open(output_path, "w") as f:
        json.dump(data_sorted, f, indent=2)
    print(f"[fetch-macro-data] Saved spy-prices.json ({len(data_sorted)} records)")


def compute_spy_12m_return(output_dir):
    """Compute and print the SPY 12-month price return from cached data."""
    path = os.path.join(output_dir, "spy-prices.json")
    if not os.path.exists(path):
        print("[fetch-macro-data] spy-prices.json not found — cannot compute 12M return.")
        return None

    with open(path) as f:
        prices = json.load(f)

    if len(prices) < 2:
        print("[fetch-macro-data] Insufficient SPY data to compute 12M return.")
        return None

    # Prices sorted ascending; use adjClose
    earliest = prices[0]
    latest = prices[-1]
    try:
        r = (latest["adjClose"] / earliest["adjClose"]) - 1.0
        print(f"[fetch-macro-data] SPY 12M return (approx): {r:.2%}  ({earliest['date']} → {latest['date']})")
        return r
    except (KeyError, ZeroDivisionError, TypeError) as exc:
        print(f"[fetch-macro-data] Could not compute SPY return: {exc}")
        return None


def main():
    validate_api_key()
    print(f"[fetch-macro-data] SAA_DATE = {DATE}")
    output_dir = get_output_dir()
    print(f"[fetch-macro-data] Output directory: {output_dir}")

    fetch_economic_indicators(output_dir)
    fetch_treasury_rates(output_dir)
    fetch_spy_prices(output_dir)
    compute_spy_12m_return(output_dir)

    print("[fetch-macro-data] Done.")


if __name__ == "__main__":
    main()
