---
name: macro-regime
description: Macro regime classification methodology and scoring framework for the SAA pipeline. Classifies the current macro environment into one of four regimes and scores each dimension.
---

# Macro Regime Skill

## Purpose

Classify the current macroeconomic environment into one of four regimes by scoring four dimensions — growth, inflation, monetary policy, and financial conditions — and produce a structured `macro-view.json` output for downstream asset class agents.

---

## Contract

**Inputs:**
- `macro-indicators.json` — FMP economic indicator time series (GDP, CPI, fed funds, unemployment, industrial production)
- `treasury-rates.json` — FMP treasury yield curve data (3M, 2Y, 5Y, 10Y, 30Y)
- Web search for current PMI readings, Fed guidance, LEIs, and macro narrative context

**Outputs:**
- `.db/analysis/assetclass/{DATE}/macro/macro-view.json` — structured regime JSON (schema below)
- `.db/analysis/assetclass/{DATE}/macro/macro-regime.md` — narrative report with regime reasoning

---

## Regime Definitions

| Regime | Growth | Inflation | Policy | Description |
|--------|--------|-----------|--------|-------------|
| **expansion** | Rising / above-trend | Moderate (1.5–3.5%) | Accommodative to neutral | Broad-based growth, equities favored, spreads tight |
| **late-cycle** | Slowing / still positive | Elevated (>3.5%) | Restrictive / tightening | Margin pressure, credit stress emerging, duration risk |
| **recession** | Contracting (<0%) | Falling | Easing / emergency cuts | Risk-off, Treasuries rally, HY/equities sell off |
| **recovery** | Recovering from trough | Below-target (<2%) | Highly accommodative | Early re-risking, cyclicals lead, credit spreads compress |

---

## Workflow

### Step 1: Load Data from Scripts

Run `fetch-macro-data.py` to populate `.db/data/saa/{DATE}/macro/`. Then read:
- `macro-indicators.json` — GDP YoY, CPI YoY, core CPI, fed funds rate, unemployment, industrial production
- `treasury-rates.json` — yield curve for spread calculations
- Derive: yield curve slope (10Y – 3M), breakeven inflation (if TIPS available), credit spreads, SPY 12M momentum

### Step 2: Web Search for Current Readings

Search for:
- Latest ISM Manufacturing PMI and Services PMI
- Conference Board Leading Economic Index (LEI) trend
- Fed's most recent guidance / dot plot
- Consensus GDP forecast (next 12 months)
- Any tail risks or regime-altering news

### Step 3: Score Each Dimension

#### 3.1 Growth Assessment (weights below)

| Indicator | Weight | Bullish Threshold | Bearish Threshold |
|-----------|--------|-------------------|-------------------|
| GDP YoY growth | 30% | > 2.5% | < 0% |
| ISM Manufacturing PMI | 25% | > 52 | < 48 |
| SPY 12M price momentum | 20% | > +10% | < –10% |
| Yield curve slope (10Y–3M) | 15% | > +50 bps | < –50 bps |
| Leading Economic Index trend | 10% | Rising 3+ months | Falling 3+ months |

Score: 0.0 (deeply bearish) → 1.0 (strongly bullish). Score of 0.5 = neutral.

#### 3.2 Inflation Assessment (weights below)

| Indicator | Weight | High-Inflation Threshold | Low-Inflation Threshold |
|-----------|--------|--------------------------|-------------------------|
| CPI YoY | 40% | > 3.5% | < 1.5% |
| 10Y breakeven inflation | 30% | > 2.5% | < 1.5% |
| Commodity momentum (DJP 6M) | 15% | > +15% | < –10% |
| Core CPI trend (3M vs 12M) | 15% | Accelerating | Decelerating |

Inflation score: 0.0 (deflationary) → 1.0 (highly inflationary). Score of ~0.5 = on-target.

#### 3.3 Monetary Policy Assessment

| Real Fed Funds Rate | Stance |
|--------------------|--------|
| < –1.0% | Highly accommodative |
| –1.0% to 0.5% | Accommodative |
| 0.5% to 1.5% | Neutral |
| 1.5% to 3.0% | Restrictive |
| > 3.0% | Highly restrictive |

Direction: Assess whether the Fed is cutting, on hold, or hiking based on recent meetings and dot plot guidance.

#### 3.4 Financial Conditions Assessment

| Indicator | Loose | Neutral | Tight |
|-----------|-------|---------|-------|
| IG spread (OAS) | < 80 bps | 80–120 bps | > 150 bps |
| HY spread (OAS) | < 300 bps | 300–450 bps | > 550 bps |
| VIX | < 15 | 15–25 | > 30 |
| DXY 12M change | < –5% | –5% to +5% | > +5% |

Overall stance: `loose` / `neutral` / `tight`

### Step 4: Classify Regime

Use the scoring matrix:

