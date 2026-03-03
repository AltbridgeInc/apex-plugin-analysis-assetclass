---
name: signal-generation
description: Signal generation methodology for 18 asset classes. Covers technical signals (scripted), macro signals (from macro-view.json), sentiment signals (web search), and valuation signals (asset-class specific).
---

# Signal Generation Skill

## Purpose

Produce a standardized `signals.json` file for each asset class capturing four signal types: macro regime alignment, technical momentum and trend, sentiment, and valuation. Signals feed directly into the CMA narrative and scenario weighting.

---

## Contract

**Inputs:**
- `.db/analysis/assetclass/{DATE}/macro/macro-view.json` — current macro regime
- `.db/data/saa/{DATE}/prices/{slug}-monthly.json` — monthly return series
- Web search for sentiment and valuation data specific to each asset class

**Outputs:**
- `.db/analysis/assetclass/{DATE}/asset-classes/{slug}/signals.json`

---

## Signal Types

### 1. Macro Signal (from macro-view.json)

The macro signal captures whether the current regime is historically favorable for this asset class. Read from `macro-view.json` and apply the regime-asset class alignment table:

| Regime | Favored Asset Classes | Unfavored Asset Classes |
|--------|-----------------------|------------------------|
| expansion | us-large-cap, us-small-cap, emerging-markets, hy-corps, reits, commodities | long-treasury, gold |
| late-cycle | gold, commodities, short-treasury, us-value | us-growth, long-treasury, hy-corps |
| recession | long-treasury, interm-treasury, gold | equities, hy-corps, reits, commodities |
| recovery | us-small-cap, emerging-markets, hy-corps, reits | long-treasury, cash |

Produce one macro signal per asset class:
```json
{"type": "macro", "indicator": "regime_alignment", "reading": "expansion", "direction": "positive|negative|neutral"}
```

Also add individual signals for growth, inflation, and financial conditions alignment:
```json
{"type": "macro", "indicator": "growth_score", "reading": "0.65 (stable)", "direction": "positive"}
{"type": "macro", "indicator": "financial_conditions", "reading": "neutral", "direction": "neutral"}
```

### 2. Technical Signals (from compute-signals.py)

Computed from the monthly return series. The script `compute-signals.py` outputs the `technical` block of signals.json.

#### Momentum Signals

| Indicator | Computation | Bullish Threshold | Bearish Threshold |
|-----------|-------------|-------------------|-------------------|
| 3M momentum | Sum of last 3 monthly returns | > +3% | < –3% |
| 6M momentum | Sum of last 6 monthly returns | > +5% | < –5% |
| 12M momentum | Sum of last 12 monthly returns | > +8% | < –8% |

#### Trend Signals

| Indicator | Computation | Bullish | Bearish |
|-----------|-------------|---------|---------|
| 2M/10M MA trend | 2-month avg price > 10-month avg price | True | False |
| Price vs 12M high | Current price / max price in last 12M | > 0.95 | < 0.85 |

#### Mean Reversion Signal

Compute the z-score of the 12M return relative to its rolling 5-year mean and std:
- z-score > +1.5: negative (stretched to upside, mean-reversion risk)
- z-score < –1.5: positive (oversold, mean-reversion opportunity)
- –1.5 to +1.5: neutral

#### Relative Momentum

Compare the slug's 6M return against the median 6M return of all 18 asset classes:
- Slug 6M return in top quartile: positive
- Slug 6M return in bottom quartile: negative
- Otherwise: neutral

#### Technical Signals JSON Format
```json
[
  {"type": "technical", "indicator": "momentum_3m", "reading": "+4.2%", "direction": "positive"},
  {"type": "technical", "indicator": "momentum_6m", "reading": "+7.8%", "direction": "positive"},
  {"type": "technical", "indicator": "momentum_12m", "reading": "+21.5%", "direction": "positive"},
  {"type": "technical", "indicator": "ma_trend_2m_10m", "reading": "above", "direction": "positive"},
  {"type": "technical", "indicator": "mean_reversion_zscore", "reading": "+1.72", "direction": "negative"},
  {"type": "technical", "indicator": "relative_momentum_6m", "reading": "top-quartile", "direction": "positive"}
]
```

### 3. Sentiment Signals (web search)

The agent performs web searches to assess market sentiment for this specific asset class. Look for:
- Fund flow data (ETF inflows/outflows over last 1–3 months)
- Institutional positioning (CFTC commitment of traders for relevant futures)
- Analyst consensus / rating changes
- News sentiment (positive/negative coverage over last 30 days)

Produce 1–3 sentiment signals. Example:
```json
{"type": "sentiment", "indicator": "etf_fund_flows_3m", "reading": "+$4.2B inflows", "direction": "positive"}
{"type": "sentiment", "indicator": "cftc_positioning", "reading": "Net long, declining", "direction": "neutral"}
```

