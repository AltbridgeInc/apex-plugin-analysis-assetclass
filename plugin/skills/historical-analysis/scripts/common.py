#!/usr/bin/env python3
"""
Shared utilities for all asset class analysis scripts.

Provides:
  - ETF universe definition (18 slugs)
  - Path helpers
  - Monthly return loading
  - Historical statistics computation
  - Correlation computation
"""

import json
import os
from datetime import date
from typing import Optional

import numpy as np
import pandas as pd
from scipy import stats


# ---------------------------------------------------------------------------
# Asset class universe
# ---------------------------------------------------------------------------

ETF_UNIVERSE = {
    "us-large-cap":          "SPY",
    "us-small-cap":          "IWM",
    "us-value":              "IVE",
    "us-growth":             "IVW",
    "intl-developed":        "EFA",
    "emerging-markets":      "EEM",
    "short-treasury":        "SHY",
    "interm-treasury":       "IEF",
    "long-treasury":         "TLT",
    "ig-corps":              "LQD",
    "hy-corps":              "HYG",
    "intl-sovereign-bonds":  "BWX",
    "intl-corps":            "PICB",
    "usd-em-debt":           "EMB",
    "reits":                 "VNQ",
    "gold":                  "GLD",
    "commodities":           "DJP",
    "cash":                  "BIL",
}

SLUGS = list(ETF_UNIVERSE.keys())
N = len(SLUGS)  # 18

EQUITY_SLUGS = [
    "us-large-cap", "us-small-cap", "us-value", "us-growth",
    "intl-developed", "emerging-markets",
]
FIXED_INCOME_SLUGS = [
    "short-treasury", "interm-treasury", "long-treasury",
    "ig-corps", "hy-corps", "intl-sovereign-bonds", "intl-corps", "usd-em-debt",
]
REAL_ASSET_SLUGS = ["reits", "gold", "commodities"]
CASH_SLUGS = ["cash"]


# ---------------------------------------------------------------------------
# Path helpers
# ---------------------------------------------------------------------------

def _find_workspace_root(start: str) -> str:
    """Walk up from start until we find the .data directory or exhaust the tree."""
    current = os.path.abspath(start)
    for _ in range(10):
        if os.path.isdir(os.path.join(current, ".data")) or os.path.isdir(os.path.join(current, "apex")):
            return current
        parent = os.path.dirname(current)
        if parent == current:
            break
        current = parent
    # Fallback: use cwd
    return os.getcwd()


_WORKSPACE_ROOT = None


def _workspace_root() -> str:
    global _WORKSPACE_ROOT
    if _WORKSPACE_ROOT is None:
        _WORKSPACE_ROOT = _find_workspace_root(__file__)
    return _WORKSPACE_ROOT


def get_data_dir(date_str: Optional[str] = None) -> str:
    """Return the .data/saa/{DATE}/ path, creating it if necessary."""
    date_str = date_str or os.environ.get("SAA_DATE", date.today().strftime("%Y%m%d"))
    path = os.path.join(_workspace_root(), ".data", "saa", date_str)
    os.makedirs(path, exist_ok=True)
    return path


def get_analysis_dir(date_str: Optional[str] = None) -> str:
    """Return the .analysis/saa/{DATE}/ path, creating it if necessary."""
    date_str = date_str or os.environ.get("SAA_DATE", date.today().strftime("%Y%m%d"))
    path = os.path.join(_workspace_root(), ".analysis", "saa", date_str)
    os.makedirs(path, exist_ok=True)
    return path


def get_prices_dir(date_str: Optional[str] = None) -> str:
    """Return .data/saa/{DATE}/prices/ path."""
    path = os.path.join(get_data_dir(date_str), "prices")
    os.makedirs(path, exist_ok=True)
    return path


def get_asset_analysis_dir(slug: str, date_str: Optional[str] = None) -> str:
    """Return .analysis/saa/{DATE}/asset-classes/{slug}/ path."""
    path = os.path.join(get_analysis_dir(date_str), "asset-classes", slug)
    os.makedirs(path, exist_ok=True)
    return path


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

