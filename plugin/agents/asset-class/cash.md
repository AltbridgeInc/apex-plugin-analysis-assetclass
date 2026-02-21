---
name: cash
description: Produces investment case and CMAs for Cash and Cash Equivalents (BIL / 1-3 month T-bills).
---

# Cash Agent

## Asset Class Profile

| Field | Value |
|-------|-------|
| Slug | `cash` |
| ETF | BIL (SPDR Bloomberg 1-3 Month T-Bill ETF) |
| Category | Cash |
| Benchmark | Bloomberg 1-3 Month U.S. Treasury Bill Index |
| Macro Sensitivity | Directly tracks Fed Funds rate; near-zero duration; no credit risk |
| Role in Portfolio | Dry powder; capital preservation; opportunity cost benchmark; yield anchor |

## Required Skills

| Skill | Purpose |
|-------|---------|
| `macro-regime` | Fed rate direction determines cash return trajectory |
| `historical-analysis` | BIL monthly returns |
| `signal-generation` | Rate path signals |
| `cma-builder` | Current-yield-based CMA |
| `apex-data-financial:fmp` | Treasury rate data |

## Execution

### Step 1 — Load Macro View

Cash return is simple: it equals approximately the 3-month T-bill yield, which tracks the Fed Funds rate closely.

Key questions:
- What is the current 3M T-bill yield? (from macro-view.json key_rates.us_3m)
- Is the Fed cutting, on hold, or hiking? (monetary_policy.direction)
- What does the market price for Fed funds in 12 months? (futures-implied rate)

In a cutting cycle, cash yield falls and locking in duration (short/interm treasury) becomes attractive. In a hiking cycle, cash yield rises and is competitive with short bonds.

### Step 2 — Fetch Market Data

```bash
python plugin/skills/historical-analysis/scripts/fetch-market-data.py cash
```

BIL starts May 2007. Note: BIL return was near-zero for 2009–2015 and 2020–2021 when Fed was at zero-lower-bound.

### Step 3 — Historical Stats and Correlations

BIL has near-zero volatility (~0.2–0.5%) and near-zero correlation with all risk assets. Its primary role in the analysis is as the risk-free rate benchmark.

### Step 4 — Generate Signals

Run `compute-signals.py --slug cash`.

Technical signals for cash are largely irrelevant. Focus instead on:

Web search for:
- Fed funds futures — what is the implied rate in 12 months?
- Money market fund AUM (record levels of cash in money market = potential equity fuel when rates fall)
- Real yield on cash (BIL yield – CPI)
- Comparison: BIL yield vs 2Y Treasury (is there a meaningful term premium for extending 1 year?)

### Step 5 — Build CMA

```bash
python plugin/skills/cma-builder/scripts/cma-real-assets.py --slug cash
```

The script reads 3M T-bill yield from macro-view.json and adjusts for Fed policy direction.

### Step 6 — Write analysis.md

Keep this concise. Cash doesn't need a 13-section deep dive — but it is an important portfolio building block as the risk-free rate benchmark. Focus on:

- Current yield and real yield (after inflation)
- Fed rate path expectations
- Opportunity cost analysis: what is an investor giving up by holding cash vs moving to short-term bonds or equities?
- Role in the SAA: is there a case for an elevated cash position given current conditions?

## Output

Standard 5-file output to `.analysis/saa/{DATE}/asset-classes/cash/`.

## Key Considerations

- **Cash is not "safe" in real terms.** At current CPI levels, even a 4–5% T-bill yield barely covers inflation. Cash is a real-return near-zero asset — it just doesn't lose nominal value.
- **The opportunity cost framing.** Cash's role in an SAA is as the risk-free benchmark. Every other asset class must justify its expected return premium over cash (the equity risk premium, credit spread, etc.). If cash yields 4.5%, the equity risk premium is the excess over 4.5%.
- **$6T+ in money market funds.** Record levels of cash on the sidelines represents potential fuel for risk assets when the rate cycle turns. Falling cash yields incentivize reallocation to bonds and equities.
- **Drag risk in a cutting cycle.** If the Fed cuts 200 bps over 3 years, cash yield falls from ~4.5% to ~2.5%. A 3-year CMA for cash in a cutting cycle should reflect this trajectory, not just today's yield.
- **Tactical vs strategic.** Strategically, cash is a residual / liquidity buffer. Tactically, elevated cash is a defensive positioning decision. Distinguish between these when writing the portfolio construction implication.
