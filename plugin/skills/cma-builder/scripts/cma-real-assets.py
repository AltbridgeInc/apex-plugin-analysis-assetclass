#!/usr/bin/env python3
"""
Real asset CMA computation for reits, gold, and commodities.
Also handles cash (BIL) as a trivial case.

Reads:
  .analysis/saa/{DATE}/macro/macro-view.json
  .analysis/saa/{DATE}/asset-classes/{slug}/historical-stats.json
  .analysis/saa/{DATE}/asset-classes/{slug}/signals.json

Writes:
  .analysis/saa/{DATE}/asset-classes/{slug}/cma.json

Usage:
  # REITs
  python cma-real-assets.py --slug reits --cap-rate 0.055 --noi-growth 0.04

  # Gold
  python cma-real-assets.py --slug gold

  # Commodities
  python cma-real-assets.py --slug commodities --roll-yield -0.02

  # Cash
  python cma-real-assets.py --slug cash
"""

import argparse
import json
import os
import sys
from datetime import date

_HERE = os.path.dirname(os.path.abspath(__file__))
_COMMON = os.path.abspath(os.path.join(_HERE, "../../historical-analysis/scripts"))
sys.path.insert(0, _COMMON)
from common import (
    ETF_UNIVERSE,
    REAL_ASSET_SLUGS,
    CASH_SLUGS,
    load_macro_view,
    get_asset_analysis_dir,
    get_analysis_dir,
    save_json,
)

DATE = os.environ.get("SAA_DATE", date.today().strftime("%Y%m%d"))

REAL_ASSET_SLUGS_ALL = REAL_ASSET_SLUGS + CASH_SLUGS

REGIME_SCENARIO_PROBS = {
    "expansion":  {"bull": 0.30, "base": 0.50, "bear": 0.20},
    "late-cycle": {"bull": 0.30, "base": 0.45, "bear": 0.25},
    "recession":  {"bull": 0.20, "base": 0.40, "bear": 0.40},
    "recovery":   {"bull": 0.25, "base": 0.50, "bear": 0.25},
}


def load_historical_stats(slug: str, analysis_dir: str) -> dict:
    path = os.path.join(analysis_dir, "asset-classes", slug, "historical-stats.json")
    if not os.path.exists(path):
        return {}
    with open(path) as f:
        return json.load(f)


def load_signals(slug: str, analysis_dir: str) -> dict:
    path = os.path.join(analysis_dir, "asset-classes", slug, "signals.json")
    if not os.path.exists(path):
        return {"composite_signal": "neutral"}
    with open(path) as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# REITs
# ---------------------------------------------------------------------------

def compute_reits_cma(macro_view: dict, hist_stats: dict, signals: dict,
                      cap_rate: float, noi_growth: float, horizon: int) -> dict:
    """
    REITs building block: cap rate + NOI growth – rate drag ± valuation
    """
    regime = macro_view.get("regime", "expansion")

    # Rate drag: REITs are rate-sensitive (~5–7Y implicit duration)
    direction = macro_view.get("monetary_policy", {}).get("direction", "on-hold")
    us_10y = macro_view.get("key_rates", {}).get("us_10y", 4.36) / 100.0

    if direction == "cutting":
        rate_change = -0.005
    elif direction == "hiking":
        rate_change = 0.007
    else:
        rate_change = 0.002  # slight drift upward in on-hold

    implicit_duration = 6.0
    rate_drag = -implicit_duration * rate_change / horizon

    # Base return
    base_return = cap_rate + noi_growth + rate_drag

    # Regime adjustment
    if regime == "recession":
        base_return -= 0.025  # earnings hit + spread widening
    elif regime == "recovery":
        base_return += 0.015

    return base_return, {
        "cap_rate": round(cap_rate, 4),
        "noi_growth": round(noi_growth, 4),
        "rate_drag_annual": round(rate_drag, 4),
        "regime_adjustment": round(-0.025 if regime == "recession" else 0.015 if regime == "recovery" else 0.0, 4),
    }


# ---------------------------------------------------------------------------
# Gold
# ---------------------------------------------------------------------------

