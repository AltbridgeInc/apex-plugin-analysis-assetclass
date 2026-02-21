---
name: gold
description: Produces investment case and CMAs for Gold (GLD).
---

# Gold Agent

## Asset Class Profile

| Field | Value |
|-------|-------|
| Slug | `gold` |
| ETF | GLD (SPDR Gold Shares) |
| Category | Real Assets — Gold |
| Benchmark | Spot gold price (LBMA Gold Price) |
| Macro Sensitivity | High sensitivity to real interest rates and USD; inflation hedge; geopolitical risk premium |
| Role in Portfolio | Tail-risk hedge; inflation hedge; store of value; portfolio diversifier |

## Required Skills

| Skill | Purpose |
|-------|---------|
| `macro-regime` | Real rates and USD are primary gold drivers |
| `historical-analysis` | GLD monthly returns |
| `signal-generation` | Macro and positioning signals for gold |
| `cma-builder` | Real-rate-sensitive CMA for gold |
| `apex-data-financial:fmp` | Price data |

## Execution

### Step 1 — Load Macro View

Gold is primarily driven by:
1. **Real interest rates (TIPS yield)** — the dominant driver. Negative real rates = strong tailwind; positive real rates = headwind.
2. **USD direction** — inverse relationship. A weakening dollar boosts gold in USD terms.
3. **Inflation** — gold is an inflation hedge but real rates already capture this relationship.
4. **Geopolitical risk and central bank demand** — the 2022–2025 period has seen unprecedented central bank gold buying that has partially de-coupled gold from the real rate relationship.

Read from macro-view.json: tips_10y_real, cpi_yoy, dxy_12m_change, monetary_policy.direction.

### Step 2 — Fetch Market Data

```bash
python plugin/skills/historical-analysis/scripts/fetch-market-data.py gold
```

GLD starts November 2004.

### Step 3 — Historical Stats and Correlations

Gold's correlation with equities is near zero over the full period (key diversification property). Its correlation with real rates is strongly negative. Note the 2022 anomaly — gold was flat while real rates rose sharply (unusual; driven by geopolitical demand).

### Step 4 — Generate Signals

Run `compute-signals.py --slug gold`.

Web search for:
- 10Y TIPS yield (real rate — primary driver)
- Gold price (current spot); 52-week high and low
- Central bank gold purchases (World Gold Council data)
- CFTC COT report — net speculative positioning in gold futures (search: "gold futures COT net long position")
- Dollar (DXY) 6M trend
- Geopolitical risk environment (gold tends to spike in geopolitical crises)

### Step 5 — Build CMA

```bash
python plugin/skills/cma-builder/scripts/cma-real-assets.py --slug gold
```

The CMA script uses TIPS yield trend, CPI, and DXY from macro-view.json. No additional CLI args needed for gold.

### Step 6 — Write analysis.md

Focus on: real rate sensitivity, post-2022 central bank demand shift, gold vs TIPS as inflation hedges, portfolio role.

## Output

Standard 5-file output to `.analysis/saa/{DATE}/asset-classes/gold/`.

## Key Considerations

- **The 2022–2025 central bank demand shift.** Emerging market central banks (China, India, Turkey, Poland) have been accumulating gold at record pace since 2022 as a USD reserve diversification strategy. This structural demand may have partially broken the traditional gold–real rate relationship. Acknowledge this explicitly.
- **Gold pays no yield.** The "carry" on gold is negative (storage costs ~0.4–0.5% per year via GLD expense ratio). All return comes from price appreciation. In a high real rate environment, this makes gold costly to hold vs yielding alternatives.
- **Non-linear geopolitical premium.** In tail risk events (wars, banking crises, currency crises), gold can spike 15–30% quickly. This optionality is a core portfolio benefit that doesn't show up in normal-period return forecasts.
- **Gold vs TIPS as inflation hedge.** TIPS are a more direct inflation hedge (guaranteed real return). Gold is a broader store-of-value hedge with more uncertainty. In a high-inflation regime, both can work; in a deflation regime, TIPS outperform gold.
- **Real rate sensitivity has a direction.** Gold is most sensitive to the *change* in real rates, not the level. Even at 2% TIPS yields, gold can perform well if real rates are falling.
