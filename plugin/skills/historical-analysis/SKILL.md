---
name: historical-analysis
description: FMP ETF data loading, monthly return computation, and historical statistics methodology for all 18 asset classes in the SAA pipeline.
---

# Historical Analysis Skill

## Purpose

Fetch daily ETF price history from FMP, compute monthly return series, and produce standardized historical statistics and correlation data for each of the 18 asset classes. All data is cached to disk so agents can reuse it without re-fetching.

---

## Contract

**Inputs:**
- FMP API (via `FMP_API_KEY` env var)
- `SAA_DATE` env var (format `YYYYMMDD`, defaults to today)

**Outputs:**
- `.db/data/saa/{DATE}/prices/{slug}-monthly.json` — monthly return time series per asset class
- `.db/data/saa/{DATE}/prices/{slug}-daily.json` — raw daily price history (optional cache)
- `.db/analysis/assetclass/{DATE}/asset-classes/{slug}/historical-stats.json`
- `.db/analysis/assetclass/{DATE}/asset-classes/{slug}/correlation-row.json`

---

## ETF Universe

| Slug | ETF Ticker | Category | Earliest Data |
|------|-----------|----------|---------------|
| us-large-cap | SPY | Equity | 1993-01-29 |
| us-small-cap | IWM | Equity | 2000-05-22 |
| us-value | IVE | Equity | 2000-05-22 |
| us-growth | IVW | Equity | 2000-05-22 |
| intl-developed | EFA | Equity | 2001-08-27 |
| emerging-markets | EEM | Equity | 2003-04-14 |
| short-treasury | SHY | Fixed Income | 2002-07-26 |
| interm-treasury | IEF | Fixed Income | 2002-07-26 |
| long-treasury | TLT | Fixed Income | 2002-07-30 |
| ig-corps | LQD | Fixed Income | 2002-07-30 |
| hy-corps | HYG | Fixed Income | 2007-04-11 |
| intl-sovereign-bonds | BWX | Fixed Income | 2007-10-05 |
| intl-corps | PICB | Fixed Income | 2010-06-04 |
| usd-em-debt | EMB | Fixed Income | 2007-12-19 |
| reits | VNQ | Real Assets | 2004-09-29 |
| gold | GLD | Real Assets | 2004-11-18 |
| commodities | DJP | Real Assets | 2006-10-23 |
| cash | BIL | Cash | 2007-05-30 |

**Common analysis period:** Use the longest available overlap across all needed assets for the analysis. For full 18-asset covariance, this is approximately 2010-06-01 onward. For individual asset stats, use the full available history.

---

## Data Fetching

### FMP Endpoint

```
GET https://financialmodelingprep.com/stable/historical-price-eod/full
    ?symbol={TICKER}
    &from=1993-01-01
    &to={YYYY-MM-DD}
    &apikey={FMP_API_KEY}
```

Response format (array of objects, newest first):
```json
[
  {"date": "2026-02-19", "open": 599.1, "high": 601.2, "low": 597.8, "close": 600.4, "adjClose": 600.4, "volume": 72000000},
  ...
]
```

**Always use `adjClose` for return computation** (accounts for dividends and splits).

---

## Monthly Return Computation

1. Sort daily data by date ascending
2. Resample to month-end: take the last available `adjClose` price for each calendar month
3. Compute monthly return: `r_t = (P_t / P_{t-1}) - 1`
4. Drop the first row (no prior month)
5. Store as arrays: `{"dates": ["1993-02-28", ...], "returns": [0.012, ...]}`

**Date format in output:** `YYYY-MM-DD` (last calendar day of the month, or last trading day)

---

## Historical Statistics Computation

Run `compute_historical_stats()` from `common.py` using the full available monthly return series for each slug.

### Metrics to Compute

| Metric | Formula / Note |
|--------|---------------|
| Annualized return | Geometric mean × 12, annualized |
| Annualized volatility | Monthly std dev × √12 |
| Sharpe ratio | (Ann. return – rf) / Ann. vol; rf from BIL average |
| Max drawdown | Peak-to-trough on cumulative wealth index |
| Best 1Y rolling | Max of all 12M rolling windows |
| Worst 1Y rolling | Min of all 12M rolling windows |
| Best 3Y rolling | Annualized; max of all 36M windows |
| Worst 3Y rolling | Annualized; min of all 36M windows |
| VaR 95% (monthly) | 5th percentile of monthly returns |
| CVaR 95% (monthly) | Mean of returns below VaR 95% |
| Skewness | scipy.stats.skew |
| Excess kurtosis | scipy.stats.kurtosis |
| % positive months | Count of r > 0 / total months |

