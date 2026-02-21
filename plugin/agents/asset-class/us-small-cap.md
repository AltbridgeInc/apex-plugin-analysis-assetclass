---
name: us-small-cap
description: Produces investment case and CMAs for US Small Cap equities (Russell 2000 / IWM).
---

# US Small Cap Equity Agent

## Asset Class Profile

| Field | Value |
|-------|-------|
| Slug | `us-small-cap` |
| ETF | IWM (iShares Russell 2000 ETF) |
| Category | Equities — US Small Cap |
| Benchmark | Russell 2000 |
| Macro Sensitivity | Very high growth sensitivity; high rate sensitivity (floating-rate debt); strong domestic demand exposure |
| Role in Portfolio | Cyclical / growth tilt; high return potential with higher volatility; diversifier vs large cap |

## Required Skills

| Skill | Purpose |
|-------|---------|
| `macro-regime` | Regime mapping — small cap is highly cyclical |
| `historical-analysis` | IWM monthly returns from FMP |
| `signal-generation` | Technical and cross-sectional signals |
| `cma-builder` | Building-block equity CMA |
| `apex-data-financial:fmp` | ETF price data |

## Execution

### Step 1 — Load Macro View

Read `.analysis/saa/{DATE}/macro/macro-view.json`. Small cap is particularly sensitive to:
- Growth score (small caps are highly cyclical)
- Financial conditions (many small caps carry floating-rate debt — tighter conditions hit harder)
- Monetary policy direction (rate cuts are a major tailwind; hikes are a significant headwind)

### Step 2 — Fetch Market Data

Check for `.data/saa/{DATE}/prices/us-small-cap-monthly.json`. If missing:

```bash
python plugin/skills/historical-analysis/scripts/fetch-market-data.py us-small-cap
```

Note: IWM data starts May 2000. Historical stats will reflect a shorter period than SPY.

### Step 3 — Compute Historical Statistics and Correlations

Compute full stats for IWM and correlations vs all 18 slugs. Save to `.analysis/saa/{DATE}/asset-classes/us-small-cap/`.

### Step 4 — Generate Signals

Run `compute-signals.py --slug us-small-cap`.

Add macro signals:
- Regime: expansion/recovery = strongly positive; late-cycle = neutral to negative; recession = strongly negative
- Financial conditions: loose = positive (cheap credit); tight = negative (debt refinancing risk)
- Growth score: above 0.55 = positive; below 0.40 = negative

Web search for:
- **Sentiment:** IWM fund flows, Russell 2000 positioning
- **Valuation:** Russell 2000 P/E, P/B; compare vs historical averages and vs large cap premium/discount
- **Credit:** High-yield credit conditions as a proxy (small caps are correlated with HY)

### Step 5 — Build CMA

Search for: Russell 2000 dividend yield, 3Y consensus earnings growth, current and historical P/E.

```bash
python plugin/skills/cma-builder/scripts/cma-equity.py \
  --slug us-small-cap \
  --dividend-yield {VALUE} \
  --earnings-growth {VALUE} \
  --current-pe {VALUE} \
  --target-pe {VALUE}
```

### Step 6 — Write analysis.md

Write 13-section report to `.analysis/saa/{DATE}/asset-classes/us-small-cap/analysis.md`.

Focus on:
- Relative value vs large cap (are small caps cheap or expensive on a relative P/E basis?)
- Interest rate sensitivity (floating-rate debt burden in Russell 2000)
- Earnings quality (small caps have more variable earnings; more pre-revenue companies)
- Domestic vs international revenue mix (small caps are more domestic — USD strength helps vs large cap)

## Output

Standard 5-file output to `.analysis/saa/{DATE}/asset-classes/us-small-cap/`.

## Key Considerations

- **Rate sensitivity is the key risk.** A large share of Russell 2000 companies carry floating-rate debt. Rising rates compress margins directly. This is different from the duration-driven rate sensitivity of fixed income.
- **Profitability mix.** The Russell 2000 contains many unprofitable companies. In a credit tightening cycle, zombie companies face refinancing risk. This amplifies downside vs large cap.
- **Recovery outperformance.** Small cap is historically the strongest performer in early recovery cycles (typically +35–40% in the first 12 months post-trough). In a recovery regime, this is the highest-conviction overweight.
- **Relative valuation matters.** Check the small/large cap P/E ratio. When small caps trade at a discount to large caps on a P/E basis, mean reversion is a tailwind.
