#!/usr/bin/env python3
"""
Compute technical signals for a given asset class slug.

Reads monthly return series from .data/saa/{DATE}/prices/{slug}-monthly.json
and writes a partial signals.json (technical signals only) to
.analysis/saa/{DATE}/asset-classes/{slug}/signals.json.

The agent is responsible for adding macro, sentiment, and valuation signals
and computing the composite signal.

Usage:
  python compute-signals.py --slug us-large-cap
  python compute-signals.py --slug gold

Environment:
  SAA_DATE  — YYYYMMDD, defaults to today
"""

import argparse
import json
import os
import sys
from datetime import date

import numpy as np
import pandas as pd

_HERE = os.path.dirname(os.path.abspath(__file__))
_SKILLS_ROOT = os.path.abspath(os.path.join(_HERE, "../../historical-analysis/scripts"))
sys.path.insert(0, _SKILLS_ROOT)
from common import (
    SLUGS,
    ETF_UNIVERSE,
    load_monthly_returns,
    load_all_monthly_returns,
    get_data_dir,
    get_asset_analysis_dir,
    save_json,
)

DATE = os.environ.get("SAA_DATE", date.today().strftime("%Y%m%d"))


def compute_momentum(returns: pd.Series) -> list:
    """Compute 3M, 6M, 12M momentum signals."""
    signals = []
    lookbacks = [(3, "momentum_3m", 0.03), (6, "momentum_6m", 0.05), (12, "momentum_12m", 0.08)]

    for n, indicator, threshold in lookbacks:
        if len(returns) < n:
            signals.append({
                "type": "technical",
                "indicator": indicator,
                "reading": "insufficient data",
                "direction": "neutral",
            })
            continue
        # Sum of last n monthly returns approximates total return
        recent = returns.iloc[-n:]
        total_return = (1 + recent).prod() - 1.0
        pct_str = f"{total_return:+.1%}"
        if total_return > threshold:
            direction = "positive"
        elif total_return < -threshold:
            direction = "negative"
        else:
            direction = "neutral"
        signals.append({
            "type": "technical",
            "indicator": indicator,
            "reading": pct_str,
            "direction": direction,
        })
    return signals


def compute_ma_trend(returns: pd.Series) -> dict:
    """
    Compute the 2-month vs 10-month moving average trend signal.

    We work with a cumulative price index (starting at 100) derived from returns.
    """
    if len(returns) < 10:
        return {
            "type": "technical",
            "indicator": "ma_trend_2m_10m",
            "reading": "insufficient data",
            "direction": "neutral",
        }

    price_index = (1 + returns).cumprod() * 100
    ma2 = price_index.iloc[-2:].mean()
    ma10 = price_index.iloc[-10:].mean()

    if ma2 > ma10:
        reading = f"2M MA ({ma2:.1f}) above 10M MA ({ma10:.1f})"
        direction = "positive"
    else:
        reading = f"2M MA ({ma2:.1f}) below 10M MA ({ma10:.1f})"
        direction = "negative"

    return {
        "type": "technical",
        "indicator": "ma_trend_2m_10m",
        "reading": reading,
        "direction": direction,
    }


def compute_mean_reversion(returns: pd.Series) -> dict:
    """
    Z-score of the 12M return relative to its rolling 5-year (60M) distribution.
    """
    if len(returns) < 60:
        return {
            "type": "technical",
            "indicator": "mean_reversion_zscore",
            "reading": "insufficient data (<60M history)",
            "direction": "neutral",
        }

    rolling_12m = returns.rolling(12).apply(lambda x: (1 + x).prod() - 1, raw=True).dropna()
    if len(rolling_12m) < 12:
        return {
            "type": "technical",
            "indicator": "mean_reversion_zscore",
            "reading": "insufficient data",
            "direction": "neutral",
        }

    recent_12m = rolling_12m.iloc[-1]
    # Use last 60 observations of the rolling 12M series for context
    hist = rolling_12m.iloc[-60:]
    mu = hist.mean()
    sigma = hist.std()

    if sigma < 1e-6:
        return {
            "type": "technical",
            "indicator": "mean_reversion_zscore",
            "reading": "near-zero variance",
            "direction": "neutral",
        }

    z = (recent_12m - mu) / sigma

    if z < -1.5:
        direction = "positive"  # oversold
    elif z > 1.5:
        direction = "negative"  # overbought / stretched
    else:
        direction = "neutral"

    return {
        "type": "technical",
        "indicator": "mean_reversion_zscore",
        "reading": f"{z:+.2f} (12M return {recent_12m:+.1%} vs {mu:+.1%} avg)",
        "direction": direction,
    }


