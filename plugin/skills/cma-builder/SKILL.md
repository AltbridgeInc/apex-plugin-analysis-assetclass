---
name: cma-builder
description: Capital Market Assumption building-block methodology for all three asset categories. Produces expected return, volatility, and scenario outputs for each of the 18 asset classes.
---

# CMA Builder Skill

## Purpose

Produce forward-looking Capital Market Assumptions (CMAs) for each asset class using a building-block methodology. CMAs are the primary output consumed by the pm-saa plugin for portfolio construction.

**Horizon:** 3 years (primary). 5-year and 10-year variants are noted where relevant.

---

## Contract

**Inputs:**
- `.db/analysis/assetclass/{DATE}/macro/macro-view.json` — regime, rates, financial conditions
- `.db/analysis/assetclass/{DATE}/asset-classes/{slug}/historical-stats.json` — historical vol, Sharpe
- `.db/analysis/assetclass/{DATE}/asset-classes/{slug}/signals.json` — composite signal direction
- Web search for current yield, spread, P/E, dividend yield data as needed per script

**Outputs:**
- `.db/analysis/assetclass/{DATE}/asset-classes/{slug}/cma.json`

---

## Methodology by Asset Category

### Category 1: Equities — Building Block

**Script:** `cma-equity.py`

**Formula:**
```
Expected Return = Income Yield + Earnings Growth + Valuation Change + Currency Effect
```

**Components:**

| Component | Description | Data Source |
|-----------|-------------|-------------|
| `income_yield` | Current dividend yield (TTM) | Web search / FMP |
| `growth` | Consensus earnings growth (3Y forward) | Web search / analyst estimates |
| `valuation_change` | Mean reversion of P/E toward historical average over 3Y | Compute: (target_pe / current_pe)^(1/3) – 1 |
| `currency` | For non-USD assets: USD trend adj. | From macro-view.json DXY change |

**Growth Priors (use if web data unavailable):**
- US Large Cap: 7–9% nominal earnings growth
- US Small Cap: 8–12% (higher growth, higher variance)
- US Value: 5–7% (slower earnings growth, higher dividends)
- US Growth: 10–14% (revenue-driven, low dividends)
- Intl Developed: 5–8% (local currency); subtract 0–2% USD currency drag
- Emerging Markets: 8–12% (local); adjust for USD/EM FX trend

**Regime adjustments to expected return:**

| Regime | Equity Return Adj |
|--------|------------------|
| expansion | +0 to +1% |
| late-cycle | –1 to –2% |
| recession | –3 to –5% (bear scenario dominates) |
| recovery | +1 to +3% |

**Volatility:** Use historical annualized volatility as the primary estimate. Apply regime adjustment:
- Recession: +5–8% to volatility estimate
- Recovery: –2–4% from historical
- Expansion / Late-Cycle: near historical

---

### Category 2: Fixed Income — Yield-Based

**Script:** `cma-fixed-income.py`

**Formula:**
```
Expected Return = Yield to Worst – Duration Risk Premium ± Credit Spread Adjustment + Currency (for non-USD)
```

**Components:**

| Component | Description | Data Source |
|-----------|-------------|-------------|
| `yield_to_worst` | Current YTW of the ETF | Web search / ETF provider |
| `duration_risk` | Duration × expected rate change over horizon | From macro-view.json key_rates + outlook |
| `credit_spread_adj` | Expected OAS spread compression/widening | From macro-view.json financial_conditions |
| `currency` | Non-USD bonds: DXY adj. | macro-view.json dxy_12m_change |

**Duration Reference:**

| Slug | ETF | Approx Duration |
|------|-----|-----------------|
| short-treasury | SHY | ~2 years |
| interm-treasury | IEF | ~7 years |
| long-treasury | TLT | ~17 years |
| ig-corps | LQD | ~8 years |
| hy-corps | HYG | ~4 years |
| intl-sovereign-bonds | BWX | ~8 years |
| intl-corps | PICB | ~7 years |
| usd-em-debt | EMB | ~7 years |

**Rate Change Assumption:** Use macro-view.json `monetary_policy.direction` and `key_rates.us_10y` to project a rate path. In a "cutting" environment, assume 10Y falls 50–100 bps over 3Y; "on-hold" ±25 bps; "hiking" +50–100 bps.

**Duration Risk Calculation:**
```
duration_risk = – duration × expected_rate_change_3y / 3
```
(annualized; negative when rates rise)

**Regime adjustments to fixed income:**

| Regime | Treasury Duration | Credit Spreads |
|--------|------------------|----------------|
| expansion | Neutral | Tightening (positive for credit) |
| late-cycle | Reduce duration | Widening risk (negative for credit) |
| recession | Duration positive | Blowout risk for HY |
| recovery | Neutral | Strong compression |

**Volatility:** Use historical annualized volatility. Fixed income vol is relatively stable — apply minimal regime adjustment.

