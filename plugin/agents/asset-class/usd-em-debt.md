---
name: usd-em-debt
description: Produces investment case and CMAs for USD-denominated Emerging Market sovereign/corporate debt (EMB).
---

# USD EM Debt Agent

## Asset Class Profile

| Field | Value |
|-------|-------|
| Slug | `usd-em-debt` |
| ETF | EMB (iShares JP Morgan USD Emerging Markets Bond ETF) |
| Category | Fixed Income — EM Credit |
| Benchmark | JP Morgan EMBI Global Core Index |
| Macro Sensitivity | EM sovereign credit risk; US rate risk (USD-denominated, ~7Y duration); no FX risk from EM currencies |
| Role in Portfolio | High-yield fixed income with EM credit premium; yield pickup with manageable FX structure |

## Required Skills

| Skill | Purpose |
|-------|---------|
| `macro-regime` | EM sovereign credit cycle; US rate level |
| `historical-analysis` | EMB monthly returns |
| `signal-generation` | EM spread and credit signals |
| `cma-builder` | Yield-based fixed income CMA |
| `apex-data-financial:fmp` | Price data |

## Execution

### Step 1 — Load Macro View

EMB is USD-denominated — there is no direct EM FX risk. But EM sovereign credit quality is the key variable:
- EM countries borrow in USD; when USD strengthens, their debt burden increases
- Rising US rates make EM debt less competitive vs US bonds (capital outflows from EM)
- The EM spread (macro-view.json key_rates.em_spread) is the key credit signal

### Step 2 — Fetch Market Data

```bash
python plugin/skills/historical-analysis/scripts/fetch-market-data.py usd-em-debt
```

EMB starts December 2007.

### Step 3 — Historical Stats and Correlations

EMB is intermediate between IG corps and HY corps in risk/return profile. Correlation with US equities is moderate (~0.45), providing some diversification.

### Step 4 — Generate Signals

Run `compute-signals.py --slug usd-em-debt`.

Web search for:
- JP Morgan EMBI spread (current EM sovereign spread)
- EM default outlook (which countries are at risk?)
- IMF/World Bank EM growth forecasts
- DXY trend (strong USD increases EM debt service burden)
- Net EM capital flows (inflows/outflows)

### Step 5 — Build CMA

EMB YTW is typically 150–300 bps above US Treasuries. Duration ~7 years.

```bash
python plugin/skills/cma-builder/scripts/cma-fixed-income.py \
  --slug usd-em-debt \
  --yield-to-worst {EMB_YTW} \
  --duration 7.0 \
  --oas-spread {EM_SPREAD}
```

### Step 6 — Write analysis.md

Focus on: EM sovereign credit quality, US rate sensitivity, differentiation from local-currency EM debt.

## Output

Standard 5-file output to `.analysis/saa/{DATE}/asset-classes/usd-em-debt/`.

## Key Considerations

- **USD-denominated removes local FX risk but adds USD strength risk indirectly.** EM countries with USD revenues (commodity exporters) handle strong USD better than import-dependent countries.
- **Country concentration matters.** The EMBI can be concentrated in a few large issuers (Mexico, Brazil, Indonesia, Saudi Arabia). Political changes in any major issuer can drive EMB significantly.
- **Contagion risk.** EM credit crises tend to spread. A default by one EM country can widen spreads across the entire universe as investors sell indiscriminately.
- **Better carry than IG, less volatile than local-currency EM.** EMB offers a solid carry pickup over IG corps with more stable returns than local-currency EM bond funds. It's a balanced EM fixed income exposure.
- **IMF support reduces tail risk.** Many EM sovereigns have IMF backstops or precautionary credit lines. This reduces the probability of outright default for investment-grade EM sovereigns.