def load_monthly_returns(slug: str, data_dir: Optional[str] = None) -> pd.Series:
    """
    Load {slug}-monthly.json and return a pd.Series indexed by date strings.

    Raises FileNotFoundError if the file does not exist.
    """
    if data_dir is None:
        data_dir = get_data_dir()
    prices_dir = os.path.join(data_dir, "prices")
    path = os.path.join(prices_dir, f"{slug}-monthly.json")
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Monthly returns file not found: {path}\n"
            f"Run fetch-market-data.py first."
        )
    with open(path) as f:
        payload = json.load(f)
    dates = payload["dates"]
    returns = payload["returns"]
    series = pd.Series(data=returns, index=pd.to_datetime(dates), name=slug)
    return series


def load_all_monthly_returns(data_dir: Optional[str] = None) -> pd.DataFrame:
    """
    Load all 18 monthly return series and align to the common (inner-join) period.

    Returns a DataFrame with columns = SLUGS, index = DatetimeIndex (month-end).
    Missing slugs are silently dropped with a warning.
    """
    if data_dir is None:
        data_dir = get_data_dir()

    series_list = []
    for slug in SLUGS:
        try:
            s = load_monthly_returns(slug, data_dir)
            series_list.append(s)
        except FileNotFoundError as exc:
            print(f"[common] WARNING: {exc}")

    if not series_list:
        raise RuntimeError("No monthly return files found. Run fetch-market-data.py first.")

    df = pd.concat(series_list, axis=1)
    df = df.dropna()  # inner-join alignment
    return df


def load_macro_view(analysis_dir: Optional[str] = None) -> dict:
    """
    Load .analysis/saa/{DATE}/macro/macro-view.json.

    Raises FileNotFoundError if the file does not exist (run macro command first).
    """
    if analysis_dir is None:
        analysis_dir = get_analysis_dir()
    path = os.path.join(analysis_dir, "macro", "macro-view.json")
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"macro-view.json not found: {path}\n"
            f"Run the macro command first."
        )
    with open(path) as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# Historical statistics
# ---------------------------------------------------------------------------

def compute_historical_stats(
    returns_series: pd.Series,
    rf_rate: float = 0.0,
    slug: Optional[str] = None,
    ticker: Optional[str] = None,
) -> dict:
    """
    Compute annualized historical statistics from a monthly return series.

    Args:
        returns_series: pd.Series of monthly returns (e.g. 0.012 = 1.2%)
        rf_rate: annualized risk-free rate for Sharpe computation
        slug: asset class slug (for output metadata)
        ticker: ETF ticker (for output metadata)

    Returns:
        dict matching the historical-stats.json schema
    """
    r = returns_series.dropna()
    if len(r) < 12:
        raise ValueError(f"Insufficient data for {slug}: only {len(r)} months")

    # Annualized return (geometric)
    cum_return = (1 + r).prod()
    n_years = len(r) / 12.0
    ann_return = cum_return ** (1.0 / n_years) - 1.0

    # Annualized volatility
    ann_vol = r.std() * np.sqrt(12)

    # Sharpe ratio
    rf_monthly = rf_rate / 12.0
    excess_monthly = r - rf_monthly
    ann_excess = excess_monthly.mean() * 12
    sharpe = ann_excess / ann_vol if ann_vol > 0 else 0.0

    # Max drawdown
    cum_wealth = (1 + r).cumprod()
    rolling_max = cum_wealth.cummax()
    drawdowns = cum_wealth / rolling_max - 1.0
    max_drawdown = drawdowns.min()

    # Rolling 1-year windows
    rolling_1y = r.rolling(12).apply(lambda x: (1 + x).prod() - 1, raw=True).dropna()
    best_1y = rolling_1y.max()
    worst_1y = rolling_1y.min()

    # Rolling 3-year windows (annualized)
    rolling_3y = (
        r.rolling(36)
        .apply(lambda x: (1 + x).prod() ** (1 / 3) - 1, raw=True)
        .dropna()
    )
    best_3y = rolling_3y.max() if len(rolling_3y) > 0 else float("nan")
    worst_3y = rolling_3y.min() if len(rolling_3y) > 0 else float("nan")

    # VaR and CVaR (95%, monthly)
    var_95 = float(np.percentile(r, 5))
    cvar_95 = float(r[r <= var_95].mean())

    # Skewness and kurtosis
    skewness = float(stats.skew(r))
    excess_kurtosis = float(stats.kurtosis(r))  # excess kurtosis by default

    # % positive months
    pct_positive = float((r > 0).sum() / len(r))

    return {
        "slug": slug or str(returns_series.name),
        "ticker": ticker or ETF_UNIVERSE.get(slug, ""),
        "date": date.today().strftime("%Y-%m-%d"),
        "period_start": str(r.index[0].date()),
        "period_end": str(r.index[-1].date()),
        "months": len(r),
        "annualized_return": round(ann_return, 4),
        "annualized_volatility": round(ann_vol, 4),
        "sharpe_ratio": round(sharpe, 3),
        "max_drawdown": round(max_drawdown, 4),
        "best_1y_rolling": round(best_1y, 4),
        "worst_1y_rolling": round(worst_1y, 4),
        "best_3y_rolling_ann": round(best_3y, 4) if not np.isnan(best_3y) else None,
        "worst_3y_rolling_ann": round(worst_3y, 4) if not np.isnan(worst_3y) else None,
        "var_95_monthly": round(var_95, 4),
        "cvar_95_monthly": round(cvar_95, 4),
        "skewness": round(skewness, 3),
        "excess_kurtosis": round(excess_kurtosis, 3),
        "pct_positive_months": round(pct_positive, 3),
    }


