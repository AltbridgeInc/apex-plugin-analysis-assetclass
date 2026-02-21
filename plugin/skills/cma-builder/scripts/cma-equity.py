#!/usr/bin/env python3
"""
Building-block CMA computation for equity asset classes.

Applicable slugs: us-large-cap, us-small-cap, us-value, us-growth,
                  intl-developed, emerging-markets

Reads:
  .analysis/saa/{DATE}/macro/macro-view.json
  .analysis/saa/{DATE}/asset-classes/{slug}/historical-stats.json
  .analysis/saa/{DATE}/asset-classes/{slug}/signals.json

Writes:
  .analysis/saa/{DATE}/asset-classes/{slug}/cma.json

Usage:
  python cma-equity.py --slug us-large-cap \
      --dividend-yield 0.014 \
      --earnings-growth 0.075 \
      --current-pe 21.5 \
      --target-pe 18.0

  All component arguments are optional; defaults are applied from historical context
  and the agent should supply current values via web search.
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
    EQUITY_SLUGS,
    load_macro_view,
    get_asset_analysis_dir,
    get_analysis_dir,
    save_json,
)

DATE = os.environ.get("SAA_DATE", date.today().strftime("%Y%m%d"))

# Regime-based return adjustments (additive, annualized)
REGIME_RETURN_ADJ = {
    "expansion":  0.005,
    "late-cycle": -0.015,
    "recession":  -0.040,
    "recovery":    0.020,
}

# Regime-based volatility adjustments (additive, annualized)
REGIME_VOL_ADJ = {
    "expansion":  0.00,
    "late-cycle": 0.01,
    "recession":  0.06,
    "recovery":  -0.02,
}

# Base scenario probabilities by regime
REGIME_SCENARIO_PROBS = {
    "expansion":  {"bull": 0.30, "base": 0.50, "bear": 0.20},
    "late-cycle": {"bull": 0.20, "base": 0.45, "bear": 0.35},
    "recession":  {"bull": 0.10, "base": 0.40, "bear": 0.50},
    "recovery":   {"bull": 0.35, "base": 0.50, "bear": 0.15},
}

# Default earnings growth priors if not supplied by agent
DEFAULT_GROWTH = {
    "us-large-cap":      0.075,
    "us-small-cap":      0.095,
    "us-value":          0.060,
    "us-growth":         0.115,
    "intl-developed":    0.065,
    "emerging-markets":  0.095,
}

# Default dividend yields
DEFAULT_DIV_YIELD = {
    "us-large-cap":      0.013,
    "us-small-cap":      0.012,
    "us-value":          0.022,
    "us-growth":         0.005,
    "intl-developed":    0.030,
    "emerging-markets":  0.028,
}

# Default currency drag for non-USD (positive = drag, deducted)
DEFAULT_CURRENCY_DRAG = {
    "intl-developed":   0.005,
    "emerging-markets": 0.010,
}


def load_historical_stats(slug: str, analysis_dir: str) -> dict:
    path = os.path.join(analysis_dir, "asset-classes", slug, "historical-stats.json")
    if not os.path.exists(path):
        print(f"[cma-equity] WARNING: historical-stats.json not found for {slug}. Using fallback vol.")
        return {}
    with open(path) as f:
        return json.load(f)


def load_signals(slug: str, analysis_dir: str) -> dict:
    path = os.path.join(analysis_dir, "asset-classes", slug, "signals.json")
    if not os.path.exists(path):
        print(f"[cma-equity] WARNING: signals.json not found for {slug}. Using neutral composite.")
        return {"composite_signal": "neutral"}
    with open(path) as f:
        return json.load(f)


def compute_valuation_change(current_pe: float, target_pe: float, horizon_years: int = 3) -> float:
    """Annualized P/E reversion over horizon."""
    if current_pe <= 0 or target_pe <= 0:
        return 0.0
    annual_change = (target_pe / current_pe) ** (1.0 / horizon_years) - 1.0
    return round(annual_change, 4)


def adjust_scenario_probs(base_probs: dict, composite_signal: str) -> dict:
    probs = dict(base_probs)
    if composite_signal == "positive":
        probs["bull"] = min(probs["bull"] + 0.05, 0.60)
        probs["bear"] = max(probs["bear"] - 0.05, 0.05)
    elif composite_signal == "negative":
        probs["bull"] = max(probs["bull"] - 0.05, 0.05)
        probs["bear"] = min(probs["bear"] + 0.05, 0.65)
    # Normalize to sum to 1
    total = sum(probs.values())
    return {k: round(v / total, 4) for k, v in probs.items()}


def build_scenarios(base_return: float, probs: dict, regime: str) -> dict:
    """
    Build bull/base/bear scenarios from the base expected return.
    """
    # Bear scenario more severe in recessions
    if regime == "recession":
        upside = 0.06
        downside = 0.10
    elif regime == "late-cycle":
        upside = 0.05
        downside = 0.08
    else:
        upside = 0.05
        downside = 0.06

    bull_return = round(base_return + upside, 4)
    bear_return = round(base_return - downside, 4)

    return {
        "bull": {
            "probability": probs["bull"],
            "return": bull_return,
            "description": "Risk environment improves; earnings beat consensus",
        },
        "base": {
            "probability": probs["base"],
            "return": round(base_return, 4),
            "description": "Current regime continues; returns in line with CMA",
        },
        "bear": {
            "probability": probs["bear"],
            "return": bear_return,
            "description": "Growth disappoints or financial conditions tighten sharply",
        },
    }


def validate_cma(cma: dict) -> list:
    warnings = []
    er = cma["expected_return_nominal"]
    vol = cma["volatility"]
    scenarios = cma["scenarios"]

    if not (-0.20 <= er <= 0.25):
        warnings.append(f"Expected return {er:.1%} is outside [-20%, +25%] sanity range")
    if vol <= 0:
        warnings.append("Volatility must be > 0")
    prob_sum = sum(s["probability"] for s in scenarios.values())
    if abs(prob_sum - 1.0) > 0.01:
        warnings.append(f"Scenario probabilities sum to {prob_sum:.3f}, not 1.0")
    if scenarios["bear"]["return"] >= scenarios["base"]["return"]:
        warnings.append("Bear scenario return >= base scenario return")
    if scenarios["bull"]["return"] <= scenarios["base"]["return"]:
        warnings.append("Bull scenario return <= base scenario return")

    return warnings


def main():
    parser = argparse.ArgumentParser(description="Build equity CMA using building-block method")
    parser.add_argument("--slug", required=True, help="Equity asset class slug")
    parser.add_argument("--dividend-yield", type=float, help="Current dividend yield (e.g. 0.014)")
    parser.add_argument("--earnings-growth", type=float, help="3Y fwd earnings growth estimate (e.g. 0.075)")
    parser.add_argument("--current-pe", type=float, help="Current forward P/E (e.g. 21.5)")
    parser.add_argument("--target-pe", type=float, help="Target / historical avg P/E (e.g. 18.0)")
    parser.add_argument("--horizon", type=int, default=3, help="Forecast horizon in years (default: 3)")
    args = parser.parse_args()

    slug = args.slug
    if slug not in EQUITY_SLUGS:
        print(f"[cma-equity] ERROR: '{slug}' is not an equity slug.", file=sys.stderr)
        print(f"[cma-equity] Equity slugs: {EQUITY_SLUGS}", file=sys.stderr)
        sys.exit(1)

    print(f"[cma-equity] Building CMA for {slug} | SAA_DATE={DATE}")

    analysis_dir = get_analysis_dir(DATE)

    # Load dependencies
    try:
        macro_view = load_macro_view(analysis_dir)
    except FileNotFoundError as exc:
        print(f"[cma-equity] ERROR: {exc}", file=sys.stderr)
        sys.exit(1)

    hist_stats = load_historical_stats(slug, analysis_dir)
    signals = load_signals(slug, analysis_dir)

    regime = macro_view.get("regime", "expansion")
    current_cpi = macro_view.get("inflation", {}).get("cpi_yoy", 2.5) / 100.0

    # Component inputs (prefer CLI args, fall back to defaults)
    div_yield = args.dividend_yield if args.dividend_yield is not None else DEFAULT_DIV_YIELD.get(slug, 0.015)
    earnings_growth = args.earnings_growth if args.earnings_growth is not None else DEFAULT_GROWTH.get(slug, 0.07)

    # Valuation change
    if args.current_pe and args.target_pe:
        val_change = compute_valuation_change(args.current_pe, args.target_pe, args.horizon)
    else:
        val_change = 0.0  # Neutral if no PE data supplied

    # Currency drag (only for non-USD assets)
    currency = -DEFAULT_CURRENCY_DRAG.get(slug, 0.0)
    # Adjust for DXY trend from macro view
    dxy_change = macro_view.get("financial_conditions", {}).get("dxy_12m_change", 0.0)
    if slug in ("intl-developed", "emerging-markets"):
        # Rising USD is a headwind for non-USD assets
        currency -= dxy_change * 0.5  # partial pass-through

    # Base expected return
    base_return = div_yield + earnings_growth + val_change + currency

    # Regime adjustment
    regime_adj = REGIME_RETURN_ADJ.get(regime, 0.0)
    adjusted_return = base_return + regime_adj

    # Volatility
    hist_vol = hist_stats.get("annualized_volatility", 0.18)
    vol_adj = REGIME_VOL_ADJ.get(regime, 0.0)
    volatility = hist_vol + vol_adj

    # Sharpe (forward)
    rf_rate = macro_view.get("key_rates", {}).get("us_3m", 4.32) / 100.0
    sharpe_forward = (adjusted_return - rf_rate) / volatility if volatility > 0 else 0.0

    # Real return
    expected_return_real = adjusted_return - current_cpi

    # Scenarios
    composite_signal = signals.get("composite_signal", "neutral")
    base_probs = REGIME_SCENARIO_PROBS.get(regime, {"bull": 0.25, "base": 0.50, "bear": 0.25})
    adj_probs = adjust_scenario_probs(base_probs, composite_signal)
    scenarios = build_scenarios(adjusted_return, adj_probs, regime)

    cma = {
        "asset_class": slug,
        "ticker": ETF_UNIVERSE.get(slug, ""),
        "date": date.today().strftime("%Y-%m-%d"),
        "horizon_years": args.horizon,
        "methodology": "building-block",
        "expected_return_nominal": round(adjusted_return, 4),
        "expected_return_real": round(expected_return_real, 4),
        "volatility": round(volatility, 4),
        "sharpe_ratio_forward": round(sharpe_forward, 3),
        "components": {
            "income_yield": round(div_yield, 4),
            "growth": round(earnings_growth, 4),
            "valuation_change": round(val_change, 4),
            "currency": round(currency, 4),
            "regime_adjustment": round(regime_adj, 4),
        },
        "regime": regime,
        "composite_signal": composite_signal,
        "scenarios": scenarios,
    }

    # Validate
    warnings = validate_cma(cma)
    if warnings:
        cma["validation_warnings"] = warnings
        for w in warnings:
            print(f"[cma-equity] WARNING: {w}")

    output_dir = get_asset_analysis_dir(slug, DATE)
    output_path = os.path.join(output_dir, "cma.json")
    save_json(cma, output_path)

    print(f"[cma-equity] Expected return: {adjusted_return:.2%} | Vol: {volatility:.2%} | Sharpe: {sharpe_forward:.2f}")
    print(f"[cma-equity] Regime: {regime} | Signal: {composite_signal}")
    print(f"[cma-equity] Output: {output_path}")
    print("[cma-equity] Done.")


if __name__ == "__main__":
    main()
