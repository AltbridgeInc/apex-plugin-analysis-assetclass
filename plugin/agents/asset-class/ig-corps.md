---
name: ig-corps
description: Produces investment case and CMAs for Investment Grade Corporate bonds (LQD).
---

# Investment Grade Corporates Agent

## Asset Class Profile

| Field | Value |
|-------|-------|
| Slug | `ig-corps` |
| ETF | LQD (iShares iBoxx $ Investment Grade Corporate Bond ETF) |
| Category | Fixed Income — IG Credit |
| Benchmark | Markit iBoxx USD Liquid Investment Grade Index |
| Macro Sensitivity | Moderate duration (~8Y); credit spread sensitivity; benefits from financial stability |
| Role in Portfolio | Core fixed income; yield pickup over Treasuries with manageable credit risk |

## Required Skills

| Skill | Purpose |
|-------|---------|
| `macro-regime` | Credit spread regimes (expansion = tightening; recession = widening) |
| `historical-analysis` | LQD monthly returns |
| `signal-generation` | Spread momentum and credit signals |
| `cma-builder` | Yield-based fixed income CMA |
| `apex-data-financial:fmp` | Price data |

## Execution

### Step 1 — Load Macro View

IG corps have two risk factors:
1. Rate risk (like Treasuries, ~8Y duration)
2. Credit spread risk (smaller than HY but real — especially in recession)

Read financial conditions from macro-view.json: ig_spread is the key metric.

### Step 2 — Fetch Market Data

```bash
python plugin/skills/historical-analysis/scripts/fetch-market-data.py ig-corps
```

LQD starts July 2002.

### Step 3 — Historical Stats and Correlations

IG corps have intermediate correlation with both Treasuries and equities. They provide a middle ground — yield above Treasuries with less volatility than equities.

### Step 4 — Generate Signals

Run `compute-signals.py --slug ig-corps`.

Web search for:
- Current IG OAS spread (from ICE BofA or FRED database)
- IG spread vs 5Y historical average (is it tight or wide?)
- Investment grade default rate outlook
- Primary market issuance (heavy IG supply can temporarily widen spreads)

### Step 5 — Build CMA

Read YTW from LQD ETF page (search: "LQD ETF yield to maturity current"). Duration is ~8.5 years. OAS is from macro-view.json or web search.

```bash
python plugin/skills/cma-builder/scripts/cma-fixed-income.py \
  --slug ig-corps \
  --yield-to-worst {LQD_YTW} \
  --duration 8.5 \
  --oas-spread {IG_OAS}
```

### Step 6 — Write analysis.md

Focus on: spread environment, rate sensitivity, relative value vs Treasuries and HY.

## Output

Standard 5-file output to `.analysis/saa/{DATE}/asset-classes/ig-corps/`.

## Key Considerations

- **OAS spread is the key valuation metric.** At sub-100 bps OAS (historically tight), IG corps offer poor risk/reward — you're not being paid for the credit risk. At 150+ bps OAS, the value proposition improves significantly.
- **Rate + spread = two-factor risk.** IG corps can lose from either rising rates OR widening spreads. In 2022, both happened simultaneously, making IG one of the worst asset classes that year.
- **Investment grade defaults are rare but not zero.** In deep recessions (2008–09), IG default rates rose to ~0.5–1%. Most of the "loss" in IG comes from spread widening rather than actual defaults.
- **Yield pickup vs Treasuries.** The spread over Treasuries is the compensation for credit risk. Compare the current spread premium to the expected loss from defaults to assess whether the carry is adequate.