### 4. Valuation Signals (asset-class specific)

Different metrics apply by category:

#### Equities
| Indicator | Metric | Cheap | Fair | Expensive |
|-----------|--------|-------|------|-----------|
| Forward P/E | vs 20Y avg | < –1 std | ±1 std | > +1 std |
| CAPE (Shiller) | vs 20Y avg | < 22 | 22–30 | > 35 |
| Earnings yield vs bonds | Earnings yield – 10Y yield | > +2% | –1% to +2% | < –1% |

#### Fixed Income
| Indicator | Metric | Attractive | Fair | Expensive |
|-----------|--------|-----------|------|-----------|
| Yield to worst | vs 5Y avg | > +100 bps | ±50 bps | < –100 bps |
| OAS spread | vs 5Y avg | > +50 bps | ±30 bps | < –50 bps |

#### Real Assets — Gold
| Indicator | Metric | Bullish | Neutral | Bearish |
|-----------|--------|---------|---------|---------|
| Real rates | 10Y TIPS yield | < 0% | 0–1% | > 2% |
| USD trend | DXY 12M | Falling | Flat | Rising |
| Gold/SPX ratio | vs 5Y avg | Below | Near | Above |

#### Real Assets — Commodities
| Indicator | Metric | Bullish | Neutral | Bearish |
|-----------|--------|---------|---------|---------|
| Supply/demand balance | IEA/EIA outlook | Deficit | Balanced | Surplus |
| Commodity momentum | DJP 6M | > +10% | –5% to +10% | < –5% |

#### Real Assets — REITs
| Indicator | Metric | Cheap | Fair | Expensive |
|-----------|--------|-------|------|-----------|
| Cap rate spread | Cap rate – 10Y Treasury | > 200 bps | 100–200 bps | < 100 bps |
| Price/NAV discount | vs book | < 0.95 | 0.95–1.05 | > 1.10 |

#### Cash
Cash valuation is simply the current yield vs inflation:
```json
{"type": "valuation", "indicator": "real_yield", "reading": "BIL yield 4.32% vs CPI 2.8% = real +1.5%", "direction": "positive"}
```

---

## Composite Signal

After all signals are gathered, compute the composite:

1. Count `positive`, `negative`, and `neutral` signals
2. Composite = direction with majority count
3. If tied between positive and negative: `neutral`
4. If all neutral: `neutral`

---

## Output Schema: signals.json

```json
{
  "asset_class": "us-large-cap",
  "date": "YYYY-MM-DD",
  "signals": [
    {"type": "macro", "indicator": "regime_alignment", "reading": "expansion", "direction": "positive"},
    {"type": "macro", "indicator": "growth_score", "reading": "0.65 (stable)", "direction": "positive"},
    {"type": "macro", "indicator": "financial_conditions", "reading": "neutral", "direction": "neutral"},
    {"type": "technical", "indicator": "momentum_3m", "reading": "+4.2%", "direction": "positive"},
    {"type": "technical", "indicator": "momentum_6m", "reading": "+7.8%", "direction": "positive"},
    {"type": "technical", "indicator": "momentum_12m", "reading": "+21.5%", "direction": "positive"},
    {"type": "technical", "indicator": "ma_trend_2m_10m", "reading": "above", "direction": "positive"},
    {"type": "technical", "indicator": "mean_reversion_zscore", "reading": "+1.72 (stretched)", "direction": "negative"},
    {"type": "technical", "indicator": "relative_momentum_6m", "reading": "top-quartile", "direction": "positive"},
    {"type": "sentiment", "indicator": "etf_fund_flows_3m", "reading": "+$4.2B inflows", "direction": "positive"},
    {"type": "sentiment", "indicator": "analyst_sentiment", "reading": "mostly bullish", "direction": "positive"},
    {"type": "valuation", "indicator": "forward_pe_vs_avg", "reading": "P/E 21.5x vs 18.0x avg (+1.9 std)", "direction": "negative"},
    {"type": "valuation", "indicator": "earnings_yield_vs_bonds", "reading": "4.7% earnings yield vs 4.36% 10Y = +34 bps spread", "direction": "neutral"}
  ],
  "composite_signal": "positive",
  "signal_count": {
    "positive": 9,
    "negative": 2,
    "neutral": 2
  }
}
```

---

## Guidance for Agents

- Run `compute-signals.py --slug {SLUG}` to get all technical signals
- Macro signals come from reading `macro-view.json` directly
- Sentiment and valuation require web search — search specifically for the asset class ETF, relevant futures, and analyst commentary
- Do not fabricate signal readings — if data is not available, use `"reading": "unavailable"` and `"direction": "neutral"`
- Typical signal count per asset class: 10–15 total signals
