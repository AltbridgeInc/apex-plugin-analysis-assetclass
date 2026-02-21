#!/usr/bin/env python3
"""
Full covariance matrix estimation for all 18 asset classes.

Estimators:
  1. Ledoit-Wolf (primary — recommended for MVO)
  2. EWMA (lambda=0.97 — recent-heavy, for risk management)
  3. Crisis-regime conditional (SPY monthly return < CRISIS_THRESHOLD)
  4. Normal-regime conditional (all other months)

Also writes:
  5. Correlation matrix (derived from Ledoit-Wolf)
  6. Covariance summary with validation results

Output directory: .analysis/saa/{DATE}/covariance/output/

Environment:
  SAA_DATE          — YYYYMMDD, defaults to today
  CRISIS_THRESHOLD  — float, default -0.03 (i.e. -3% SPY monthly return)
"""

import json
import os
import sys
from datetime import date

import numpy as np
import pandas as pd
from sklearn.covariance import LedoitWolf

_HERE = os.path.dirname(os.path.abspath(__file__))
_COMMON = os.path.abspath(os.path.join(_HERE, "../../historical-analysis/scripts"))
sys.path.insert(0, _COMMON)
from common import (
    SLUGS,
    load_all_monthly_returns,
    get_data_dir,
    get_analysis_dir,
    save_json,
)

DATE = os.environ.get("SAA_DATE", date.today().strftime("%Y%m%d"))
CRISIS_THRESHOLD = float(os.environ.get("CRISIS_THRESHOLD", "-0.03"))
EWMA_LAMBDA = 0.97


def get_output_dir() -> str:
    analysis_dir = get_analysis_dir(DATE)
    output_dir = os.path.join(analysis_dir, "covariance", "output")
    os.makedirs(output_dir, exist_ok=True)
    return output_dir


def nearest_positive_definite(matrix: np.ndarray) -> np.ndarray:
    """
    Find the nearest positive semi-definite matrix using eigenvalue clipping.
    Applied only if the original matrix fails the PD check.
    """
    eigvals, eigvecs = np.linalg.eigh(matrix)
    eigvals = np.maximum(eigvals, 1e-8)
    return eigvecs @ np.diag(eigvals) @ eigvecs.T


def is_positive_definite(matrix: np.ndarray) -> bool:
    eigvals = np.linalg.eigvalsh(matrix)
    return bool(np.all(eigvals >= -1e-8))


def compute_ledoit_wolf(returns_matrix: np.ndarray) -> tuple:
    """Fit Ledoit-Wolf estimator. Returns (cov_annual, shrinkage)."""
    lw = LedoitWolf()
    lw.fit(returns_matrix)
    cov_annual = lw.covariance_ * 12
    return cov_annual, float(lw.shrinkage_)


def compute_ewma(returns_matrix: np.ndarray, lam: float = EWMA_LAMBDA) -> np.ndarray:
    """Exponentially weighted covariance matrix (annualized)."""
    T, N = returns_matrix.shape
    # Weights: most recent observation has highest weight
    weights = np.array([(1 - lam) * lam ** i for i in range(T - 1, -1, -1)])
    weights /= weights.sum()

    means = (returns_matrix * weights[:, np.newaxis]).sum(axis=0)
    demeaned = returns_matrix - means

    cov = np.zeros((N, N))
    for t in range(T):
        r = demeaned[t].reshape(-1, 1)
        cov += weights[t] * (r @ r.T)

    return cov * 12  # annualize


