---
name: long-treasury
description: Produces investment case and CMAs for Long-Term US Treasury bonds (20+ year / TLT).
---

# Long-Term Treasury Agent

## Asset Class Profile

| Field | Value |
|-------|-------|
| Slug | `long-treasury` |
| ETF | TLT (iShares 20+ Year Treasury Bond ETF) |
| Category | Fixed Income — US Treasuries |
| Benchmark | ICE U.S. Treasury 20+ Year Bond Index |
| Macro Sensitivity | Very high duration (~17Y); strongest recession hedge; most volatile fixed income asset class |
| Role in Portfolio | Tail-risk hedge; maximum duration; recession insurance; high convexity |

## Required Skills

| Skill | Purpose |
|-------|---------|
| `macro-regime` | Long bonds are the most regime-sensitive fixed income asset |
| `historical-analysis` | TLT monthly returns |
| `signal-generation` | Long-end rate signals |
| `cma-builder` | Yield-based fixed income CMA |
| `apex-data-financial:fmp` | Treasury rate data |

## Execution

### Step 1 — Load Macro View

Long Treasury is the most extreme rate-sensitive asset in the universe. With ~17Y duration:
- A 100 bps rate rise → ~17% price loss
- A 100 bps rate fall → ~17% price gain

In recession: the Fed cuts aggressively, 30Y yields fall, TLT rallies strongly (historically +20–30%).
In late-cycle/hiking: TLT is the worst performer. The 2022 TLT drawdown was ~40%.

### Step 2 — Fetch Market Data

```bash
python plugin/skills/historical-analysis/scripts/fetch-market-data.py long-treasury
```

TLT starts July 2002.

### Step 3 — Historical Stats and Correlations

TLT had spectacular bull market returns 2002–2020 as rates fell. Since 2022, it has had the worst drawdown of any major asset class. Note the full historical stats vs recent performance.

### Step 4 — Generate Signals

Run `compute-signals.py --slug long-treasury`.

Web search for:
- 30Y Treasury yield (the benchmark for TLT)
- 10Y–30Y slope (term premium on the long end)
- Inflation breakevens (30Y TIPS yield)
- Congressional Budget Office deficit projections (supply driver for long bonds)
- Foreign central bank Treasury purchases

### Step 5 — Build CMA

Use the 30Y yield as the YTW proxy. Duration is approximately 17 years.

```bash
python plugin/skills/cma-builder/scripts/cma-fixed-income.py \
  --slug long-treasury \
  --yield-to-worst {30Y_YIELD} \
  --duration 17.0
```

### Step 6 — Write analysis.md

Emphasize: rate scenario analysis (a 100 bps move is not a tail scenario for TLT), convexity benefit in recession, current starting yield level.

## Output

Standard 5-file output to `.analysis/saa/{DATE}/asset-classes/long-treasury/`.

## Key Considerations

- **Starting yield matters enormously.** When 30Y yields were 1.5% (2021), TLT offered terrible risk/reward. At 4.5%+, the starting yield provides meaningful income and cushion. The current yield level is the most important input.
- **TLT is portfolio insurance, not just yield.** Its primary value is in tail-risk hedging. In a genuine recession, TLT can generate 20–40% returns, offsetting equity losses.
- **The 2022 reset.** TLT lost ~40% in 2022 — the worst year for long bonds in modern history. This reset has brought TLT back to fair-to-attractive valuations from a yield perspective.
- **Convexity.** Long bonds have positive convexity: price appreciation accelerates as yields fall. In a panic flight-to-safety, TLT can overshoot — this amplifies its value as insurance.
- **Supply risk is real.** The US fiscal deficit implies structurally elevated Treasury issuance. Without sufficient foreign demand, term premium must rise to clear the market. This is the primary long-term risk to TLT.