def compute_relative_momentum(returns_df: pd.DataFrame, slug: str) -> dict:
    """
    Compare the slug's 6M return against the cross-sectional median of all available slugs.
    """
    if len(returns_df) < 6 or slug not in returns_df.columns:
        return {
            "type": "technical",
            "indicator": "relative_momentum_6m",
            "reading": "insufficient data",
            "direction": "neutral",
        }

    recent_6m = returns_df.iloc[-6:]
    returns_6m = (1 + recent_6m).prod() - 1.0

    slug_return = returns_6m[slug]
    all_returns = returns_6m.dropna()

    if len(all_returns) < 4:
        return {
            "type": "technical",
            "indicator": "relative_momentum_6m",
            "reading": "insufficient cross-section",
            "direction": "neutral",
        }

    rank = (all_returns < slug_return).sum() / len(all_returns)
    median_return = all_returns.median()

    if rank >= 0.75:
        reading = f"top-quartile (rank {rank:.0%}, {slug_return:+.1%} vs median {median_return:+.1%})"
        direction = "positive"
    elif rank <= 0.25:
        reading = f"bottom-quartile (rank {rank:.0%}, {slug_return:+.1%} vs median {median_return:+.1%})"
        direction = "negative"
    else:
        reading = f"mid-range (rank {rank:.0%}, {slug_return:+.1%} vs median {median_return:+.1%})"
        direction = "neutral"

    return {
        "type": "technical",
        "indicator": "relative_momentum_6m",
        "reading": reading,
        "direction": direction,
    }


def build_signals_json(slug: str, technical_signals: list) -> dict:
    """
    Construct the initial signals.json structure with technical signals filled in.
    The agent will add macro/sentiment/valuation signals and compute composite.
    """
    return {
        "asset_class": slug,
        "date": date.today().strftime("%Y-%m-%d"),
        "signals": technical_signals,
        "composite_signal": "pending_agent_review",
        "signal_count": {
            "positive": sum(1 for s in technical_signals if s["direction"] == "positive"),
            "negative": sum(1 for s in technical_signals if s["direction"] == "negative"),
            "neutral": sum(1 for s in technical_signals if s["direction"] == "neutral"),
        },
        "_note": "Technical signals only. Agent must add macro, sentiment, and valuation signals.",
    }


def main():
    parser = argparse.ArgumentParser(description="Compute technical signals for an asset class")
    parser.add_argument("--slug", required=True, help="Asset class slug (e.g. us-large-cap)")
    args = parser.parse_args()

    slug = args.slug
    if slug not in ETF_UNIVERSE:
        print(f"[compute-signals] ERROR: Unknown slug '{slug}'", file=sys.stderr)
        print(f"[compute-signals] Valid slugs: {', '.join(SLUGS)}", file=sys.stderr)
        sys.exit(1)

    print(f"[compute-signals] Computing technical signals for {slug} | SAA_DATE={DATE}")

    data_dir = get_data_dir(DATE)

    # Load target slug returns
    try:
        slug_returns = load_monthly_returns(slug, data_dir)
    except FileNotFoundError as exc:
        print(f"[compute-signals] ERROR: {exc}", file=sys.stderr)
        sys.exit(1)

    # Load all slugs for relative momentum (best-effort)
    try:
        all_returns_df = load_all_monthly_returns(data_dir)
    except RuntimeError:
        print("[compute-signals] WARNING: Could not load all slugs for relative momentum.")
        all_returns_df = slug_returns.to_frame()

    # Compute signals
    signals = []
    signals.extend(compute_momentum(slug_returns))
    signals.append(compute_ma_trend(slug_returns))
    signals.append(compute_mean_reversion(slug_returns))
    signals.append(compute_relative_momentum(all_returns_df, slug))

    payload = build_signals_json(slug, signals)

    output_dir = get_asset_analysis_dir(slug, DATE)
    output_path = os.path.join(output_dir, "signals.json")
    save_json(payload, output_path)

    # Summary
    pos = payload["signal_count"]["positive"]
    neg = payload["signal_count"]["negative"]
    neu = payload["signal_count"]["neutral"]
    print(f"[compute-signals] Technical signals: {pos} positive, {neg} negative, {neu} neutral")
    print(f"[compute-signals] Output: {output_path}")
    print("[compute-signals] Done. Agent must add macro/sentiment/valuation signals.")


if __name__ == "__main__":
    main()
