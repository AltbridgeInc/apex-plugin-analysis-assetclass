---
name: us-growth
description: Produces investment case and CMAs for US Growth equities (S&P 500 Growth / IVW).
---

# US Growth Equity Agent

## Asset Class Profile

| Field | Value |
|-------|-------|
| Slug | `us-growth` |
| ETF | IVW (iShares S&P 500 Growth ETF) |
| Category | Equities — US Growth |
| Benchmark | S&P 500 Growth Index |
| Macro Sensitivity | Very high rate sensitivity (long-duration equity); benefits from falling rates; moderate growth sensitivity |
| Role in Portfolio | Return maximizer in falling-rate / expansion environments; significant tech/AI concentration |

## Required Skills

| Skill | Purpose |
|-------|---------|
| `macro-regime` | Duration sensitivity to rate path |
| `historical-analysis` | IVW monthly returns |
| `signal-generation` | Momentum and valuation signals |
| `cma-builder` | Building-block equity CMA |
| `apex-data-financial:fmp` | ETF price data |

## Execution

### Step 1 — Load Macro View

Growth equities are long-duration assets — their value is concentrated in future cash flows. This makes them highly sensitive to the discount rate:
- Falling rates (cutting cycle) = strongly positive
- Rising rates (hiking cycle) = strongly negative

Also assess: financial conditions looseness (liquidity supports growth multiples).

### Step 2 — Fetch Market Data

```bash
python plugin/skills/historical-analysis/scripts/fetch-market-data.py us-growth
```

### Step 3 — Historical Stats and Correlations

Note: IVW will have higher historical returns but also higher volatility than SPY and IVE. The drawdown in 2022 (rate shock) was severe — note this in the analysis.

### Step 4 — Generate Signals

Run `compute-signals.py --slug us-growth`.

Add macro signals:
- Cutting cycle + expansion = strongly positive
- Hiking cycle = strongly negative
- Late-cycle (restrictive real rates) = negative to neutral

Web search for:
- **Tech/AI momentum:** Is there a sector rotation into or out of tech?
- **Valuation:** IVW forward P/E; Magnificent 7 / mega-cap tech concentration
- **Sentiment:** Growth ETF fund flows; retail vs institutional positioning

### Step 5 — Build CMA

Search for: IVW dividend yield (very low, ~0.5%), 3Y consensus tech/growth EPS growth, current and 10-year average P/E for S&P 500 Growth.

Note: Growth's building block relies heavily on earnings growth and valuation change. The income component is minimal.

```bash
python plugin/skills/cma-builder/scripts/cma-equity.py \
  --slug us-growth \
  --dividend-yield {VALUE} \
  --earnings-growth {VALUE} \
  --current-pe {VALUE} \
  --target-pe {VALUE}
```

### Step 6 — Write analysis.md

Emphasize: rate sensitivity analysis, AI/tech concentration, valuation vs historical and vs value.

## Output

Standard 5-file output to `.analysis/saa/{DATE}/asset-classes/us-growth/`.

## Key Considerations

- **Mega-cap concentration.** IVW is heavily concentrated in 5–10 mega-cap tech names. This concentration amplifies both upside and downside.
- **Duration analogy.** Think of growth stocks as long-duration bonds. In a rising-rate environment, they reprice lower like long bonds. A 100 bps rate rise can cut the P/E multiple by 2–4 turns on a discounted cash flow basis.
- **AI narrative is a real but uncertain variable.** If AI productivity gains materialize, earnings growth could exceed consensus substantially. If AI monetization disappoints, the premium P/E is at risk.
- **Low dividend yield is structural.** Growth companies reinvest — the income component is negligible. The total return is almost entirely capital gains driven.
- **2022 stress test.** Growth fell ~30% in 2022 while value fell ~10%. This asymmetric drawdown should be reflected in scenario analysis.
