---
name: reits
description: Produces investment case and CMAs for Real Estate Investment Trusts (VNQ).
---

# REITs Agent

## Asset Class Profile

| Field | Value |
|-------|-------|
| Slug | `reits` |
| ETF | VNQ (Vanguard Real Estate ETF) |
| Category | Real Assets — REITs |
| Benchmark | MSCI US Investable Market Real Estate 25/50 Index |
| Macro Sensitivity | High rate sensitivity (cap rate compression/expansion); inflation partially beneficial (rental growth); income yield focused |
| Role in Portfolio | Real estate exposure without direct ownership; income + real asset inflation hedge |

## Required Skills

| Skill | Purpose |
|-------|---------|
| `macro-regime` | Rate environment dominates REIT pricing |
| `historical-analysis` | VNQ monthly returns |
| `signal-generation` | Rate and NOI signals |
| `cma-builder` | Cap-rate-based CMA |
| `apex-data-financial:fmp` | Price data |

## Execution

### Step 1 — Load Macro View

REITs are heavily influenced by:
- 10Y Treasury yield (cap rate spread compression/expansion)
- Inflation (rental income tends to grow with inflation — positive)
- Credit conditions (REIT refinancing risk when credit is tight)
- Property cycle (supply/demand by sector: office, industrial, residential, data center)

A rising rate environment (without strong economic growth) is the worst case for REITs.

### Step 2 — Fetch Market Data

```bash
python plugin/skills/historical-analysis/scripts/fetch-market-data.py reits
```

VNQ starts September 2004.

### Step 3 — Historical Stats and Correlations

REITs have high correlation with equities (~0.70) and are negatively correlated with Treasury bonds. The 2022 rate shock hit REITs very hard.

### Step 4 — Generate Signals

Run `compute-signals.py --slug reits`.

Web search for:
- NAREIT cap rate data (current average cap rate by property type)
- VNQ dividend yield (current)
- REIT price-to-NAV discount/premium (are REITs trading cheap or rich to underlying property values?)
- REIT NOI growth consensus (search: "REIT same-store NOI growth 2025")
- Office REIT occupancy (structural headwind from remote work)
- Data center and industrial REIT demand (structural tailwinds)

### Step 5 — Build CMA

```bash
python plugin/skills/cma-builder/scripts/cma-real-assets.py \
  --slug reits \
  --cap-rate {NAREIT_CAP_RATE} \
  --noi-growth {CONSENSUS_NOI_GROWTH}
```

### Step 6 — Write analysis.md

Focus on: cap rate vs Treasury spread, property sector mix (diversified vs office drag), dividend yield, inflation linkage.

## Output

Standard 5-file output to `.analysis/saa/{DATE}/asset-classes/reits/`.

## Key Considerations

- **Cap rate vs Treasury spread is the valuation anchor.** When cap rates exceed 10Y yields by 200+ bps, REITs are attractively valued. When the spread compresses below 100 bps, REITs are expensive (2021 environment).
- **Structural winner/losers.** Office REITs face permanent demand destruction from remote work. Industrial, data center, and residential are structural growth stories. VNQ's mix matters — check the current sector weights.
- **Price/NAV discount.** When VNQ trades below its underlying property NAV, it's buying real estate at a discount. This is a mean-reverting signal.
- **Inflation hedge is real but imperfect.** Rental escalation clauses provide inflation protection, but the cap rate expansion from higher rates offsets this in the short term. Over 3–5 years, rental growth compounds and the inflation hedge kicks in.
- **Dividend yield is meaningful.** VNQ yields ~4–5% — this income component is a significant part of the total return building block.
