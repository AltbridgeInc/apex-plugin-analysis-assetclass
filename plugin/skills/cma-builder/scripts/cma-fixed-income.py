#!/usr/bin/env python3
"""
Yield-based CMA computation for fixed income asset classes.

Applicable slugs: short-treasury, interm-treasury, long-treasury,
                  ig-corps, hy-corps, intl-sovereign-bonds,
                  intl-corps, usd-em-debt

Reads:
  .analysis/saa/{DATE}/macro/macro-view.json
  .analysis/saa/{DATE}/asset-classes/{slug}/historical-stats.json
  .analysis/saa/{DATE}/asset-classes/{slug}/signals.json

Writes:
  .analysis/saa/{DATE}/asset-classes/{slug}/cma.json

Usage:
  python cma-fixed-income.py --slug long-treasury \
      --yield-to-worst 0.0458 \
      --duration 17.0 \
      --oas-spread 0.0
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
    FIXED_INCOME_SLUGS,
    load_macro_view,
    get_asset_analysis_dir,
    get_analysis_dir,
    save_json,
)

DATE = os.environ.get("SAA_DATE", date.today().strftime("%Y%m%d"))

# Approximate effective durations by slug
DEFAULT_DURATION = {
    "short-treasury":       2.0,
    "interm-treasury":      7.0,
    "long-treasury":       17.0,
    "ig-corps":             8.5,
    "hy-corps":             3.8,
    "intl-sovereign-bonds": 7.5,
    "intl-corps":           6.8,
    "usd-em-debt":          7.2,
}

# Default YTW priors (use only if not provided by agent)
DEFAULT_YTW = {
    "short-treasury":       0.042,
    "interm-treasury":      0.043,
    "long-treasury":        0.046,
    "ig-corps":             0.054,
    "hy-corps":             0.075,
    "intl-sovereign-bonds": 0.038,
    "intl-corps":           0.046,
    "usd-em-debt":          0.065,
}

# Default OAS spread priors (over Treasury)
DEFAULT_OAS = {
    "short-treasury":       0.000,
    "interm-treasury":      0.000,
    "long-treasury":        0.000,
    "ig-corps":             0.010,
    "hy-corps":             0.038,
    "intl-sovereign-bonds": 0.010,
    "intl-corps":           0.012,
    "usd-em-debt":          0.030,
}

# Currency drag for non-USD fixed income (hedged estimation)
CURRENCY_DRAG = {
    "intl-sovereign-bonds": 0.003,
    "intl-corps":           0.003,
}

REGIME_SCENARIO_PROBS = {
    "expansion":  {"bull": 0.25, "base": 0.50, "bear": 0.25},
    "late-cycle": {"bull": 0.20, "base": 0.45, "bear": 0.35},
    "recession":  {"bull": 0.45, "base": 0.40, "bear": 0.15},  # treasuries rally in recession
    "recovery":   {"bull": 0.25, "base": 0.50, "bear": 0.25},
}

# For credit (HY, IG), flip recession probs — credit sells off
CREDIT_SLUGS = {"hy-corps", "ig-corps", "usd-em-debt"}

CREDIT_RECESSION_PROBS = {"bull": 0.10, "base": 0.35, "bear": 0.55}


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


def estimate_rate_change(macro_view: dict, slug: str) -> float:
    """
    Estimate the expected change in the relevant benchmark rate over 3 years.
    Uses Fed direction from macro-view and term structure.
    Returns the expected change in yield (positive = rates rise).
    """
    direction = macro_view.get("monetary_policy", {}).get("direction", "on-hold")
    us_10y = macro_view.get("key_rates", {}).get("us_10y", 4.36) / 100.0

    if direction == "cutting":
        # Expect 10Y to fall 75–100 bps over 3Y in cutting cycle
        return -0.0075 if slug in {"long-treasury", "interm-treasury"} else -0.005
    elif direction == "hiking":
        return 0.0075 if slug in {"long-treasury", "interm-treasury"} else 0.005
    else:  # on-hold
        return 0.00


def estimate_spread_change(macro_view: dict, slug: str) -> float:
    """
    Estimate expected OAS spread change over 3Y based on financial conditions.
    Returns change in spread (positive = spreads widen = return headwind for credit).
    """
    conditions = macro_view.get("financial_conditions", {}).get("tight_loose", "neutral")
    regime = macro_view.get("regime", "expansion")

    if slug in {"short-treasury", "interm-treasury", "long-treasury"}:
        return 0.0  # No credit spread component

    if regime == "recession":
        # Spreads blow out significantly
        if slug == "hy-corps":
            return 0.03
        elif slug in {"ig-corps", "usd-em-debt"}:
            return 0.015
        else:
            return 0.008
    elif regime == "recovery":
        # Spreads compress
        if slug == "hy-corps":
            return -0.015
        elif slug in {"ig-corps", "usd-em-debt"}:
            return -0.008
        else:
            return -0.005
    elif conditions == "tight":
        if slug == "hy-corps":
            return 0.01
        else:
            return 0.005
    elif conditions == "loose":
        if slug == "hy-corps":
            return -0.005
        else:
            return -0.003
    else:
        return 0.0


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
    if slug in {"long-treasury", "interm-treasury"} and regime == "recession":
        upside = 0.08  # Treasuries rally hard in recession
        downside = 0.04
    elif slug == "hy-corps" and regime in {"recession", "late-cycle"}:
        upside = 0.05
        downside = 0.12
    else:
        upside = 0.04
        downside = 0.05

    return {
        "bull": {
            "probability": probs["bull"],
            "return": round(base_return + upside, 4),
            "description": "Rates fall faster than expected; spreads compress",
        },
        "base": {
            "probability": probs["base"],
            "return": round(base_return, 4),
            "description": "Rate path in line with CMA assumptions",
        },
        "bear": {
            "probability": probs["bear"],
            "return": round(base_return - downside, 4),
            "description": "Rates rise unexpectedly or credit spreads widen sharply",
        },
    }


def validate_cma(cma: dict) -> list:
    warnings = []
    er = cma["expected_return_nominal"]
    vol = cma["volatility"]
    scenarios = cma["scenarios"]

    if not (-0.15 <= er <= 0.15):
        warnings.append(f"Expected return {er:.1%} outside [-15%, +15%] for fixed income")
    if vol <= 0:
        warnings.append("Volatility must be > 0")
    prob_sum = sum(s["probability"] for s in scenarios.values())
    if abs(prob_sum - 1.0) > 0.01:
        warnings.append(f"Scenario probabilities sum to {prob_sum:.3f}")
    if scenarios["bear"]["return"] >= scenarios["base"]["return"]:
        warnings.append("Bear >= base return")
    if scenarios["bull"]["return"] <= scenarios["base"]["return"]:
        warnings.append("Bull <= base return")

    return warnings


def main():
    parser = argparse.ArgumentParser(description="Build fixed income CMA using yield-based method")
    parser.add_argument("--slug", required=True, help="Fixed income asset class slug")
    parser.add_argument("--yield-to-worst", type=float, help="Current YTW (e.g. 0.0458)")
    parser.add_argument("--duration", type=float, help="Effective duration in years (e.g. 17.0)")
    parser.add_argument("--oas-spread", type=float, help="Current OAS spread (e.g. 0.010 for 100bps)")
    parser.add_argument("--horizon", type=int, default=3, help="Forecast horizon (default: 3)")
    args = parser.parse_args()

    slug = args.slug
    if slug not in FIXED_INCOME_SLUGS:
        print(f"[cma-fixed-income] ERROR: '{slug}' is not a fixed income slug.", file=sys.stderr)
        sys.exit(1)

    print(f"[cma-fixed-income] Building CMA for {slug} | SAA_DATE={DATE}")

    analysis_dir = get_analysis_dir(DATE)

    try:
        macro_view = load_macro_view(analysis_dir)
    except FileNotFoundError as exc:
        print(f"[cma-fixed-income] ERROR: {exc}", file=sys.stderr)
        sys.exit(1)

    hist_stats = load_historical_stats(slug, analysis_dir)
    signals = load_signals(slug, analysis_dir)

    regime = macro_view.get("regime", "expansion")
    current_cpi = macro_view.get("inflation", {}).get("cpi_yoy", 2.5) / 100.0

    # Component inputs
    ytw = args.yield_to_worst if args.yield_to_worst is not None else DEFAULT_YTW.get(slug, 0.04)
    duration = args.duration if args.duration is not None else DEFAULT_DURATION.get(slug, 5.0)
    oas = args.oas_spread if args.oas_spread is not None else DEFAULT_OAS.get(slug, 0.0)

    # Rate change assumption
    rate_change = estimate_rate_change(macro_view, slug)
    # Duration risk (annualized): loss from rate change, spread over horizon
    duration_risk_annual = -duration * rate_change / args.horizon

    # Spread change
    spread_change = estimate_spread_change(macro_view, slug)
    spread_adj_annual = -duration * spread_change / args.horizon

    # Currency drag
    currency = -CURRENCY_DRAG.get(slug, 0.0)

    # Base expected return
    base_return = ytw + duration_risk_annual + spread_adj_annual + currency

    # Volatility
    hist_vol = hist_stats.get("annualized_volatility", 0.06)
    volatility = hist_vol  # Fixed income vol is relatively stable; use historical

    # Sharpe forward
    rf_rate = macro_view.get("key_rates", {}).get("us_3m", 4.32) / 100.0
    sharpe_forward = (base_return - rf_rate) / volatility if volatility > 0 else 0.0

    # Real return
    expected_return_real = base_return - current_cpi

    # Scenarios
    composite_signal = signals.get("composite_signal", "neutral")
    if slug in CREDIT_SLUGS and regime == "recession":
        base_probs = CREDIT_RECESSION_PROBS
    else:
        base_probs = REGIME_SCENARIO_PROBS.get(regime, {"bull": 0.25, "base": 0.50, "bear": 0.25})
    adj_probs = adjust_scenario_probs(base_probs, composite_signal)
    scenarios = build_scenarios(base_return, adj_probs, slug, regime)

    cma = {
        "asset_class": slug,
        "ticker": ETF_UNIVERSE.get(slug, ""),
        "date": date.today().strftime("%Y-%m-%d"),
        "horizon_years": args.horizon,
        "methodology": "yield-based",
        "expected_return_nominal": round(base_return, 4),
        "expected_return_real": round(expected_return_real, 4),
        "volatility": round(volatility, 4),
        "sharpe_ratio_forward": round(sharpe_forward, 3),
        "components": {
            "yield_to_worst": round(ytw, 4),
            "duration_risk_annual": round(duration_risk_annual, 4),
            "spread_adjustment_annual": round(spread_adj_annual, 4),
            "currency": round(currency, 4),
            "oas_current": round(oas, 4),
            "rate_change_assumption_3y": round(rate_change, 4),
        },
        "regime": regime,
        "composite_signal": composite_signal,
        "scenarios": scenarios,
    }

    warnings = validate_cma(cma)
    if warnings:
        cma["validation_warnings"] = warnings
        for w in warnings:
            print(f"[cma-fixed-income] WARNING: {w}")

    output_dir = get_asset_analysis_dir(slug, DATE)
    output_path = os.path.join(output_dir, "cma.json")
    save_json(cma, output_path)

    print(f"[cma-fixed-income] Expected return: {base_return:.2%} | Vol: {volatility:.2%} | Sharpe: {sharpe_forward:.2f}")
    print(f"[cma-fixed-income] Regime: {regime} | Signal: {composite_signal}")
    print(f"[cma-fixed-income] Output: {output_path}")
    print("[cma-fixed-income] Done.")


if __name__ == "__main__":
    main()
