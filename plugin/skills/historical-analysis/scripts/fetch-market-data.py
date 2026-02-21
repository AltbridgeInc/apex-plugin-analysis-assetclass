#!/usr/bin/env python3
"""
Fetch daily ETF price history from FMP API for all 18 asset classes.

For each ETF:
  1. Fetch daily OHLCV from FMP /historical-price-eod/full
  2. Resample to month-end close prices (using adjClose)
  3. Compute monthly returns
  4. Save monthly return series to .data/saa/{DATE}/prices/{slug}-monthly.json

Usage:
  python fetch-market-data.py           # fetch all 18
  python fetch-market-data.py SPY IWM   # fetch specific tickers (by slug or ticker)

Environment:
  FMP_API_KEY  — required
  SAA_DATE     — YYYYMMDD, defaults to today
"""

import os
import json
import sys
import requests
from datetime import date
import pandas as pd

# Resolve common.py from the same repo regardless of cwd
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
from common import (
    ETF_UNIVERSE,
    SLUGS,
    get_prices_dir,
    get_data_dir,
    save_json,
)

FMP_API_KEY = os.environ.get("FMP_API_KEY", "")
FMP_BASE = "https://financialmodelingprep.com/stable"
DATE = os.environ.get("SAA_DATE", date.today().strftime("%Y%m%d"))

FROM_DATE = "1993-01-01"


def validate_api_key():
    if not FMP_API_KEY:
        print("[fetch-market-data] ERROR: FMP_API_KEY environment variable is not set.", file=sys.stderr)
        sys.exit(1)


def fmp_fetch_daily(ticker: str) -> list:
    """Fetch full daily price history for a ticker from FMP."""
    to_date = date.today().strftime("%Y-%m-%d")
    params = {
        "symbol": ticker,
        "from": FROM_DATE,
        "to": to_date,
        "apikey": FMP_API_KEY,
    }
    url = f"{FMP_BASE}/historical-price-eod/full"
    response = requests.get(url, params=params, timeout=60)
    if response.status_code != 200:
        print(
            f"[fetch-market-data] HTTP {response.status_code} for {ticker}: {response.text[:200]}",
            file=sys.stderr,
        )
        return []
    try:
        data = response.json()
    except json.JSONDecodeError as exc:
        print(f"[fetch-market-data] JSON decode error for {ticker}: {exc}", file=sys.stderr)
        return []
    if isinstance(data, list):
        return data
    # Some FMP endpoints wrap data
    if isinstance(data, dict) and "historical" in data:
        return data["historical"]
    return []


def daily_to_monthly_returns(daily_data: list, slug: str) -> dict:
    """
    Convert daily OHLCV records to monthly return series.

    Args:
        daily_data: list of FMP daily price dicts (newest first or mixed order)
        slug: asset class slug (for logging)

    Returns:
        dict {"dates": [...], "returns": [...]}
    """
    if not daily_data:
        return {"dates": [], "returns": []}

    # Build DataFrame from daily data
    records = []
    for row in daily_data:
        d = row.get("date")
        adj = row.get("adjClose") or row.get("close")
        if d and adj is not None:
            records.append({"date": pd.to_datetime(d), "adjClose": float(adj)})

    if not records:
        return {"dates": [], "returns": []}

    df = pd.DataFrame(records).set_index("date").sort_index()
    df = df[~df.index.duplicated(keep="last")]

    # Resample to month-end: take last available adjClose per month
    monthly_prices = df["adjClose"].resample("ME").last().dropna()

    if len(monthly_prices) < 2:
        print(f"[fetch-market-data] WARNING: Fewer than 2 month-end prices for {slug}")
        return {"dates": [], "returns": []}

    # Compute monthly returns: (P_t / P_{t-1}) - 1
    monthly_returns = monthly_prices.pct_change().dropna()

    dates = [d.strftime("%Y-%m-%d") for d in monthly_returns.index]
    returns = [round(r, 6) for r in monthly_returns.values]

    return {"dates": dates, "returns": returns}


def fetch_and_save(slug: str, ticker: str, prices_dir: str, force: bool = False) -> bool:
    """Fetch market data for one slug/ticker and save to disk. Returns True on success."""
    output_path = os.path.join(prices_dir, f"{slug}-monthly.json")

    if not force and os.path.exists(output_path):
        with open(output_path) as f:
            existing = json.load(f)
        if existing.get("dates"):
            print(f"[fetch-market-data] {slug} ({ticker}) already cached — skipping.")
            return True

    print(f"[fetch-market-data] Fetching {ticker} ({slug}) from FMP...")
    daily_data = fmp_fetch_daily(ticker)

    if not daily_data:
        print(f"[fetch-market-data] WARNING: No price data returned for {ticker} ({slug})")
        return False

    print(f"[fetch-market-data]   → {len(daily_data)} daily records")
    monthly = daily_to_monthly_returns(daily_data, slug)
    n_months = len(monthly["dates"])
    print(f"[fetch-market-data]   → {n_months} monthly returns computed")

    if n_months == 0:
        print(f"[fetch-market-data] WARNING: Zero monthly returns for {slug} — not saving")
        return False

    save_json(monthly, output_path)
    return True


def main():
    validate_api_key()
    print(f"[fetch-market-data] SAA_DATE = {DATE}")

    prices_dir = get_prices_dir(DATE)
    print(f"[fetch-market-data] Prices directory: {prices_dir}")

    # Determine which slugs to fetch
    requested = sys.argv[1:]
    if requested:
        # Support passing slugs or tickers
        ticker_to_slug = {v: k for k, v in ETF_UNIVERSE.items()}
        target_slugs = []
        for arg in requested:
            arg_upper = arg.upper()
            if arg in ETF_UNIVERSE:
                target_slugs.append(arg)
            elif arg_upper in ticker_to_slug:
                target_slugs.append(ticker_to_slug[arg_upper])
            else:
                print(f"[fetch-market-data] WARNING: Unknown slug/ticker '{arg}' — skipping")
    else:
        target_slugs = SLUGS

    success_count = 0
    fail_count = 0

    for slug in target_slugs:
        ticker = ETF_UNIVERSE[slug]
        ok = fetch_and_save(slug, ticker, prices_dir)
        if ok:
            success_count += 1
        else:
            fail_count += 1

    print(f"\n[fetch-market-data] Done. {success_count} succeeded, {fail_count} failed.")
    if fail_count > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