def compute_regime_conditional(
    returns_df: pd.DataFrame,
    crisis_threshold: float,
) -> tuple:
    """
    Split returns into crisis and normal periods. Fit LW or sample cov.
    Returns (cov_crisis_annual, cov_normal_annual, crisis_mask).
    """
    if "us-large-cap" not in returns_df.columns:
        print("[compute-covariance] WARNING: 'us-large-cap' not available for regime split. Using first column.")
        spy_col = returns_df.columns[0]
    else:
        spy_col = "us-large-cap"

    spy = returns_df[spy_col]
    crisis_mask = spy < crisis_threshold
    crisis_df = returns_df[crisis_mask]
    normal_df = returns_df[~crisis_mask]

    print(f"[compute-covariance] Crisis months: {crisis_mask.sum()} | Normal months: {(~crisis_mask).sum()}")

    # Crisis covariance
    if len(crisis_df) >= 30:
        lw_c = LedoitWolf()
        lw_c.fit(crisis_df.values)
        cov_crisis = lw_c.covariance_ * 12
    elif len(crisis_df) >= 3:
        cov_crisis = crisis_df.cov().values * 12
        print("[compute-covariance] WARNING: <30 crisis months — using sample covariance for crisis estimator")
    else:
        print("[compute-covariance] WARNING: <3 crisis months — using full-period LW as crisis proxy")
        cov_crisis, _ = compute_ledoit_wolf(returns_df.values)

    # Normal covariance
    if len(normal_df) >= 30:
        lw_n = LedoitWolf()
        lw_n.fit(normal_df.values)
        cov_normal = lw_n.covariance_ * 12
    else:
        cov_normal = normal_df.cov().values * 12

    return cov_crisis, cov_normal, crisis_mask


def cov_to_vols(cov: np.ndarray, slugs: list) -> dict:
    """Extract annualized volatilities from a covariance matrix diagonal."""
    vols = np.sqrt(np.diag(cov))
    return {slug: round(float(v), 4) for slug, v in zip(slugs, vols)}


def cov_to_corr(cov: np.ndarray) -> np.ndarray:
    """Convert covariance matrix to correlation matrix."""
    vols = np.sqrt(np.diag(cov))
    # Avoid division by zero
    vols = np.where(vols < 1e-10, 1.0, vols)
    corr = cov / np.outer(vols, vols)
    return np.clip(corr, -1.0, 1.0)


def format_matrix(matrix: np.ndarray) -> list:
    """Format a numpy matrix as a list of lists with 6 decimal places."""
    return [[round(float(v), 6) for v in row] for row in matrix]


def validate_matrix(cov: np.ndarray, slugs: list, name: str) -> list:
    """Run validation checks on a covariance matrix. Returns list of warnings."""
    warnings = []
    if not is_positive_definite(cov):
        warnings.append(f"{name}: not positive semi-definite")

    vols = np.sqrt(np.diag(cov))
    slug_vols = dict(zip(slugs, vols))

    # Vol sanity checks
    cash_vol = slug_vols.get("cash", 0)
    if cash_vol > 0.015:
        warnings.append(f"{name}: cash vol {cash_vol:.2%} exceeds 1.5% sanity bound")

    shy_vol = slug_vols.get("short-treasury", 0)
    if shy_vol > 0.04:
        warnings.append(f"{name}: short-treasury vol {shy_vol:.2%} exceeds 4% sanity bound")

    for eq_slug in ["us-large-cap", "us-small-cap", "intl-developed", "emerging-markets"]:
        ev = slug_vols.get(eq_slug, 0)
        if ev < 0.08:
            warnings.append(f"{name}: {eq_slug} vol {ev:.2%} below 8% equity minimum")

    # Diagonal must be positive
    if not np.all(np.diag(cov) > 0):
        warnings.append(f"{name}: non-positive diagonal elements detected")

    # Correlation bounds
    corr = cov_to_corr(cov)
    off_diag = corr - np.eye(len(slugs))
    if np.any(np.abs(off_diag) > 1.0 + 1e-6):
        warnings.append(f"{name}: correlation out of [-1, 1] bounds")

    return warnings


def write_covariance_json(
    cov: np.ndarray,
    slugs: list,
    estimator: str,
    period_start: str,
    period_end: str,
    months: int,
    output_dir: str,
    extra_fields: dict = None,
):
    """Write a covariance JSON file."""
    # Apply nearest PD fix if needed
    if not is_positive_definite(cov):
        print(f"[compute-covariance] Applying nearest PD correction for {estimator}")
        cov = nearest_positive_definite(cov)

    payload = {
        "estimator": estimator,
        "date": date.today().strftime("%Y-%m-%d"),
        "period_start": period_start,
        "period_end": period_end,
        "months": months,
        "asset_classes": slugs,
        "covariance_matrix": format_matrix(cov),
        "annualized_vols": cov_to_vols(cov, slugs),
    }
    if extra_fields:
        payload.update(extra_fields)

    filename = f"covariance-{estimator}.json"
    save_json(payload, os.path.join(output_dir, filename))
    return cov


