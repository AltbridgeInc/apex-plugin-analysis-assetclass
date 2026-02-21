# Methodology Documentation

## apex-plugin-analysis-assetclass

This document describes the full analytical methodology used in the asset class analysis plugin.

---

## Pipeline Overview

The plugin runs in four stages:

```
Stage 1: Macro Regime Classification
         ↓
Stage 2: Market Data Fetching (FMP API)
         ↓
Stage 3: Asset Class Analysis (×18, sequential)
         ↓
Stage 4: Covariance Matrix Estimation
```

### Data Flow

```
FMP API (prices)  →  .data/saa/{DATE}/prices/{slug}-monthly.json
FMP API (macro)   →  .data/saa/{DATE}/macro/macro-indicators.json
Web search        →  Agent inputs (PMI, spreads, P/E, etc.)
                             ↓
                   .analysis/saa/{DATE}/
                   ├── macro/macro-view.json
                   ├── asset-classes/{slug}/signals.json
                   ├── asset-classes/{slug}/cma.json
                   └── covariance/output/covariance-ledoit-wolf.json
```

---

## Macro Regime Classification

The macro analyst classifies the current environment into one of four regimes:

| Regime | Description |
|--------|-------------|
| expansion | Rising growth, moderate inflation, accommodative-neutral policy |
| late-cycle | Slowing growth, elevated inflation, restrictive policy |
| recession | Contracting GDP, falling inflation, easing policy |
| recovery | Recovering growth, below-target inflation, accommodative policy |

### Scoring Framework

Each regime dimension is scored 0.0 (bearish extreme) to 1.0 (bullish extreme):

**Growth (0–1):**
- GDP YoY: 30% weight
- ISM Manufacturing PMI: 25% weight
- SPY 12M momentum: 20% weight
- Yield curve slope (10Y–3M): 15% weight
- Leading Economic Index trend: 10% weight

**Inflation (0–1):**
- CPI YoY: 40% weight
- 10Y breakeven inflation: 30% weight
- Commodity 6M momentum: 15% weight
- Core CPI trend: 15% weight

**Monetary Policy:** Classified by real fed funds rate level and direction.

**Financial Conditions:** Classified by IG spread, HY spread, VIX, and DXY trend.

---

## Capital Market Assumptions Methodology

### Equities: Building Block

```
Expected Return = Income Yield + Earnings Growth + Valuation Change + Currency
```

Each component is sourced from current market data (dividends, consensus earnings estimates, P/E multiples) and adjusted for regime.

### Fixed Income: Yield-Based

```
Expected Return = Yield to Worst + Duration Risk + Spread Adjustment + Currency
```

The duration risk component uses the expected rate change over the 3-year horizon based on Fed policy direction. The spread adjustment uses the expected OAS change based on the credit cycle.

### Real Assets

- **REITs:** Cap rate + NOI growth − rate drag
- **Gold:** Real rate effect + inflation hedge + USD effect + convenience yield
- **Commodities:** Roll yield + spot price change + collateral yield
- **Cash:** Current 3M T-bill yield adjusted for policy direction

---

## Covariance Matrix Estimation

Four estimators are produced:

### 1. Ledoit-Wolf (Primary)

Uses `sklearn.covariance.LedoitWolf`. Shrinks the sample covariance toward a scaled identity matrix, reducing estimation error in high-dimensional, short-history settings. This is the recommended input for mean-variance optimization.

### 2. EWMA (λ = 0.97)

Exponentially weighted covariance giving more weight to recent observations. Useful for risk management overlays and short-term portfolio monitoring.

### 3. Crisis-Conditional

Estimated from months where SPY monthly return < –3%. Captures correlation structure in market stress — typically shows higher equity-equity correlations and weaker equity-bond diversification.

### 4. Normal-Conditional

Estimated from all non-crisis months. Represents the typical risk structure.

---

## Signal Generation

Four signal types per asset class:

| Type | Source | Method |
|------|--------|--------|
| Macro | macro-view.json | Regime alignment lookup |
| Technical | Monthly returns | Momentum, MA trend, mean reversion, relative momentum |
| Sentiment | Web search | Fund flows, positioning, news sentiment |
| Valuation | Web search | P/E, YTW, cap rate vs historical averages |

The composite signal (positive / neutral / negative) is the majority vote across all signals.

---

## Data Sources

| Data Type | Source | Endpoint |
|-----------|--------|----------|
| ETF daily prices | FMP API | `/historical-price-eod/full` |
| Economic indicators | FMP API | `/economic-indicators` |
| Treasury rates | FMP API | `/treasury-rates` |
| PMI, LEI, spreads | Web search | Real-time |
| Valuation multiples | Web search | Real-time |

---

## Output Formats

All JSON outputs use 2-space indentation. All dates are `YYYY-MM-DD` (ISO 8601). All return figures are in decimal form within JSON (e.g., 0.085 = 8.5%). All rate fields in `macro-view.json` follow the FMP convention of percentage numbers (e.g., `"us_10y": 4.36` means 4.36%).

---

## Known Limitations

1. **History length:** The full 18-slug covariance uses data from ~2010 onward — approximately 15 years. This excludes the 2008–09 global financial crisis from the covariance calculation.

2. **Survivorship:** ETF tickers represent the surviving ETFs. Some have changed composition over time (e.g., EEM's China weight has changed substantially).

3. **FMP data quality:** FMP's adjusted close prices should be checked against broker data for any anomalies, especially around major corporate actions.

4. **CMA uncertainty:** 3-year forward return estimates are inherently uncertain. Scenario probabilities are judgemental and should be treated as directional, not precise.

5. **DJP counterparty risk:** DJP is a Barclays ETN, not an ETF. It carries Barclays credit risk as a counterparty. For portfolios, consider DBC or PDBC as commodity alternatives.
