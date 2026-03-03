---
description: "Compute covariance matrix for all 18 asset classes from cached monthly return data. Produces four estimators: Ledoit-Wolf (primary), EWMA, crisis-regime, and normal-regime."
argument-hint: "[--date YYYYMMDD]"
---

# /apex-analysis-assetclass:covariance

Computes the full 18×18 covariance matrix from cached monthly return data. This is the final step of the asset class analysis pipeline — all 18 asset class agents should have run first.

## Usage

```
/apex-analysis-assetclass:covariance
/apex-analysis-assetclass:covariance --date 20260219
```

## Steps

### Step 1 — Parse Arguments

Parse optional `--date YYYYMMDD`. Default: today.

Set `SAA_DATE={DATE}`.

### Step 2 — Verify Data Availability

Check that monthly return files exist for all 18 slugs:
```
.db/data/saa/{DATE}/prices/{slug}-monthly.json
```

Report how many are present. If fewer than 16 are present, print a warning and ask the user to confirm before continuing. If fewer than 10 are present, halt with an error.

If any are missing, print:
```
Missing price data for: {list of missing slugs}
Run: /apex-analysis-assetclass:asset-class {missing slugs}
or: python plugin/skills/historical-analysis/scripts/fetch-market-data.py
```

### Step 3 — Invoke Covariance Analyst Agent

Invoke the `covariance-analyst` agent from `plugin/agents/covariance-analyst.md`.

The agent will:
1. Run `compute-covariance.py`
2. Review validation results
3. Inspect key correlations
4. Expand the covariance report with qualitative observations

### Step 4 — Print Summary

Read `.db/analysis/assetclass/{DATE}/covariance/output/covariance-summary.json` and print:

```
COVARIANCE MATRIX — {DATE}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Period:       {START} → {END} ({N} months)
Slugs:        {N} asset classes
LW shrinkage: {shrinkage:.3f}
Crisis months:{N} ({PCT:.0%} of total)
Validation:   {PASS / N WARNINGS}

Key correlations (Ledoit-Wolf):
  US Large Cap — Long Treasury: {corr:.2f}
  US Large Cap — Gold:          {corr:.2f}
  US Large Cap — Commodities:   {corr:.2f}

Output: .db/analysis/assetclass/{DATE}/covariance/
```

## Output Files

All files written to `.db/analysis/assetclass/{DATE}/covariance/output/`:

| File | Description |
|------|-------------|
| `covariance-ledoit-wolf.json` | Primary 18×18 covariance matrix (annualized) |
| `covariance-ewma.json` | EWMA covariance (λ=0.97, recent-heavy) |
| `covariance-crisis.json` | Crisis-regime conditional covariance |
| `covariance-normal.json` | Normal-regime conditional covariance |
| `correlation-matrix.json` | Correlation matrix derived from LW |
| `covariance-summary.json` | Summary metadata and validation results |
| `covariance-report.md` | Narrative covariance analysis |

## Notes

- `covariance-ledoit-wolf.json` is the primary input for the pm-saa plugin's MVO
- The common analysis period is determined by the overlap of all available monthly return series (~2010 onward for the full 18-slug set)
- Crisis threshold defaults to –3% monthly SPY return; override with `CRISIS_THRESHOLD` env var
- EWMA lambda defaults to 0.97; this is standard RiskMetrics for monthly data
