---
description: "Run macro regime classification for the SAA pipeline. Fetches FMP economic data, searches for current PMI and market data, classifies the macro regime, and writes macro-view.json."
argument-hint: "[--date YYYYMMDD]"
---

# /apex-analysis-assetclass:macro

Runs the macro regime classification step for the Strategic Asset Allocation pipeline.

## Usage

```
/apex-analysis-assetclass:macro
/apex-analysis-assetclass:macro --date 20260219
```

## Steps

### Step 1 — Parse Arguments

Check for `--date YYYYMMDD` argument. If provided, set `SAA_DATE={VALUE}`. If not provided, use today's date in YYYYMMDD format.

Set the environment variable for all subsequent script calls:
```
SAA_DATE={YYYYMMDD}
```

### Step 2 — Check for Existing Output

Check if `.db/analysis/assetclass/{DATE}/macro/macro-view.json` already exists.

If it exists and contains a `"date"` field matching today or the specified date, print:
```
[macro] macro-view.json already exists for {DATE}. Skipping.
```
And exit successfully.

If the file is stale or missing, proceed to Step 3.

### Step 3 — Fetch FMP Macro Data

Run the data fetch script:

```bash
SAA_DATE={DATE} python plugin/skills/macro-regime/scripts/fetch-macro-data.py
```

This fetches:
- Economic indicators (GDP, CPI, fed funds, unemployment, industrial production)
- Treasury yield curve (5 years of data)
- SPY 12-month price return

Verify the output files exist in `.db/data/saa/{DATE}/macro/`.

### Step 4 — Invoke Macro Analyst Agent

Invoke the `macro-analyst` agent. The agent will:
1. Extract indicator readings from cached data
2. Perform web searches for PMI, LEI, spreads, VIX, breakevens
3. Score growth, inflation, monetary policy, and financial conditions
4. Classify the macro regime
5. Write macro-view.json and macro-regime.md

### Step 5 — Print Regime Summary

After the agent completes, read `.db/analysis/assetclass/{DATE}/macro/macro-view.json` and print:

```
MACRO REGIME CLASSIFICATION — {DATE}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Regime:      {REGIME} ({CONFIDENCE} confidence)
Growth:      {score:.2f} — {direction}
Inflation:   {score:.2f} — {direction}
Policy:      {stance}, {direction}
Conditions:  {tight_loose}

Key rates:   FFR {fed_funds}% | 10Y {us_10y}% | IG {ig_spread*100:.0f}bps | HY {hy_spread*100:.0f}bps

Base case: {base_case}

Output: .db/analysis/assetclass/{DATE}/macro/
```

## Output Files

| File | Description |
|------|-------------|
| `.db/data/saa/{DATE}/macro/macro-indicators.json` | FMP economic indicator data |
| `.db/data/saa/{DATE}/macro/treasury-rates.json` | FMP treasury yield curve data |
| `.db/data/saa/{DATE}/macro/spy-prices.json` | SPY 13M price history |
| `.db/analysis/assetclass/{DATE}/macro/macro-view.json` | Structured regime output |
| `.db/analysis/assetclass/{DATE}/macro/macro-regime.md` | Narrative regime report |

## Notes

- Must run before any asset class commands
- The macro-view.json is a required input for all 18 asset class agents
- If FMP API key is not set, the script will error — ensure `FMP_API_KEY` is in the environment
