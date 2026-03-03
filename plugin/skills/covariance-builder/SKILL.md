---
name: covariance-builder
description: Full covariance matrix estimation methodology using four estimators — Ledoit-Wolf (primary), EWMA, crisis-regime, and normal-regime — for all 18 asset classes.
---

# Covariance Builder Skill

## Purpose

Estimate the 18×18 covariance matrix for all asset classes using multiple estimation methods. The covariance matrix is the key input for mean-variance optimization and risk decomposition in the pm-saa plugin.

---

## Contract

**Inputs:**
- `.db/data/saa/{DATE}/prices/{slug}-monthly.json` — monthly return series for all 18 slugs

**Outputs (6 JSON files to `.db/analysis/assetclass/{DATE}/covariance/output/`):**
1. `covariance-ledoit-wolf.json` — primary estimator (recommended for optimization)
2. `covariance-ewma.json` — exponentially weighted (recent-heavy)
3. `covariance-crisis.json` — regime-conditional: only crisis months
4. `covariance-normal.json` — regime-conditional: only normal months
5. `correlation-matrix.json` — full-period Pearson correlation matrix (derived from LW)
6. `covariance-summary.json` — meta-file with period info, asset list, validation results

---

## Common Period Alignment

All four estimators must use the same aligned dataset:
1. Load all 18 monthly return series
2. Align to the common non-null period (inner join on date index)
3. The earliest complete row determines the start date (~2010-06-30 for all 18)
4. Log: number of months, start date, end date

---

## Estimator 1: Ledoit-Wolf (Primary)

Use `sklearn.covariance.LedoitWolf` on the full aligned monthly return matrix.

**Why Ledoit-Wolf:** Shrinks the sample covariance toward a structured target (scaled identity), reducing estimation error in high-dimension, short-history settings. This is the recommended matrix for mean-variance optimization.

**Implementation:**
```python
from sklearn.covariance import LedoitWolf
lw = LedoitWolf()
lw.fit(returns_matrix)  # shape: (T, 18)
cov_monthly = lw.covariance_  # 18x18 monthly covariance
cov_annual = cov_monthly * 12  # annualize
shrinkage_coefficient = lw.shrinkage_
```

**Annualization:** Multiply the monthly covariance matrix by 12. This assumes returns are i.i.d. (acceptable for a 3-year forward CMA).

---

## Estimator 2: EWMA (Exponentially Weighted)

Apply exponential decay weighting to give more weight to recent observations.

**Lambda (decay factor):** 0.97 (standard RiskMetrics parameter for monthly data)

**Implementation:**
```python
def ewma_covariance(returns_df, lam=0.97):
    T, N = returns_df.shape
    weights = np.array([(1 - lam) * lam**i for i in range(T-1, -1, -1)])
    weights /= weights.sum()
    demeaned = returns_df.values - returns_df.mean().values
    cov = np.zeros((N, N))
    for t in range(T):
        r = demeaned[t].reshape(-1, 1)
        cov += weights[t] * (r @ r.T)
    return cov * 12  # annualize
```

EWMA is particularly useful for risk management scenarios where recent volatility regimes dominate.

---

## Estimator 3: Crisis-Regime Conditional

**Crisis month definition:** Months where SPY return < –3% (approximately 1 standard deviation below zero, approximately the worst 15–20% of months).

**Implementation:**
```python
spy_returns = returns_df["us-large-cap"]
crisis_mask = spy_returns < -0.03
crisis_returns = returns_df[crisis_mask]
# Sample covariance (LW if >30 months, else sample)
if len(crisis_returns) >= 30:
    lw = LedoitWolf().fit(crisis_returns)
    cov_crisis = lw.covariance_ * 12
else:
    cov_crisis = crisis_returns.cov().values * 12
```

**Use:** Crisis covariance typically shows much higher correlations across equity-like assets and negative correlations between equities and safe havens (TLT, GLD). Use for tail-risk and stress-test scenario analysis.

---

## Estimator 4: Normal-Regime Conditional

**Normal month definition:** All months NOT classified as crisis (SPY return >= –3%).

```python
normal_returns = returns_df[~crisis_mask]
lw = LedoitWolf().fit(normal_returns)
cov_normal = lw.covariance_ * 12
```

Normal-regime covariance is lower overall and closer to the full-period Ledoit-Wolf estimate.

---

## Output Schemas

### covariance-ledoit-wolf.json (and ewma/crisis/normal — same structure)