def compute_gold_cma(macro_view: dict, hist_stats: dict, signals: dict, horizon: int) -> tuple:
    """
    Gold: real rate effect + inflation hedge + USD effect + convenience yield
    """
    tips_10y = macro_view.get("key_rates", {}).get("tips_10y_real", 2.01) / 100.0
    cpi_yoy = macro_view.get("inflation", {}).get("cpi_yoy", 2.5) / 100.0
    dxy_change = macro_view.get("financial_conditions", {}).get("dxy_12m_change", 0.0)
    direction = macro_view.get("monetary_policy", {}).get("direction", "on-hold")

    # Real rate effect: negative real rates = positive for gold
    # For every 100 bps rise in TIPS → ~10–15% decline in gold (annualized ~3–5%)
    if direction == "cutting":
        expected_tips_change = -0.008
    elif direction == "hiking":
        expected_tips_change = 0.006
    else:
        expected_tips_change = 0.0

    real_rate_effect = -expected_tips_change * 10.0 / horizon  # approximate

    # Inflation hedge: kicks in above 2.5% CPI
    inflation_hedge = max(0.0, (cpi_yoy - 0.025) * 0.5)

    # USD effect: rising dollar is headwind
    usd_effect = -dxy_change * 0.6

    # Convenience yield approximation (gold lease rate)
    convenience_yield = 0.005

    base_return = real_rate_effect + inflation_hedge + usd_effect + convenience_yield

    components = {
        "real_rate_effect": round(real_rate_effect, 4),
        "inflation_hedge": round(inflation_hedge, 4),
        "usd_effect": round(usd_effect, 4),
        "convenience_yield": round(convenience_yield, 4),
    }
    return base_return, components


# ---------------------------------------------------------------------------
# Commodities
# ---------------------------------------------------------------------------

def compute_commodities_cma(macro_view: dict, hist_stats: dict, signals: dict,
                             roll_yield: float, horizon: int) -> tuple:
    """
    Commodities: roll yield + spot price change + collateral yield
    """
    regime = macro_view.get("regime", "expansion")
    cpi_yoy = macro_view.get("inflation", {}).get("cpi_yoy", 2.5) / 100.0

    # Collateral yield = T-bill rate
    collateral_yield = macro_view.get("key_rates", {}).get("us_3m", 4.32) / 100.0

    # Spot price change by regime
    spot_change_map = {
        "expansion":  0.06,
        "late-cycle": 0.10,
        "recession":  -0.12,
        "recovery":   0.04,
    }
    spot_change = spot_change_map.get(regime, 0.05)

    base_return = roll_yield + spot_change + collateral_yield

    components = {
        "roll_yield": round(roll_yield, 4),
        "spot_price_change_regime": round(spot_change, 4),
        "collateral_yield": round(collateral_yield, 4),
    }
    return base_return, components


# ---------------------------------------------------------------------------
# Cash
# ---------------------------------------------------------------------------

def compute_cash_cma(macro_view: dict) -> tuple:
    """Cash = current 3M T-bill yield."""
    tbill_yield = macro_view.get("key_rates", {}).get("us_3m", 4.32) / 100.0
    direction = macro_view.get("monetary_policy", {}).get("direction", "on-hold")
    # Adjust for expected rate path
    if direction == "cutting":
        tbill_yield -= 0.005  # slight decline expected
    elif direction == "hiking":
        tbill_yield += 0.003

    base_return = tbill_yield
    components = {
        "current_3m_yield": round(macro_view.get("key_rates", {}).get("us_3m", 4.32) / 100.0, 4),
        "policy_direction_adj": round(base_return - macro_view.get("key_rates", {}).get("us_3m", 4.32) / 100.0, 4),
    }
    return base_return, components


# ---------------------------------------------------------------------------
# Shared scenario and validation logic
# ---------------------------------------------------------------------------

def adjust_scenario_probs(base_probs: dict, composite_signal: str) -> dict:
    probs = dict(base_probs)
    if composite_signal == "positive":
        probs["bull"] = min(probs["bull"] + 0.05, 0.65)
        probs["bear"] = max(probs["bear"] - 0.05, 0.05)
    elif composite_signal == "negative":
        probs["bull"] = max(probs["bull"] - 0.05, 0.05)
        probs["bear"] = min(probs["bear"] + 0.05, 0.65)
    total = sum(probs.values())
    return {k: round(v / total, 4) for k, v in probs.items()}


def build_scenarios(base_return: float, probs: dict, slug: str, regime: str) -> dict:
    if slug == "gold":
        upside, downside = 0.10, 0.08
    elif slug == "commodities":
        upside, downside = 0.12, 0.15
    elif slug == "reits":
        upside, downside = 0.07, 0.10
    else:  # cash
        upside, downside = 0.005, 0.005

    return {
        "bull": {
            "probability": probs["bull"],
            "return": round(base_return + upside, 4),
            "description": "Favorable inflation/rate backdrop; supply constraints",
        },
        "base": {
            "probability": probs["base"],
            "return": round(base_return, 4),
            "description": "Current regime conditions persist",
        },
        "bear": {
            "probability": probs["bear"],
            "return": round(base_return - downside, 4),
            "description": "Demand collapses or rate/USD headwinds intensify",
        },
    }


