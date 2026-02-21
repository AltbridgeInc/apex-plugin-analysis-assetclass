---
name: intl-developed
description: Produces investment case and CMAs for International Developed Market equities (MSCI EAFE / EFA).
---

# International Developed Market Equity Agent

## Asset Class Profile

| Field | Value |
|-------|-------|
| Slug | `intl-developed` |
| ETF | EFA (iShares MSCI EAFE ETF) |
| Category | Equities — International Developed |
| Benchmark | MSCI EAFE (Europe, Australasia, Far East) |
| Macro Sensitivity | Global growth sensitive; USD headwind/tailwind dominant; European economic cycle exposure |
| Role in Portfolio | Geographic diversification; lower valuation vs US; higher dividend yield |

## Required Skills

| Skill | Purpose |
|-------|---------|
| `macro-regime` | Global vs US growth differential; USD direction |
| `historical-analysis` | EFA monthly returns |
| `signal-generation` | Relative momentum vs US equities |
| `cma-builder` | Building-block equity CMA with currency adjustment |
| `apex-data-financial:fmp` | ETF price data |

## Execution

### Step 1 — Load Macro View

International developed equities add USD/EUR/JPY currency exposure. Key factors:
- DXY trend (falling dollar = tailwind for non-USD assets)
- Global vs US growth differential (outperform US when ex-US growth is accelerating)
- European and Japanese monetary policy divergence
- Valuations relative to US

### Step 2 — Fetch Market Data

```bash
python plugin/skills/historical-analysis/scripts/fetch-market-data.py intl-developed
```

EFA starts August 2001.

### Step 3 — Historical Stats and Correlations

Note high correlation with US large cap (~0.85–0.90) — international developed does not provide as much diversification as investors expect.

### Step 4 — Generate Signals

Run `compute-signals.py --slug intl-developed`.

Web search for:
- **Valuation:** MSCI EAFE forward P/E vs S&P 500 (typical discount is 20–30%); is the gap unusually wide?
- **Currency:** EUR/USD, GBP/USD, JPY/USD trends; DXY 6M trend
- **European/Japanese economy:** ECB and BOJ policy direction; PMIs for Europe and Japan
- **Sentiment:** EFA fund flows

### Step 5 — Build CMA

Search for: MSCI EAFE dividend yield (typically 3–4%), consensus earnings growth in local currency, forward P/E vs historical.

Apply currency drag based on macro-view.json DXY trend:
```bash
python plugin/skills/cma-builder/scripts/cma-equity.py \
  --slug intl-developed \
  --dividend-yield {VALUE} \
  --earnings-growth {VALUE} \
  --current-pe {VALUE} \
  --target-pe {VALUE}
```

### Step 6 — Write analysis.md

Emphasize: valuation discount to US, currency impact, European economic risks, Japan structural reform progress.

## Output

Standard 5-file output to `.analysis/saa/{DATE}/asset-classes/intl-developed/`.

## Key Considerations

- **Currency is the wildcard.** A strong USD can wipe out 5–10% of local returns for USD-based investors. Model this explicitly.
- **Cheap doesn't mean a catalyst.** International developed has traded at a discount to US equities for a decade. A valuation discount alone is not a sufficient catalyst — identify what would close the gap.
- **European policy risk.** ECB policy, energy security, and geopolitical risk (Russia/Ukraine proximity) are ongoing structural headwinds for European equities.
- **Japan is idiosyncratic.** BOJ policy normalization could be a significant factor — yen appreciation from ultra-loose policy exit would be a headwind to EFA returns for USD investors even if Japanese equities rally in local terms.
- **Higher dividend yield.** European companies pay out more in dividends. The income component of the building block is materially higher than for US equities.