def write_correlation_json(
    cov_lw: np.ndarray,
    slugs: list,
    period_start: str,
    period_end: str,
    output_dir: str,
):
    """Write correlation matrix derived from Ledoit-Wolf covariance."""
    corr = cov_to_corr(cov_lw)
    payload = {
        "date": date.today().strftime("%Y-%m-%d"),
        "estimator": "ledoit-wolf",
        "period_start": period_start,
        "period_end": period_end,
        "asset_classes": slugs,
        "correlation_matrix": format_matrix(corr),
    }
    save_json(payload, os.path.join(output_dir, "correlation-matrix.json"))


def write_summary_json(
    returns_df: pd.DataFrame,
    slugs: list,
    shrinkage: float,
    crisis_months: int,
    normal_months: int,
    vols_by_estimator: dict,
    all_warnings: list,
    output_dir: str,
):
    """Write covariance-summary.json."""
    period_start = str(returns_df.index[0].date())
    period_end = str(returns_df.index[-1].date())

    pd_check = all("PD" not in w for w in all_warnings)
    vol_check = all("vol" not in w.lower() for w in all_warnings)

    payload = {
        "date": date.today().strftime("%Y-%m-%d"),
        "period_start": period_start,
        "period_end": period_end,
        "months_total": len(returns_df),
        "months_crisis": crisis_months,
        "months_normal": normal_months,
        "crisis_threshold": CRISIS_THRESHOLD,
        "asset_classes": slugs,
        "estimators_computed": ["ledoit-wolf", "ewma", "crisis", "normal"],
        "ledoit_wolf_shrinkage": round(shrinkage, 4),
        "ewma_lambda": EWMA_LAMBDA,
        "validation": {
            "all_positive_definite": pd_check,
            "vol_sanity_check": vol_check,
            "warnings": all_warnings,
        },
        "annualized_vols_by_estimator": vols_by_estimator,
        "output_files": [
            "covariance-ledoit-wolf.json",
            "covariance-ewma.json",
            "covariance-crisis.json",
            "covariance-normal.json",
            "correlation-matrix.json",
            "covariance-summary.json",
        ],
    }
    save_json(payload, os.path.join(output_dir, "covariance-summary.json"))


def write_covariance_report(
    returns_df: pd.DataFrame,
    slugs: list,
    shrinkage: float,
    cov_lw: np.ndarray,
    crisis_months: int,
    all_warnings: list,
    analysis_dir: str,
):
    """Write a brief markdown report on covariance findings."""
    report_dir = os.path.join(analysis_dir, "covariance")
    os.makedirs(report_dir, exist_ok=True)

    period_start = str(returns_df.index[0].date())
    period_end = str(returns_df.index[-1].date())
    total_months = len(returns_df)
    corr = cov_to_corr(cov_lw)
    idx = {s: i for i, s in enumerate(slugs)}

    def corr_val(a, b):
        if a in idx and b in idx:
            return f"{corr[idx[a], idx[b]]:.2f}"
        return "N/A"

    eq_bond_corr = corr_val("us-large-cap", "long-treasury")
    gold_eq_corr = corr_val("us-large-cap", "gold")

    warnings_text = "\n".join(f"- {w}" for w in all_warnings) if all_warnings else "None"

    report = f"""# Covariance Matrix Report — {DATE}

## Period

- **Start:** {period_start}
- **End:** {period_end}
- **Total months:** {total_months}
- **Crisis months** (SPY < {CRISIS_THRESHOLD:.0%}): {crisis_months}
- **Normal months:** {total_months - crisis_months}

## Estimators

| Estimator | Description | Use Case |
|-----------|-------------|----------|
| Ledoit-Wolf | Shrinkage toward scaled identity | MVO / portfolio construction |
| EWMA (λ=0.97) | Exponential decay weighting | Short-term risk management |
| Crisis-conditional | Months with SPY return < {CRISIS_THRESHOLD:.0%} | Stress testing |
| Normal-conditional | All other months | Bull-market portfolio |

## Ledoit-Wolf Shrinkage

Shrinkage coefficient: **{shrinkage:.3f}**

A higher shrinkage means the sample data is noisier relative to the structured prior (scaled identity). Typical range: 0.1–0.4. Values above 0.5 suggest the estimation period is short relative to the number of assets.

## Key Correlation Findings

| Pair | Full-Period Correlation |
|------|------------------------|
| US Large Cap — Long Treasury | {eq_bond_corr} |
| US Large Cap — Gold | {gold_eq_corr} |

## Validation Warnings

{warnings_text}

## Usage

Pass `covariance-ledoit-wolf.json` to the strategy-saa plugin as the primary covariance matrix. Use `covariance-crisis.json` for stress-test scenario analysis.
"""

    report_path = os.path.join(report_dir, "covariance-report.md")
    with open(report_path, "w") as f:
        f.write(report)
    print(f"[compute-covariance] Saved report: {report_path}")


