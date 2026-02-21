---
name: commodities
description: Produces investment case and CMAs for Broad Commodities (DJP / Bloomberg Commodity Index).
---

# Commodities Agent

## Asset Class Profile

| Field | Value |
|-------|-------|
| Slug | `commodities` |
| ETF | DJP (iPath Bloomberg Commodity Index Total Return ETN) |
| Category | Real Assets — Commodities |
| Benchmark | Bloomberg Commodity Index Total Return |
| Macro Sensitivity | Late-cycle inflation driver; supply/demand fundamentals; roll yield is significant return component |
| Role in Portfolio | Inflation hedge; late-cycle portfolio protection; diversification from financial assets |

## Required Skills

| Skill | Purpose |
|-------|---------|
| `macro-regime` | Commodities strongly outperform in late-cycle/inflationary regimes |
| `historical-analysis` | DJP monthly returns |
| `signal-generation` | Commodity momentum and supply/demand signals |
| `cma-builder` | Roll yield + spot + collateral CMA |
| `apex-data-financial:fmp` | Price data |

## Execution

### Step 1 — Load Macro View

Commodities are the strongest performer in late-cycle and inflationary regimes:
- Rising inflation (CPI > 3%) = commodities as inflation hedge
- Global growth acceleration = demand-side tailwind
- Futures curve shape (backwardation vs contango) is the roll yield determinant
- USD direction: weaker USD = commodity tailwind (commodities priced in USD globally)

DJP tracks a broad basket: energy (~30%), agriculture (~28%), metals (~20%), livestock.

### Step 2 — Fetch Market Data

```bash
python plugin/skills/historical-analysis/scripts/fetch-market-data.py commodities
```

DJP starts October 2006. Note: this is an ETN (exchange-traded note), not an ETF — it carries Barclays credit risk (counterparty risk). Typically negligible but worth noting.

### Step 3 — Historical Stats and Correlations

Commodities have moderate correlation with equities (~0.45–0.55) and near-zero correlation with Treasury bonds. The diversification benefit is best in inflationary environments when both equities and bonds struggle.

### Step 4 — Generate Signals

Run `compute-signals.py --slug commodities`.

Web search for:
- Oil price (WTI) — energy dominates Bloomberg Commodity Index
- Agricultural commodity prices (corn, wheat, soybeans — weather/supply driven)
- Metals: copper (global growth indicator), aluminum
- Commodity futures curve shape — is energy in backwardation or contango? (search: "WTI crude oil futures curve")
- OPEC+ production policy
- DXY trend (USD direction for commodity prices)
- China commodity demand outlook (China is the largest commodities consumer)

### Step 5 — Build CMA

Roll yield must be estimated. For DJP/Bloomberg Commodity Index, roll yield has historically been modestly negative (slight contango on average), but this varies by energy market conditions.

```bash
python plugin/skills/cma-builder/scripts/cma-real-assets.py \
  --slug commodities \
  --roll-yield {ESTIMATED_ROLL_YIELD}
```

### Step 6 — Write analysis.md

Focus on: roll yield environment, energy market dynamics, late-cycle inflation hedge role, China demand.

## Output

Standard 5-file output to `.analysis/saa/{DATE}/asset-classes/commodities/`.

## Key Considerations

- **Roll yield is the structural return drag.** In normal markets (contango), commodity futures roll at a loss as the near-month contract rolls to a higher-priced future contract. This drag has historically been –2 to –4% per year. However, supply shortages (backwardation) can flip this to a tailwind.
- **Late-cycle is the sweet spot.** Commodities historically return +10–15% in late-cycle periods when inflation is rising and supply is constrained. This is the primary regime-based use case.
- **Diversification when financial assets struggle.** In a high-inflation, rising-rate environment where both stocks and bonds underperform, commodities are one of the few assets that can deliver positive real returns.
- **Energy dominance.** Energy is ~30% of DJP. An oil price collapse (OPEC+ supply surge) can devastate the index regardless of metals and agricultural performance.
- **DJP is an ETN.** Unlike an ETF, it has Barclays counterparty risk. Consider DJP vs PDBC or DBC as alternatives in the underlying portfolio; for analysis, treat them as equivalent to the benchmark.
- **Commodity supply cycles are long.** Investment cycles in mining and energy take years. Supply shortages that emerge today can persist for 3–5 years — which fits the 3-year CMA horizon well.