---

### Category 3: Real Assets

**Script:** `cma-real-assets.py`

Three distinct methodologies:

#### 3a. REITs

```
Expected Return = Cap Rate (NOI / property value) + NOI Growth – Valuation Change
```

| Component | Data Source |
|-----------|-------------|
| cap_rate | NAREIT data via web search; typical range 4–7% |
| noi_growth | Analyst consensus 3Y NOI growth |
| valuation_change | Price/NAV vs historical; compute mean reversion |

Also highly sensitive to interest rates. Apply:
```
rate_drag = duration_equiv × rate_change_adj
```
(REITs have implicit ~5–7 year duration sensitivity to rates)

#### 3b. Gold

```
Expected Return = Real Rate Effect + Inflation Hedge + USD Effect + Convenience Yield
```

| Component | Formula | Typical Range |
|-----------|---------|---------------|
| `real_rate_effect` | –(change in 10Y TIPS yield × sensitivity) | Primary driver; negative real rates = gold positive |
| `inflation_hedge` | +0.5 × (CPI – 2.5%) if CPI > 2.5% | 0–2% |
| `usd_effect` | –0.6 × DXY expected change | –2% to +2% |
| `convenience_yield` | ~0.5% (gold lease rate approximation) | 0.5% |

Gold real rate sensitivity: For every 100 bps increase in TIPS yield, gold loses approximately 10–15%. This relationship has weakened post-2022 (central bank demand has partially offset).

#### 3c. Commodities

```
Expected Return = Roll Yield + Spot Price Change + Collateral Yield
```

| Component | Description | Typical Range |
|-----------|-------------|---------------|
| `roll_yield` | Futures curve shape: backwardation (+) or contango (–) | –4% to +4% |
| `spot_change` | Supply/demand outlook, regime-driven | –5% to +15% |
| `collateral_yield` | T-bill yield on posted collateral | = BIL yield (~4%) |

**Regime impact on commodities:**

| Regime | Expected Spot Change | Roll Yield |
|--------|---------------------|-----------|
| expansion | +5–10% | Neutral |
| late-cycle | +8–15% (inflation driven) | Positive (backwardation) |
| recession | –10–20% | Negative (contango) |
| recovery | +3–8% | Improving |

---

### Category 4: Cash

```
Expected Return = Current BIL Yield (annualized)
Volatility = ~0.2% (near zero)
```

Read from `macro-view.json.key_rates.us_3m`. Adjust slightly for direction of Fed policy.

---

## Scenario Construction

All CMA scripts produce three scenarios with assigned probabilities. Scenario definitions:

| Scenario | Probability (Base) | Description |
|----------|--------------------|-------------|
| bull | 25% | Regime improves or remains favorable; signals positive; returns +40% above base |
| base | 50% | Current regime continues; signals as computed |
| bear | 25% | Regime deteriorates; signals negative; returns –40% below base in equities, more in tail |

**Regime-conditional probability adjustments:**

| Regime | Bull P | Base P | Bear P |
|--------|--------|--------|--------|
| expansion | 30% | 50% | 20% |
| late-cycle | 20% | 45% | 35% |
| recession | 10% | 40% | 50% |
| recovery | 35% | 50% | 15% |

**Signal composite adjustment:**
- composite_signal = positive → shift 5% probability from bear to bull
- composite_signal = negative → shift 5% probability from bull to bear

---

## Output Schema: cma.json

```json
{
  "asset_class": "us-large-cap",
  "date": "YYYY-MM-DD",
  "horizon_years": 3,
  "methodology": "building-block",
  "expected_return_nominal": 0.085,
  "expected_return_real": 0.060,
  "volatility": 0.165,
  "sharpe_ratio_forward": 0.33,
  "components": {
    "income_yield": 0.014,
    "growth": 0.080,
    "valuation_change": -0.009,
    "currency": 0.000
  },
  "regime": "expansion",
  "composite_signal": "positive",
  "scenarios": {
    "bull": {"probability": 0.30, "return": 0.140, "description": "Soft landing, earnings beat"},
    "base": {"probability": 0.50, "return": 0.085, "description": "Gradual disinflation, steady growth"},
    "bear": {"probability": 0.20, "return": 0.010, "description": "Recession materializes, multiple compression"}
  }
}
```

**Note:** `expected_return_real = expected_return_nominal – current_cpi` (approximate). For long-horizon use expected inflation from breakeven data.

---

## Validation Rules

1. Scenario probabilities must sum to 1.0 (±0.001 tolerance)
2. Bear scenario return must be less than base; bull must be greater
3. Volatility must be > 0
4. For equities: expected return must be between –20% and +25% per year
5. For Treasuries: expected return should not exceed current YTW + 3% materially (sanity check)
6. Print warnings to stdout if any validation fails; do not crash, but flag in the JSON with `"validation_warnings": [...]`
