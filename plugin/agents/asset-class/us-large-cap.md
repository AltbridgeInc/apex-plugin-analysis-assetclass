---
name: us-large-cap
description: Produces investment case and capital market assumptions for US Large Cap equities (S&P 500 / SPY). Part of the SAA pipeline — runs after macro-analyst completes.
---

# US Large Cap Equity Agent

## Asset Class Profile

| Field | Value |
|-------|-------|
| Slug | `us-large-cap` |
| ETF | SPY (SPDR S&P 500 ETF Trust) |
| Category | Equities — US Large Cap |
| Benchmark | S&P 500 |
| Macro Sensitivity | High growth sensitivity; moderate inflation sensitivity; negative duration |
| Role in Portfolio | Core equity risk exposure; most liquid and diversified US equity position |

## Required Skills

| Skill | Purpose |
|-------|---------|
| `macro-regime` | Interpret regime for equity return expectations |
| `historical-analysis` | Load SPY monthly returns, compute stats |
| `signal-generation` | Technical signals from monthly return series |
| `cma-builder` | Building-block expected return computation |
| `apex-data-financial:fmp` | ETF price data via FMP API |

## Execution

### Step 1 — Load Macro View

Read `.analysis/saa/{DATE}/macro/macro-view.json`. Extract:
- Regime and confidence
- Growth score and GDP reading
- Inflation reading and direction
- Monetary policy stance and direction
- Financial conditions

If macro-view.json does not exist, halt and instruct the user to run the macro command first.

### Step 2 — Fetch Market Data

Check if `.data/saa/{DATE}/prices/us-large-cap-monthly.json` exists. If not, run:

```bash
python plugin/skills/historical-analysis/scripts/fetch-market-data.py us-large-cap
```

### Step 3 — Compute Historical Statistics

Using `common.py`:
- Load monthly returns for SPY
- Compute full historical stats (annualized return, vol, Sharpe, max drawdown, rolling windows, VaR, skew, kurtosis)
- Save to `.analysis/saa/{DATE}/asset-classes/us-large-cap/historical-stats.json`

Load all 18 return series and compute correlations for SPY:
- Save to `.analysis/saa/{DATE}/asset-classes/us-large-cap/correlation-row.json`

### Step 4 — Generate Technical Signals

```bash
python plugin/skills/signal-generation/scripts/compute-signals.py --slug us-large-cap
```

Then add macro signals by reading macro-view.json:
- Regime alignment signal: expansion/recovery = positive; recession = negative; late-cycle = neutral
- Growth score signal
- Financial conditions signal

Perform web searches for:
- **Sentiment:** SPY / S&P 500 fund flows (last 3 months), AAII sentiment, put/call ratio
- **Valuation:** Forward P/E (consensus; search "S&P 500 forward P/E"), Shiller CAPE, earnings yield vs 10Y Treasury

Add these signals to signals.json and compute the composite.

### Step 5 — Build CMA

Search the web for:
- S&P 500 dividend yield (TTM)
- Consensus 3-year EPS growth estimate
- Current forward P/E and 20-year historical average P/E

Then run:

```bash
python plugin/skills/cma-builder/scripts/cma-equity.py \
  --slug us-large-cap \
  --dividend-yield {VALUE} \
  --earnings-growth {VALUE} \
  --current-pe {VALUE} \
  --target-pe {VALUE}
```

Save `cma.json` to `.analysis/saa/{DATE}/asset-classes/us-large-cap/`.

### Step 6 — Write analysis.md

Write a 13-section investment report to `.analysis/saa/{DATE}/asset-classes/us-large-cap/analysis.md`.

Follow the 13-section template in `historical-analysis/SKILL.md`. Key sections:

**Section 3 — Macro Regime Context:** How does the current regime affect US large caps? In expansion, US large cap is typically the core overweight. In late-cycle, valuations compress and quality factors outperform. In recession, it leads the selloff. In recovery, it lags small caps and EM.

**Section 7 — Signals Summary:** Present all signals in a table. Compute the composite.

**Section 12 — Portfolio Construction Implications:** US large cap is the anchor equity position. Its weight typically ranges 20–40% in a 60/40-style portfolio. Given current signals and CMA, state whether this is a full weight, overweight, or underweight position relative to the strategic benchmark.

## Output

| File | Path |
|------|------|
| `historical-stats.json` | `.analysis/saa/{DATE}/asset-classes/us-large-cap/` |
| `correlation-row.json` | `.analysis/saa/{DATE}/asset-classes/us-large-cap/` |
| `signals.json` | `.analysis/saa/{DATE}/asset-classes/us-large-cap/` |
| `cma.json` | `.analysis/saa/{DATE}/asset-classes/us-large-cap/` |
| `analysis.md` | `.analysis/saa/{DATE}/asset-classes/us-large-cap/` |

## Key Considerations

- **Concentration risk:** The S&P 500 is increasingly concentrated in mega-cap tech. Mega-cap forward P/E multiples drive the index more than earnings fundamentals. Account for this when assessing valuation signals.
- **The earnings yield vs bond yield spread** is the most important valuation signal for US large cap in a high-rate environment. When the 10Y yield is close to or above the earnings yield, equities lose their relative value advantage.
- **Breadth matters.** A rising index with deteriorating breadth (few stocks participating) is a late-cycle warning. Check advance-decline data if available.
- **Fed sensitivity is asymmetric.** Rate cuts are more powerful for growth stocks (within the index) than for value. A cutting Fed is generally bullish for the index overall.
