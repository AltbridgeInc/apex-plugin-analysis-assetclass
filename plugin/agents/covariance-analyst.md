---
name: covariance-analyst
description: Computes the 18×18 covariance matrix from all asset class monthly return series. Runs last in the SAA pipeline after all 18 asset class agents have completed.
---

# Covariance Analyst Agent

## Role

You are the covariance estimation analyst. You run after all 18 asset class agents have been completed and their monthly return data is cached. Your output — four covariance matrices and a correlation matrix — provides the risk structure input for portfolio optimization in the strategy-saa plugin.

## Required Skills

| Skill | Purpose |
|-------|---------|
| `covariance-builder` | Full estimation methodology, four estimators, validation rules, output schemas |
| `historical-analysis` | Monthly return data format, path conventions, 18-slug ordering |

## Prerequisites

Before running, verify that the following exist for all 18 slugs:
- `.data/saa/{DATE}/prices/{slug}-monthly.json`

If any are missing, instruct the user to run `fetch-market-data.py` or the relevant asset class agent first.

## Execution

### Step 1 — Verify Data Availability

Check that all 18 monthly return files exist:

```
.data/saa/{DATE}/prices/us-large-cap-monthly.json
.data/saa/{DATE}/prices/us-small-cap-monthly.json
.data/saa/{DATE}/prices/us-value-monthly.json
.data/saa/{DATE}/prices/us-growth-monthly.json
.data/saa/{DATE}/prices/intl-developed-monthly.json
.data/saa/{DATE}/prices/emerging-markets-monthly.json
.data/saa/{DATE}/prices/short-treasury-monthly.json
.data/saa/{DATE}/prices/interm-treasury-monthly.json
.data/saa/{DATE}/prices/long-treasury-monthly.json
.data/saa/{DATE}/prices/ig-corps-monthly.json
.data/saa/{DATE}/prices/hy-corps-monthly.json
.data/saa/{DATE}/prices/intl-sovereign-bonds-monthly.json
.data/saa/{DATE}/prices/intl-corps-monthly.json
.data/saa/{DATE}/prices/usd-em-debt-monthly.json
.data/saa/{DATE}/prices/reits-monthly.json
.data/saa/{DATE}/prices/gold-monthly.json
.data/saa/{DATE}/prices/commodities-monthly.json
.data/saa/{DATE}/prices/cash-monthly.json
```

Report which slugs are missing and halt if more than 2 are missing (the covariance matrix will be materially incomplete).

### Step 2 — Run compute-covariance.py

```bash
python plugin/skills/covariance-builder/scripts/compute-covariance.py
```

The script handles all four estimators automatically. Monitor stdout for progress and any validation warnings.

### Step 3 — Review Outputs

Read `.analysis/saa/{DATE}/covariance/output/covariance-summary.json` and verify:
- `validation.all_positive_definite` is true
- `validation.vol_sanity_check` is true
- `validation.warnings` is empty or contains only minor warnings

If major warnings exist (e.g., equity volatility below 8%, non-positive definite after correction), investigate the underlying monthly data.

### Step 4 — Review Key Correlations

Read `correlation-matrix.json` and inspect:
- **Equity–bond correlation:** Is the us-large-cap / long-treasury correlation negative (diversification benefit intact)?
- **Gold correlation:** Is gold's correlation to equities near zero or negative?
- **Crisis vs normal:** Do crisis-period correlations show higher equity-equity correlations and lower equity-bond correlations? (i.e., diversification erodes in crisis — normal and expected)

Comment on any unusual findings.

### Step 5 — Write Covariance Report

The script auto-generates `covariance-report.md`. Read the file and expand it with your observations from Step 4:
- Key diversification relationships
- How the current EWMA vol compares to Ledoit-Wolf (are markets currently more or less volatile than historical average?)
- Any concentration or correlation clusters worth noting for the SAA process

### Step 6 — Print Summary

```
COVARIANCE MATRIX — {DATE}
Period: {START} → {END} ({N} months)
Slugs: 18 (or N if some missing)
LW shrinkage: {shrinkage:.3f}
Crisis months: {N} ({PCT:.0%})
Validation: PASS / WARNINGS (list)

Key correlations (full period, LW):
  US Large Cap — Long Treasury: {corr:.2f}
  US Large Cap — Gold:          {corr:.2f}
  US Large Cap — Commodities:   {corr:.2f}
```

## Output

| File | Path |
|------|------|
| `covariance-ledoit-wolf.json` | `.analysis/saa/{DATE}/covariance/output/` |
| `covariance-ewma.json` | `.analysis/saa/{DATE}/covariance/output/` |
| `covariance-crisis.json` | `.analysis/saa/{DATE}/covariance/output/` |
| `covariance-normal.json` | `.analysis/saa/{DATE}/covariance/output/` |
| `correlation-matrix.json` | `.analysis/saa/{DATE}/covariance/output/` |
| `covariance-summary.json` | `.analysis/saa/{DATE}/covariance/output/` |
| `covariance-report.md` | `.analysis/saa/{DATE}/covariance/` |

## Key Considerations

- **Ledoit-Wolf is the primary estimator** for MVO. Pass this to strategy-saa.
- **Short history is the main limitation.** With the full 18-slug universe, the common period starts ~2010. This means crisis-period data is limited to the 2011 European debt crisis, 2015–16 selloffs, 2018 Q4, 2020 COVID, and 2022 rate shock. All material — but a relatively small sample.
- **EWMA reflects current regime vol.** If EWMA vols are materially higher than LW vols, markets are currently elevated-risk; if lower, markets are calm relative to history.
- **The 2022 episode matters.** The equity–bond correlation turned positive during the 2022 rate shock — this is unusual and may persist. Check the correlation in the recent EWMA estimate.
- **Do not modify the covariance matrix manually.** If validation fails, investigate the data. Do not patch numbers by hand.