def validate_cma(cma: dict) -> list:
    warnings = []
    er = cma["expected_return_nominal"]
    vol = cma["volatility"]
    scenarios = cma["scenarios"]
    if not (-0.25 <= er <= 0.25):
        warnings.append(f"Expected return {er:.1%} outside [-25%, +25%]")
    if vol < 0:
        warnings.append("Volatility must be >= 0")
    prob_sum = sum(s["probability"] for s in scenarios.values())
    if abs(prob_sum - 1.0) > 0.01:
        warnings.append(f"Scenario probabilities sum to {prob_sum:.3f}")
    return warnings


def main():
    parser = argparse.ArgumentParser(description="Build real asset / cash CMA")
    parser.add_argument("--slug", required=True, help="Slug: reits | gold | commodities | cash")
    parser.add_argument("--cap-rate", type=float, default=0.055, help="REITs: cap rate (e.g. 0.055)")
    parser.add_argument("--noi-growth", type=float, default=0.04, help="REITs: NOI growth (e.g. 0.04)")
    parser.add_argument("--roll-yield", type=float, default=-0.01, help="Commodities: roll yield (e.g. -0.01)")
    parser.add_argument("--horizon", type=int, default=3, help="Forecast horizon years (default: 3)")
    args = parser.parse_args()

    slug = args.slug
    if slug not in REAL_ASSET_SLUGS_ALL:
        print(f"[cma-real-assets] ERROR: '{slug}' not in {REAL_ASSET_SLUGS_ALL}", file=sys.stderr)
        sys.exit(1)

    print(f"[cma-real-assets] Building CMA for {slug} | SAA_DATE={DATE}")

    analysis_dir = get_analysis_dir(DATE)
    try:
        macro_view = load_macro_view(analysis_dir)
    except FileNotFoundError as exc:
        print(f"[cma-real-assets] ERROR: {exc}", file=sys.stderr)
        sys.exit(1)

    hist_stats = load_historical_stats(slug, analysis_dir)
    signals = load_signals(slug, analysis_dir)

    regime = macro_view.get("regime", "expansion")
    current_cpi = macro_view.get("inflation", {}).get("cpi_yoy", 2.5) / 100.0
    rf_rate = macro_view.get("key_rates", {}).get("us_3m", 4.32) / 100.0

    # Compute base return and components per slug
    if slug == "reits":
        methodology = "cap-rate-based"
        base_return, components = compute_reits_cma(
            macro_view, hist_stats, signals, args.cap_rate, args.noi_growth, args.horizon
        )
        hist_vol = hist_stats.get("annualized_volatility", 0.18)
    elif slug == "gold":
        methodology = "macro-sensitivity"
        base_return, components = compute_gold_cma(macro_view, hist_stats, signals, args.horizon)
        hist_vol = hist_stats.get("annualized_volatility", 0.15)
    elif slug == "commodities":
        methodology = "roll-yield-spot-collateral"
        base_return, components = compute_commodities_cma(
            macro_view, hist_stats, signals, args.roll_yield, args.horizon
        )
        hist_vol = hist_stats.get("annualized_volatility", 0.20)
    else:  # cash
        methodology = "current-yield"
        base_return, components = compute_cash_cma(macro_view)
        hist_vol = 0.002  # Near-zero for cash

    volatility = hist_vol
    sharpe_forward = (base_return - rf_rate) / volatility if volatility > 0 else 0.0
    expected_return_real = base_return - current_cpi

    composite_signal = signals.get("composite_signal", "neutral")
    base_probs = REGIME_SCENARIO_PROBS.get(regime, {"bull": 0.25, "base": 0.50, "bear": 0.25})
    adj_probs = adjust_scenario_probs(base_probs, composite_signal)
    scenarios = build_scenarios(base_return, adj_probs, slug, regime)

    cma = {
        "asset_class": slug,
        "ticker": ETF_UNIVERSE.get(slug, ""),
        "date": date.today().strftime("%Y-%m-%d"),
        "horizon_years": args.horizon,
        "methodology": methodology,
        "expected_return_nominal": round(base_return, 4),
        "expected_return_real": round(expected_return_real, 4),
        "volatility": round(volatility, 4),
        "sharpe_ratio_forward": round(sharpe_forward, 3),
        "components": components,
        "regime": regime,
        "composite_signal": composite_signal,
        "scenarios": scenarios,
    }

    warnings = validate_cma(cma)
    if warnings:
        cma["validation_warnings"] = warnings
        for w in warnings:
            print(f"[cma-real-assets] WARNING: {w}")

    output_dir = get_asset_analysis_dir(slug, DATE)
    output_path = os.path.join(output_dir, "cma.json")
    save_json(cma, output_path)

    print(f"[cma-real-assets] Expected return: {base_return:.2%} | Vol: {volatility:.2%} | Sharpe: {sharpe_forward:.2f}")
    print(f"[cma-real-assets] Regime: {regime} | Signal: {composite_signal}")
    print(f"[cma-real-assets] Output: {output_path}")
    print("[cma-real-assets] Done.")


if __name__ == "__main__":
    main()
