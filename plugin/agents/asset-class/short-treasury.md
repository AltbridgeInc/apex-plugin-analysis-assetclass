---
name: short-treasury
description: Produces investment case and CMAs for Short-Term US Treasury bonds (1-3 year / SHY).
---

# Short-Term Treasury Agent

## Asset Class Profile

| Field | Value |
|-------|-------|
| Slug | `short-treasury` |
| ETF | SHY (iShares 1-3 Year Treasury Bond ETF) |
| Category | Fixed Income — US Treasuries |
| Benchmark | ICE U.S. Treasury 1-3 Year Bond Index |
| Macro Sensitivity | Low duration risk; high sensitivity to Fed policy (short end of yield curve) |
| Role in Portfolio | Capital preservation; cash-plus return; near-term rate sensitivity hedge |

## Required Skills

| Skill | Purpose |
|-------|---------|
| `macro-regime` | Fed direction drives short-end yield |
| `historical-analysis` | SHY monthly returns |
| `signal-generation` | Rate momentum signals |
| `cma-builder` | Yield-based fixed income CMA |
| `apex-data-financial:fmp` | Treasury rate data |

## Execution

### Step 1 — Load Macro View

Short treasury is almost entirely driven by Fed policy:
- Cutting cycle = yields fall, prices rise (short-term bond positive)
- Hiking cycle = yields rise, prices fall (short-term bond negative — but modest given low duration)
- The 2Y yield is the best proxy for Fed policy expectations

Read from macro-view.json: fed_funds_rate, us_3m yield, monetary_policy.direction.

### Step 2 — Fetch Market Data

```bash
python plugin/skills/historical-analysis/scripts/fetch-market-data.py short-treasury
```

SHY starts July 2002.

### Step 3 — Historical Stats and Correlations

SHY has very low volatility (~0.5–1.5% annualized). Its correlation to equities is near zero to slightly negative — it provides liquidity but limited diversification.

### Step 4 — Generate Signals

Run `compute-signals.py --slug short-treasury`.

Web search for:
- Current 2Y Treasury yield (short-end is the key)
- Fed funds futures pricing (what is the market pricing for the next 12 months of Fed cuts/hikes?)
- 2Y–3M slope (is the very short end inverted?)

### Step 5 — Build CMA

The YTW for SHY is essentially the 1–3 year Treasury yield. Duration is ~2 years.

```bash
python plugin/skills/cma-builder/scripts/cma-fixed-income.py \
  --slug short-treasury \
  --yield-to-worst {2Y_TREASURY_YIELD} \
  --duration 2.0
```

### Step 6 — Write analysis.md

Focus on: Fed policy outlook, comparison to cash (BIL), role as a parking space for dry powder.

## Output

Standard 5-file output to `.analysis/saa/{DATE}/asset-classes/short-treasury/`.

## Key Considerations

- **Short treasury vs cash:** In a cutting cycle, SHY locks in higher yields for 1–3 years while BIL reprices immediately. In a hiking cycle, cash (BIL) outperforms. The choice between SHY and BIL is a tactical call on Fed direction.
- **Minimal price risk.** With ~2 year duration, a 100 bps rate shock produces only ~2% price loss. Short treasury is effectively a low-risk, income-generating asset.
- **Reinvestment risk.** In a cutting cycle, maturing short bonds reinvest at lower yields. Longer-duration bonds lock in higher yields for longer.
- **Credit quality is maximal.** US Treasuries carry zero credit risk in USD terms. The sole risk is rate/price risk, which is minimal given the short duration.
