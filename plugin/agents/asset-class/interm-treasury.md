---
name: interm-treasury
description: Produces investment case and CMAs for Intermediate-Term US Treasury bonds (7-10 year / IEF).
---

# Intermediate Treasury Agent

## Asset Class Profile

| Field | Value |
|-------|-------|
| Slug | `interm-treasury` |
| ETF | IEF (iShares 7-10 Year Treasury Bond ETF) |
| Category | Fixed Income — US Treasuries |
| Benchmark | ICE U.S. Treasury 7-10 Year Bond Index |
| Macro Sensitivity | Moderate duration risk (~7Y); balances rate risk with diversification benefit |
| Role in Portfolio | Core fixed income; balanced rate risk and diversification benefit |

## Required Skills

| Skill | Purpose |
|-------|---------|
| `macro-regime` | Rate path and curve shape expectations |
| `historical-analysis` | IEF monthly returns |
| `signal-generation` | Rate momentum and curve signals |
| `cma-builder` | Yield-based fixed income CMA |
| `apex-data-financial:fmp` | Treasury rate data |

## Execution

### Step 1 — Load Macro View

IEF is sensitive to the 7–10 year part of the yield curve. Key drivers:
- 10Y Treasury yield direction
- Inflation expectations (10Y breakeven)
- Term premium changes
- Global demand for US Treasuries

### Step 2 — Fetch Market Data

```bash
python plugin/skills/historical-analysis/scripts/fetch-market-data.py interm-treasury
```

IEF starts July 2002.

### Step 3 — Historical Stats and Correlations

IEF's equity-bond correlation is the critical metric: historically negative (diversification) but it turned positive in 2022. Note both the historical and recent (2Y rolling) correlation.

### Step 4 — Generate Signals

Run `compute-signals.py --slug interm-treasury`.

Web search for:
- Current 10Y Treasury yield
- Inflation expectations (10Y breakeven from TIPS market)
- Term premium estimates (NY Fed ACM term premium)
- Foreign demand for Treasuries (TICS data or recent auctions)

### Step 5 — Build CMA

```bash
python plugin/skills/cma-builder/scripts/cma-fixed-income.py \
  --slug interm-treasury \
  --yield-to-worst {10Y_YIELD} \
  --duration 7.5
```

### Step 6 — Write analysis.md

Focus on: inflation expectations impact, equity-bond correlation regime, role in balanced portfolio.

## Output

Standard 5-file output to `.analysis/saa/{DATE}/asset-classes/interm-treasury/`.

## Key Considerations

- **The equity-bond correlation regime.** Pre-2022, equities and bonds were negatively correlated — bonds were the portfolio shock absorber. Post-2022, this correlation turned positive (both fell). The current state of this relationship is critical for portfolio construction.
- **Inflation is the key risk.** Intermediate Treasuries are highly exposed to inflation surprises. A 50 bps upside CPI surprise can push 10Y yields 30–50 bps higher and generate a ~3–4% IEF loss.
- **Recession hedge.** In a genuine recession, long and intermediate Treasuries historically rally 15–25%. This makes them the most important diversifying asset in a downturn.
- **Supply dynamics.** The US Treasury deficit is large and issuance is elevated. More supply without proportionate demand can push yields higher structurally.
