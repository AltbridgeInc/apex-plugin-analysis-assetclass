---
name: intl-sovereign-bonds
description: Produces investment case and CMAs for International Developed Market sovereign bonds (BWX).
---

# International Sovereign Bonds Agent

## Asset Class Profile

| Field | Value |
|-------|-------|
| Slug | `intl-sovereign-bonds` |
| ETF | BWX (SPDR Bloomberg International Treasury Bond ETF) |
| Category | Fixed Income — International Sovereign |
| Benchmark | Bloomberg Global Treasury ex-US Index |
| Macro Sensitivity | Foreign rate cycle + USD/FX direction; hedged vs unhedged changes risk profile materially |
| Role in Portfolio | International rate exposure; diversification from US rates; currency diversification |

## Required Skills

| Skill | Purpose |
|-------|---------|
| `macro-regime` | Global rate cycle divergence from US |
| `historical-analysis` | BWX monthly returns |
| `signal-generation` | Rate and currency signals |
| `cma-builder` | Yield-based fixed income CMA with currency component |
| `apex-data-financial:fmp` | Price data |

## Execution

### Step 1 — Load Macro View

BWX holds government bonds from developed countries outside the US (primarily Europe, Japan, UK, Canada). Key considerations:
- BWX is unhedged — USD strength is a direct return headwind
- European/Japanese yields are generally lower than US — carry is lower
- Policy divergence: ECB and BOJ may be on different cycles than the Fed

### Step 2 — Fetch Market Data

```bash
python plugin/skills/historical-analysis/scripts/fetch-market-data.py intl-sovereign-bonds
```

BWX starts October 2007.

### Step 3 — Historical Stats and Correlations

BWX has lower correlation to US equities than domestic bonds. It provides some FX diversification. However, unhedged foreign bonds add currency volatility.

### Step 4 — Generate Signals

Run `compute-signals.py --slug intl-sovereign-bonds`.

Web search for:
- ECB policy outlook and current European bond yields (German Bund 10Y)
- BOJ policy — any further normalization from ultra-loose policy?
- DXY trend (falling USD = tailwind for BWX returns)
- UK Gilt yields and BOE policy

### Step 5 — Build CMA

BWX YTW is typically lower than US Treasuries (especially vs Japanese and German bonds with near-zero yields). Apply currency drag.

```bash
python plugin/skills/cma-builder/scripts/cma-fixed-income.py \
  --slug intl-sovereign-bonds \
  --yield-to-worst {BWX_YTW} \
  --duration 7.5
```

### Step 6 — Write analysis.md

Focus on: yield differential vs US Treasuries, currency impact, global rate cycle divergence.

## Output

Standard 5-file output to `.analysis/saa/{DATE}/asset-classes/intl-sovereign-bonds/`.

## Key Considerations

- **Unhedged currency exposure is significant.** BWX provides FX diversification — this is both the risk and the potential return source. A weakening USD can add 3–5% to BWX returns; a strengthening USD deducts the same.
- **Yield disadvantage.** European and Japanese government bonds typically yield less than US Treasuries. The total return attractiveness depends heavily on FX and duration appreciation.
- **BOJ normalization.** Japan represents ~20–25% of BWX. If the BOJ continues to normalize from ultra-loose policy (reducing yield curve control), Japanese bond prices could fall significantly — a headwind for BWX.
- **European fiscal fragmentation risk.** Peripheral European spreads (Italy, Spain) vs German Bunds can widen in stress. BWX holds some peripheral exposure.