def main():
    print(f"[compute-covariance] SAA_DATE={DATE} | crisis threshold={CRISIS_THRESHOLD:.1%}")

    data_dir = get_data_dir(DATE)
    analysis_dir = get_analysis_dir(DATE)
    output_dir = get_output_dir()

    # Load aligned returns
    try:
        returns_df = load_all_monthly_returns(data_dir)
    except RuntimeError as exc:
        print(f"[compute-covariance] ERROR: {exc}", file=sys.stderr)
        sys.exit(1)

    slugs = list(returns_df.columns)
    period_start = str(returns_df.index[0].date())
    period_end = str(returns_df.index[-1].date())
    total_months = len(returns_df)

    print(f"[compute-covariance] Aligned period: {period_start} → {period_end} ({total_months} months, {len(slugs)} slugs)")

    returns_matrix = returns_df.values
    all_warnings = []

    # 1. Ledoit-Wolf
    print("[compute-covariance] Computing Ledoit-Wolf estimator...")
    cov_lw, shrinkage = compute_ledoit_wolf(returns_matrix)
    warnings_lw = validate_matrix(cov_lw, slugs, "ledoit-wolf")
    all_warnings.extend(warnings_lw)
    write_covariance_json(cov_lw, slugs, "ledoit-wolf", period_start, period_end, total_months,
                          output_dir, {"shrinkage": round(shrinkage, 4)})

    # 2. EWMA
    print("[compute-covariance] Computing EWMA estimator...")
    cov_ewma = compute_ewma(returns_matrix, EWMA_LAMBDA)
    warnings_ewma = validate_matrix(cov_ewma, slugs, "ewma")
    all_warnings.extend(warnings_ewma)
    write_covariance_json(cov_ewma, slugs, "ewma", period_start, period_end, total_months,
                          output_dir, {"lambda": EWMA_LAMBDA})

    # 3 & 4. Crisis / normal
    print("[compute-covariance] Computing regime-conditional estimators...")
    cov_crisis, cov_normal, crisis_mask = compute_regime_conditional(returns_df, CRISIS_THRESHOLD)
    crisis_months = int(crisis_mask.sum())
    normal_months = int((~crisis_mask).sum())

    warnings_crisis = validate_matrix(cov_crisis, slugs, "crisis")
    all_warnings.extend(warnings_crisis)
    write_covariance_json(cov_crisis, slugs, "crisis", period_start, period_end, crisis_months, output_dir)

    warnings_normal = validate_matrix(cov_normal, slugs, "normal")
    all_warnings.extend(warnings_normal)
    write_covariance_json(cov_normal, slugs, "normal", period_start, period_end, normal_months, output_dir)

    # 5. Correlation matrix
    print("[compute-covariance] Writing correlation matrix...")
    write_correlation_json(cov_lw, slugs, period_start, period_end, output_dir)

    # 6. Summary
    vols_by_estimator = {
        "ledoit-wolf": cov_to_vols(cov_lw, slugs),
        "ewma":        cov_to_vols(cov_ewma, slugs),
        "crisis":      cov_to_vols(cov_crisis, slugs),
        "normal":      cov_to_vols(cov_normal, slugs),
    }
    write_summary_json(returns_df, slugs, shrinkage, crisis_months, normal_months,
                       vols_by_estimator, all_warnings, output_dir)

    # Report
    write_covariance_report(returns_df, slugs, shrinkage, cov_lw, crisis_months, all_warnings, analysis_dir)

    # Final summary
    if all_warnings:
        print(f"\n[compute-covariance] {len(all_warnings)} validation warning(s):")
        for w in all_warnings:
            print(f"  - {w}")
    else:
        print("[compute-covariance] All matrices passed validation.")

    print(f"[compute-covariance] Output: {output_dir}")
    print("[compute-covariance] Done.")


if __name__ == "__main__":
    main()
