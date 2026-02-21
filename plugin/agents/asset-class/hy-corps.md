---
name: hy-corps
description: Produces investment case and CMAs for High Yield Corporate bonds (HYG).
---

# High Yield Corporates Agent

## Asset Class Profile

| Field | Value |
|-------|-------|
| Slug | `hy-corps` |
| ETF | HYG (iShares iBoxx $ High Yield Corporate Bond ETF) |
| Category | Fixed Income — HY Credit |
| Benchmark | Markit iBoxx USD Liquid High Yield Index |
| Macro Sensitivity | High equity-like sensitivity; spread driven; short duration (~4Y); recession risk severe |
| Role in Portfolio | Income maximizer; equity substitute with fixed income seniority; high carry |

## Required Skills

| Skill | Purpose |
|-------|---------|
| `macro-regime` | HY is the most credit-cycle sensitive fixed income asset |
| `historical-analysis` | HYG monthly returns |
| `signal-generation` | Spread signals and equity correlation signals |
| `cma-builder` | Yield-based fixed income CMA |
| `apex-data-financial:fmp` | Price data |

## Execution

### Step 1 — Load Macro View

HY credit is almost equity-like in its regime sensitivity:
- Expansion: tightest spreads, strong total return
- Late-cycle: spread widening begins, be cautious
- Recession: spreads blow out 400–800 bps, significant capital loss
- Recovery: spreads compress dramatically from wide levels, huge total return

The HY spread from macro-view.json is the most important single reading.

### Step 2 — Fetch Market Data

```bash
python plugin/skills/historical-analysis/scripts/fetch-market-data.py hy-corps
```

HYG starts April 2007.

### Step 3 — Historical Stats and Correlations

HY has high correlation with equities (~0.65–0.75) and negative correlation with Treasuries. It's more similar to equity than to IG fixed income in risk/return profile.

### Step 4 — Generate Signals

Run `compute-signals.py --slug hy-corps`.

Web search for:
- Current HY OAS spread (ICE BofA or FRED HY OAS)
- HY OAS vs 5Y average (tight/wide)
- HY default rate (trailing 12M) and outlook
- Covenant quality and leverage levels in HY market
- Fallen angel risk (IG companies being downgraded to HY)

### Step 5 — Build CMA

HY YTW is typically 2–4% above IG. Duration is short (~4 years). The OAS is critical.

```bash
python plugin/skills/cma-builder/scripts/cma-fixed-income.py \
  --slug hy-corps \
  --yield-to-worst {HYG_YTW} \
  --duration 4.0 \
  --oas-spread {HY_OAS}
```

### Step 6 — Write analysis.md

Focus on: default cycle outlook, spread adequacy (is carry compensating for default risk?), equity vs HY choice.

## Output

Standard 5-file output to `.analysis/saa/{DATE}/asset-classes/hy-corps/`.

## Key Considerations

- **Default risk is the key variable.** HY default rates average ~3–4% per year but spike to 10–15% in recessions. Current spread levels relative to historical default rates determine whether HY is attractively priced.
- **Short duration = less rate risk.** Unlike IG or Treasuries, HY's short duration (~4Y) means rate rises are a smaller headwind. The bigger risk is spread widening from credit deterioration.
- **Correlation with equities.** HY often moves with equities in risk-off and risk-on periods. In a portfolio that already has significant equity exposure, HY adds less diversification than it appears.
- **The carry trap.** HY looks attractive when spreads are tight because of high yield. But tight spreads mean you're not being compensated for default risk. Evaluate spread-to-default-rate ratio, not absolute yield.
- **Recovery in HY is spectacular.** From the bottom of the 2008–09 credit crisis, HY returned +60% in 12 months. EM and HY are the highest-returning assets in early recovery.