---

## Output Schemas

### historical-stats.json

```json
{
  "slug": "us-large-cap",
  "ticker": "SPY",
  "date": "YYYY-MM-DD",
  "period_start": "1993-02-28",
  "period_end": "2026-01-31",
  "months": 396,
  "annualized_return": 0.103,
  "annualized_volatility": 0.154,
  "sharpe_ratio": 0.58,
  "max_drawdown": -0.509,
  "best_1y_rolling": 0.532,
  "worst_1y_rolling": -0.430,
  "best_3y_rolling_ann": 0.305,
  "worst_3y_rolling_ann": -0.147,
  "var_95_monthly": -0.067,
  "cvar_95_monthly": -0.110,
  "skewness": -0.52,
  "excess_kurtosis": 1.84,
  "pct_positive_months": 0.622
}
```

### correlation-row.json

```json
{
  "slug": "us-large-cap",
  "date": "YYYY-MM-DD",
  "period_start": "2010-06-30",
  "period_end": "2026-01-31",
  "months_overlap": 188,
  "full_period": {
    "us-large-cap": 1.0,
    "us-small-cap": 0.88,
    "us-value": 0.97,
    "us-growth": 0.96,
    "intl-developed": 0.87,
    "emerging-markets": 0.77,
    "short-treasury": -0.05,
    "interm-treasury": -0.18,
    "long-treasury": -0.28,
    "ig-corps": 0.20,
    "hy-corps": 0.70,
    "intl-sovereign-bonds": -0.12,
    "intl-corps": 0.12,
    "usd-em-debt": 0.45,
    "reits": 0.72,
    "gold": 0.02,
    "commodities": 0.48,
    "cash": -0.08
  },
  "crisis_period": {
    "note": "Months where SPY return < -3%",
    "us-large-cap": 1.0,
    "us-small-cap": 0.95,
    "long-treasury": -0.42,
    "gold": -0.10
  },
  "normal_period": {
    "note": "All other months",
    "us-large-cap": 1.0,
    "us-small-cap": 0.82,
    "long-treasury": -0.20,
    "gold": 0.08
  }
}
```

---

## Caching Policy

- If `.db/data/saa/{DATE}/prices/{slug}-monthly.json` already exists and is non-empty, skip re-fetching for that slug.
- Scripts check for cached files before making API calls.
- Force re-fetch by deleting the `.db/data/saa/{DATE}/prices/` directory.

---

## Analysis Report Template (analysis.md)

Each asset class agent writes a 13-section analysis.md to `.db/analysis/assetclass/{DATE}/asset-classes/{slug}/analysis.md`:

1. **Executive Summary** — 3-bullet investment case
2. **Asset Class Profile** — slug, ticker, category, description
3. **Macro Regime Context** — how current regime affects this AC
4. **Historical Statistics** — table from historical-stats.json
5. **Return Distribution** — skew, kurtosis, tail risk, VaR
6. **Correlation Profile** — full-period and crisis correlations
7. **Signals Summary** — macro/technical/sentiment/valuation signals
8. **Capital Market Assumptions** — expected return, vol, Sharpe
9. **Building Block Decomposition** — components of expected return
10. **Scenario Analysis** — bull/base/bear with probabilities and returns
11. **Key Risks** — top 3 risks specific to this asset class
12. **Portfolio Construction Implications** — role, sizing guidance
13. **Data Sources and Assumptions** — FMP data, date, methodology

---

## Script Standards

- All scripts: Python 3.10+, use `os.makedirs(..., exist_ok=True)` before writing
- Output paths constructed from `SAA_DATE` env var
- All JSON files: 2-space indent, UTF-8, no trailing newline issues
- Error handling: print clear error message and exit with code 1 on API failure
- Log progress to stdout: `print(f"[fetch-market-data] Fetching {ticker} ({slug})...")`
