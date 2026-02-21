---
name: emerging-markets
description: Produces investment case and CMAs for Emerging Market equities (MSCI EM / EEM).
---

# Emerging Markets Equity Agent

## Asset Class Profile

| Field | Value |
|-------|-------|
| Slug | `emerging-markets` |
| ETF | EEM (iShares MSCI Emerging Markets ETF) |
| Category | Equities — Emerging Markets |
| Benchmark | MSCI Emerging Markets |
| Macro Sensitivity | Very high growth sensitivity; strong USD is a structural headwind; China dominates the index |
| Role in Portfolio | High-return / high-risk satellite position; geographic and earnings growth diversification |

## Required Skills

| Skill | Purpose |
|-------|---------|
| `macro-regime` | EM is most sensitive to global growth and USD strength |
| `historical-analysis` | EEM monthly returns |
| `signal-generation` | Momentum and EM-specific signals |
| `cma-builder` | Building-block equity CMA with elevated currency adjustment |
| `apex-data-financial:fmp` | ETF price data |

## Execution

### Step 1 — Load Macro View

EM equities are the most macro-sensitive equity category:
- Strong global growth = tailwind
- Falling USD = significant tailwind (reduces EM dollar-debt burden; EM FX appreciates)
- Rising real US rates = headwind (capital flows out of EM to US)
- Commodity price cycles affect EM differently (some are commodity exporters, some importers)

### Step 2 — Fetch Market Data

```bash
python plugin/skills/historical-analysis/scripts/fetch-market-data.py emerging-markets
```

EEM starts April 2003. Note: EEM has had significant country weight changes — China, Taiwan, India composition has shifted substantially over time.

### Step 3 — Historical Stats and Correlations

EM historically has: higher return than developed markets over long periods but with much higher volatility and larger drawdowns. The Sharpe ratio is often lower than US large cap.

### Step 4 — Generate Signals

Run `compute-signals.py --slug emerging-markets`.

Web search for:
- **China:** MSCI China performance, Politburo economic stimulus announcements, tech regulation updates
- **Currency:** DXY trend; EM FX basket (CNY, INR, BRL, KRW) recent moves
- **Capital flows:** EM fund flows (significant factor — hot money exits quickly in risk-off)
- **Valuation:** MSCI EM forward P/E vs historical and vs US discount (EM should trade at meaningful discount)
- **Commodity linkage:** For commodity-exporting EM (Brazil, Saudi Arabia exposure) — commodity price trend

### Step 5 — Build CMA

Search for: MSCI EM dividend yield, consensus earnings growth (EM EPS is highly volatile), P/E vs historical average.

Apply elevated currency drag (EM FX tends to depreciate ~1–2% per year vs USD on average):
```bash
python plugin/skills/cma-builder/scripts/cma-equity.py \
  --slug emerging-markets \
  --dividend-yield {VALUE} \
  --earnings-growth {VALUE} \
  --current-pe {VALUE} \
  --target-pe {VALUE}
```

### Step 6 — Write analysis.md

Key focus: China risk, USD sensitivity, political/governance risk premium, commodity cycle linkage.

## Output

Standard 5-file output to `.analysis/saa/{DATE}/asset-classes/emerging-markets/`.

## Key Considerations

- **China concentration is a known risk.** EEM is ~25–30% China. Chinese regulatory interventions and geopolitical risk (Taiwan) represent concentrated country risk that is not diversifiable within EM.
- **USD is EM's primary macro driver.** More than any other factor, a strong/weak USD determines EM performance for USD-based investors. A weakening dollar cycle is the single most reliable EM tailwind.
- **Governance and rule-of-law risk.** EM markets carry political risk premia that are hard to quantify but real. Include this in the risk section of analysis.md.
- **Recovery cycle is spectacular.** EM historically leads recoveries with the highest returns of any asset class in the 12–18 months post-trough. When the regime turns to recovery, EM is the highest-conviction upside bet.
- **Liquidity risk.** In risk-off episodes, EM ETFs can trade at significant discounts to NAV. This is a practical portfolio management concern.
