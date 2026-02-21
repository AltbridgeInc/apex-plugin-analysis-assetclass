---
name: intl-corps
description: Produces investment case and CMAs for International Investment Grade Corporate bonds (PICB).
---

# International Corporate Bonds Agent

## Asset Class Profile

| Field | Value |
|-------|-------|
| Slug | `intl-corps` |
| ETF | PICB (Invesco International Corporate Bond ETF) |
| Category | Fixed Income — International IG Credit |
| Benchmark | S&P International Corporate Bond Index |
| Macro Sensitivity | Foreign rate cycle + credit spread + USD/FX direction; similar to BWX but with credit spread |
| Role in Portfolio | International credit diversification; yield pickup over intl-sovereign; FX exposure |

## Required Skills

| Skill | Purpose |
|-------|---------|
| `macro-regime` | Global credit conditions and FX |
| `historical-analysis` | PICB monthly returns |
| `signal-generation` | Rate, spread, and FX signals |
| `cma-builder` | Yield-based fixed income CMA |
| `apex-data-financial:fmp` | Price data |

## Execution

### Step 1 — Load Macro View

PICB adds credit spread risk on top of intl-sovereign's rate and FX risk. In a global credit expansion, international IG corps benefit from both spread compression and FX tailwinds (if USD weakens).

### Step 2 — Fetch Market Data

```bash
python plugin/skills/historical-analysis/scripts/fetch-market-data.py intl-corps
```

PICB starts June 2010. Note the shorter history.

### Step 3 — Historical Stats and Correlations

PICB has modest liquidity — the ETF is smaller than LQD or BWX. Correlations are intermediate between intl-sovereign and IG corps.

### Step 4 — Generate Signals

Run `compute-signals.py --slug intl-corps`.

Web search for:
- European IG credit spread levels
- Global corporate credit conditions
- DXY trend (FX driver for unhedged international bonds)
- Major corporate issuance trends in European bond markets

### Step 5 — Build CMA

```bash
python plugin/skills/cma-builder/scripts/cma-fixed-income.py \
  --slug intl-corps \
  --yield-to-worst {PICB_YTW} \
  --duration 7.0
```

### Step 6 — Write analysis.md

Focus on: role as intl-sovereign + credit spread; FX exposure; comparison to domestic IG.

## Output

Standard 5-file output to `.analysis/saa/{DATE}/asset-classes/intl-corps/`.

## Key Considerations

- **PICB is a niche asset class.** It's the least liquid and least data-rich of the 18 asset classes. Historical data starts only 2010. Be conservative in interpretation.
- **Double diversification claim is limited.** The combination of FX + credit spread + rate risk sounds like diversification, but in stress periods all three factors can move against you simultaneously (risk-off sells everything).
- **Smaller allocation recommended.** Given the complexity and lower liquidity, this is typically a small satellite position (1–3%) in an SAA framework.
- **European corporate fundamentals matter.** European companies are more levered than US peers on average, and European banks are significant issuers. Bank regulatory risk is relevant.
