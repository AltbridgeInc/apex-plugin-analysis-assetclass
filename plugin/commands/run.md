---
description: "Run the full asset class analysis pipeline: macro regime → all 18 asset classes → covariance matrix. Produces a complete SAA data package for the pm-saa plugin."
argument-hint: "[--date YYYYMMDD]"
---

# /apex-analysis-assetclass:run

Orchestrates the full Strategic Asset Allocation analysis pipeline end-to-end:

1. **Macro** — classify the macro regime
2. **Market data** — fetch price history for all 18 ETFs from FMP
3. **Asset classes** — analyze each of the 18 asset classes
4. **Covariance** — compute the covariance matrix

## Usage

```
/apex-analysis-assetclass:run
/apex-analysis-assetclass:run --date 20260219
```

## Steps

### Step 1 — Parse Arguments

Parse optional `--date YYYYMMDD`. Default: today's date.

Print:
```
Starting full SAA pipeline for date: {DATE}
```

### Step 2 — Run Macro Analysis

Execute `/apex-analysis-assetclass:macro --date {DATE}`.

Wait for completion. If this step fails, halt the pipeline and display the error.

Print confirmation:
```
[1/20] Macro regime classified: {REGIME} ({CONFIDENCE})
```

### Step 3 — Fetch All Market Data

Run `fetch-market-data.py` for all 18 slugs in a single call:

```bash
SAA_DATE={DATE} python plugin/skills/historical-analysis/scripts/fetch-market-data.py
```

This will skip slugs already cached. Print progress as each ticker is fetched.

```
[2/20] Market data fetched for 18 ETFs
```

### Step 4 — Run All 18 Asset Class Agents

Run each asset class agent sequentially. The order is:

**Equities (6):**
- us-large-cap
- us-small-cap
- us-value
- us-growth
- intl-developed
- emerging-markets

**Fixed Income (8):**
- short-treasury
- interm-treasury
- long-treasury
- ig-corps
- hy-corps
- intl-sovereign-bonds
- intl-corps
- usd-em-debt

**Real Assets (3):**
- reits
- gold
- commodities

**Cash (1):**
- cash

For each asset class, invoke `/apex-analysis-assetclass:asset-class {slug} --date {DATE}`.

Print progress:
```
[{N}/20] {slug} — Return: {er:.1%} | Vol: {vol:.1%} | Signal: {signal}
```

### Step 5 — Run Covariance Estimation

Execute `/apex-analysis-assetclass:covariance --date {DATE}`.

Print:
```
[20/20] Covariance matrix computed (LW shrinkage: {shrinkage:.3f})
```

### Step 6 — Print Pipeline Summary

Print the full pipeline summary:

```
SAA PIPELINE COMPLETE — {DATE}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

MACRO REGIME: {REGIME} ({CONFIDENCE})

CAPITAL MARKET ASSUMPTIONS (3-Year Nominal):
  Asset Class          Return   Vol    Sharpe  Signal
  ─────────────────────────────────────────────────────
  us-large-cap          8.5%   16.5%   0.33    positive
  us-small-cap          9.2%   21.2%   0.28    neutral
  us-value              7.8%   16.2%   0.29    positive
  us-growth             9.8%   18.5%   0.36    neutral
  intl-developed        7.2%   17.3%   0.24    neutral
  emerging-markets      9.5%   21.3%   0.29    positive
  short-treasury        4.2%    2.8%   0.57    neutral
  interm-treasury       4.0%    6.2%   0.24    neutral
  long-treasury         3.8%   14.1%   0.07    negative
  ig-corps              5.2%    7.4%   0.50    neutral
  hy-corps              6.8%    9.5%   0.51    positive
  intl-sovereign-bonds  3.5%    8.8%   0.11    neutral
  intl-corps            4.2%    7.1%   0.30    neutral
  usd-em-debt           6.2%    8.2%   0.52    neutral
  reits                 7.5%   18.8%   0.22    neutral
  gold                  6.0%   15.2%   0.23    positive
  commodities           5.5%   21.4%   0.12    neutral
  cash                  4.3%    0.2%      —    neutral

Output: .db/analysis/assetclass/{DATE}/

Next step: /pm-saa:optimize --date {DATE}
```

## Output Structure

```
.db/analysis/assetclass/{DATE}/
├── macro/
│   ├── macro-view.json
│   └── macro-regime.md
├── asset-classes/
│   ├── us-large-cap/
│   │   ├── historical-stats.json
│   │   ├── correlation-row.json
│   │   ├── signals.json
│   │   ├── cma.json
│   │   └── analysis.md
│   ├── ... (17 more)
└── covariance/
    ├── covariance-report.md
    └── output/
        ├── covariance-ledoit-wolf.json
        ├── covariance-ewma.json
        ├── covariance-crisis.json
        ├── covariance-normal.json
        ├── correlation-matrix.json
        └── covariance-summary.json
```

## Notes

- Total runtime: approximately 20–40 minutes (18 web searches + FMP API calls)
- FMP API calls are cached — re-running the same date will be faster on the second run
- To re-run a single asset class: `/apex-analysis-assetclass:asset-class {slug} --date {DATE}`
- To re-run just the macro step: `/apex-analysis-assetclass:macro --date {DATE}`
- Environment requirement: `FMP_API_KEY` must be set