# ---------------------------------------------------------------------------
# Correlation computation
# ---------------------------------------------------------------------------

def compute_correlations(returns_df: pd.DataFrame, slug: str) -> dict:
    """
    Compute full-period, crisis, and normal-regime correlation profiles for a slug.

    Crisis months = months where us-large-cap (SPY) return < -3%.
    Normal months = all other months.

    Args:
        returns_df: DataFrame with columns = all available slugs (aligned period)
        slug: the target slug to compute correlations for

    Returns:
        dict matching the correlation-row.json schema
    """
    if slug not in returns_df.columns:
        raise ValueError(f"Slug '{slug}' not found in returns DataFrame")

    full_corr = returns_df.corr()[slug]
    full_corr_dict = {col: round(full_corr[col], 4) for col in returns_df.columns}

    # Crisis / normal split
    if "us-large-cap" in returns_df.columns:
        spy = returns_df["us-large-cap"]
        crisis_mask = spy < -0.03
        crisis_df = returns_df[crisis_mask]
        normal_df = returns_df[~crisis_mask]
    else:
        crisis_df = returns_df.iloc[0:0]  # empty
        normal_df = returns_df

    def _safe_corr(df, target_slug):
        if len(df) < 3:
            return {}
        corr = df.corr()[target_slug]
        return {col: round(corr[col], 4) for col in df.columns}

    crisis_corr = _safe_corr(crisis_df, slug)
    normal_corr = _safe_corr(normal_df, slug)

    period_start = str(returns_df.index[0].date()) if len(returns_df) > 0 else ""
    period_end = str(returns_df.index[-1].date()) if len(returns_df) > 0 else ""

    return {
        "slug": slug,
        "date": date.today().strftime("%Y-%m-%d"),
        "period_start": period_start,
        "period_end": period_end,
        "months_overlap": len(returns_df),
        "crisis_months": int(crisis_mask.sum()) if "us-large-cap" in returns_df.columns else 0,
        "normal_months": int((~crisis_mask).sum()) if "us-large-cap" in returns_df.columns else len(returns_df),
        "full_period": full_corr_dict,
        "crisis_period": {
            "note": "Months where us-large-cap (SPY) return < -3%",
            **crisis_corr,
        },
        "normal_period": {
            "note": "All other months",
            **normal_corr,
        },
    }


# ---------------------------------------------------------------------------
# Utility: save JSON
# ---------------------------------------------------------------------------

def save_json(data: dict, path: str):
    """Save a dict as pretty-printed JSON to path, creating parent dirs."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    print(f"[common] Saved: {path}")