| Growth Score | Inflation Score | Regime |
|-------------|-----------------|--------|
| High (>0.6) | Moderate (0.3–0.6) | expansion |
| High or moderate (0.4–0.7) | High (>0.6) | late-cycle |
| Low (<0.35) | Any direction | recession |
| Recovering (0.35–0.55) | Low (<0.4) | recovery |

**Confidence level:**
- `high`: Clear signal alignment across ≥3 of 4 dimensions
- `medium`: 2 of 4 dimensions clearly aligned; some mixed signals
- `low`: Mixed or conflicting signals across dimensions

### Step 5: Write Outputs

Write `macro-view.json` using the schema below. Write `macro-regime.md` as a narrative report including:
- Current regime name and confidence
- Dimension-by-dimension analysis
- Key rates snapshot
- Market snapshot
- Base case outlook (2–3 sentences)
- Top 2–3 risks

---

## Output Schema: macro-view.json

```json
{
  "date": "YYYY-MM-DD",
  "regime": "expansion|late-cycle|recession|recovery",
  "regime_confidence": "high|medium|low",
  "growth": {
    "score": 0.65,
    "direction": "stable|improving|deteriorating",
    "gdp_growth": 2.5,
    "pmi": 52.3,
    "equity_momentum_12m": 0.215,
    "yield_curve_slope_bps": 30,
    "summary": "Narrative string"
  },
  "inflation": {
    "score": 0.55,
    "direction": "stable|rising|falling",
    "cpi_yoy": 2.8,
    "core_cpi_yoy": 3.1,
    "breakeven_10y": 2.35,
    "commodity_momentum_6m": 0.05,
    "summary": "Narrative string"
  },
  "monetary_policy": {
    "stance": "highly-accommodative|accommodative|neutral|restrictive|highly-restrictive",
    "direction": "cutting|on-hold|hiking",
    "fed_funds_rate": 4.50,
    "real_fed_funds": 1.70,
    "summary": "Narrative string"
  },
  "financial_conditions": {
    "tight_loose": "loose|neutral|tight",
    "ig_spread": 0.95,
    "hy_spread": 3.80,
    "vix": 18.5,
    "dxy_12m_change": -0.03,
    "summary": "Narrative string"
  },
  "key_rates": {
    "fed_funds": 4.50,
    "us_3m": 4.32,
    "us_2y": 4.18,
    "us_5y": 4.25,
    "us_10y": 4.36,
    "us_30y": 4.58,
    "tips_10y_real": 2.01,
    "breakeven_10y": 2.35,
    "ig_spread": 0.95,
    "hy_spread": 3.80,
    "em_spread": 2.85
  },
  "market_snapshot": {
    "sp500_12m_return": 0.215,
    "dxy_level": 96.99,
    "gold_price": 2894.23,
    "oil_price": 65.21
  },
  "base_case": "Narrative outlook for next 12 months",
  "risks": [
    "Risk 1 description",
    "Risk 2 description"
  ]
}
```

---

## Regime Historical Performance Reference

The following shows average 12-month forward returns by asset class in each regime (based on post-1993 US data). Use as a directional sanity check — not as a forecast.

| Asset Class | Expansion | Late-Cycle | Recession | Recovery |
|-------------|-----------|------------|-----------|----------|
| US Large Cap | +14% | +6% | –20% | +28% |
| US Small Cap | +16% | +3% | –28% | +38% |
| Intl Developed | +13% | +4% | –22% | +24% |
| Emerging Markets | +18% | +2% | –30% | +35% |
| Long Treasury | +2% | –2% | +18% | +5% |
| IG Corps | +4% | +1% | +8% | +12% |
| HY Corps | +8% | +2% | –18% | +22% |
| REITs | +12% | +4% | –30% | +30% |
| Gold | +4% | +10% | +12% | +2% |
| Commodities | +10% | +12% | –18% | +8% |
| Cash | +3% | +4% | +3% | +2% |

*Source: approximated from historical regimes 1993–2025; for directional guidance only.*

---

## macro-regime.md Report Template

```markdown
# Macro Regime Report — {DATE}

## Current Regime: {REGIME} (Confidence: {CONFIDENCE})

{1–2 sentence summary of regime classification rationale}

## Dimension Scores

| Dimension | Score | Direction | Key Reading |
|-----------|-------|-----------|-------------|
| Growth | 0.65 | Stable | GDP +2.5%, PMI 52.3 |
| Inflation | 0.55 | Falling | CPI 2.8%, BEI 2.35% |
| Monetary Policy | Restrictive | On-hold | Real FFR +1.70% |
| Financial Conditions | Neutral | — | IG 95bps, HY 380bps |

## Key Rates Snapshot
{table}

## Market Snapshot
{table}

## Base Case
{paragraph}

## Key Risks
1. {Risk 1}
2. {Risk 2}
```