```json
{
  "estimator": "ledoit-wolf",
  "date": "YYYY-MM-DD",
  "period_start": "2010-06-30",
  "period_end": "2026-01-31",
  "months": 188,
  "shrinkage": 0.23,
  "asset_classes": ["us-large-cap", "us-small-cap", "us-value", "us-growth", "intl-developed", "emerging-markets", "short-treasury", "interm-treasury", "long-treasury", "ig-corps", "hy-corps", "intl-sovereign-bonds", "intl-corps", "usd-em-debt", "reits", "gold", "commodities", "cash"],
  "covariance_matrix": [
    [0.0272, 0.0330, ...],
    [0.0330, 0.0450, ...],
    ...
  ],
  "annualized_vols": {
    "us-large-cap": 0.165,
    "us-small-cap": 0.212,
    "us-value": 0.162,
    "us-growth": 0.185,
    "intl-developed": 0.173,
    "emerging-markets": 0.213,
    "short-treasury": 0.028,
    "interm-treasury": 0.062,
    "long-treasury": 0.141,
    "ig-corps": 0.074,
    "hy-corps": 0.095,
    "intl-sovereign-bonds": 0.088,
    "intl-corps": 0.071,
    "usd-em-debt": 0.082,
    "reits": 0.188,
    "gold": 0.152,
    "commodities": 0.214,
    "cash": 0.009
  }
}
```

### correlation-matrix.json

```json
{
  "date": "YYYY-MM-DD",
  "estimator": "ledoit-wolf",
  "period_start": "2010-06-30",
  "period_end": "2026-01-31",
  "asset_classes": ["us-large-cap", ...],
  "correlation_matrix": [
    [1.000, 0.882, ...],
    [0.882, 1.000, ...],
    ...
  ]
}
```

### covariance-summary.json

```json
{
  "date": "YYYY-MM-DD",
  "period_start": "2010-06-30",
  "period_end": "2026-01-31",
  "months_total": 188,
  "months_crisis": 28,
  "months_normal": 160,
  "crisis_threshold": -0.03,
  "asset_classes": ["us-large-cap", ...],
  "estimators_computed": ["ledoit-wolf", "ewma", "crisis", "normal"],
  "ledoit_wolf_shrinkage": 0.23,
  "ewma_lambda": 0.97,
  "validation": {
    "all_positive_definite": true,
    "vol_sanity_check": true,
    "warnings": []
  },
  "annualized_vols_by_estimator": {
    "ledoit-wolf": {"us-large-cap": 0.165, "...": "..."},
    "ewma": {"us-large-cap": 0.171, "...": "..."}
  },
  "output_files": [
    "covariance-ledoit-wolf.json",
    "covariance-ewma.json",
    "covariance-crisis.json",
    "covariance-normal.json",
    "correlation-matrix.json",
    "covariance-summary.json"
  ]
}
```

---

## Validation Rules

After computing each matrix:

1. **Positive semi-definite check:** `np.all(np.linalg.eigvalsh(cov) >= -1e-8)` — must pass for all matrices
2. **Volatility sanity check:**
   - Cash (BIL): annualized vol < 1.5%
   - Short Treasury (SHY): annualized vol < 4%
   - US Equities: annualized vol > 10%
3. **Correlation bounds:** All off-diagonal elements between –1.0 and +1.0
4. **Diagonal check:** All diagonal elements positive (variances > 0)
5. **Crisis vs normal:** Crisis-regime vols should be materially higher (>20%) than normal-regime for equities. Flag if not.

If a matrix fails the positive definite check, apply the nearest positive definite correction:
```python
from scipy.linalg import sqrtm
eigvals, eigvecs = np.linalg.eigh(cov)
eigvals = np.maximum(eigvals, 1e-8)
cov_pd = eigvecs @ np.diag(eigvals) @ eigvecs.T
```

---

## Covariance Narrative Report

`compute-covariance.py` also writes a brief `.db/analysis/assetclass/{DATE}/covariance/covariance-report.md` summarizing:
- Period covered
- Crisis vs normal period split
- Key correlation findings (e.g., equity-bond diversification in current period)
- Ledoit-Wolf shrinkage coefficient and its interpretation
- Any validation warnings

---

## Practical Notes

- The covariance-builder is the last step in the pipeline (runs after all 18 AC agents)
- The crisis/normal split threshold of –3% on SPY can be adjusted via env var `CRISIS_THRESHOLD` (default: –0.03)
- The covariance matrix is consumed by the pm-saa plugin for MVO; pass the Ledoit-Wolf matrix as the primary input
- EWMA is best for short-term risk management overlays; Ledoit-Wolf is best for 3-year optimization
