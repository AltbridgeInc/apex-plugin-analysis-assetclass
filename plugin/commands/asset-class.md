---
description: "Run asset class analysis for one or more specific asset classes. Fetches price data, computes historical stats, generates signals, builds CMAs, and writes analysis.md."
argument-hint: "SLUG [SLUG ...] [--date YYYYMMDD]"
---

# /apex-analysis-assetclass:asset-class

Runs the full analysis pipeline for one or more specified asset classes.

## Usage

```
/apex-analysis-assetclass:asset-class us-large-cap
/apex-analysis-assetclass:asset-class gold commodities reits
/apex-analysis-assetclass:asset-class us-large-cap --date 20260219
```

## Valid Slugs

**Equities:** `us-large-cap` `us-small-cap` `us-value` `us-growth` `intl-developed` `emerging-markets`

**Fixed Income:** `short-treasury` `interm-treasury` `long-treasury` `ig-corps` `hy-corps` `intl-sovereign-bonds` `intl-corps` `usd-em-debt`

**Real Assets:** `reits` `gold` `commodities`

**Cash:** `cash`

## Steps

### Step 1 — Parse Arguments

Parse the slug(s) from the argument. Parse optional `--date YYYYMMDD`. Validate that each slug is in the valid list above. If unknown slug, print error and list valid slugs.

Set `SAA_DATE={DATE}`.

### Step 2 — Check Prerequisites

Verify `.db/analysis/assetclass/{DATE}/macro/macro-view.json` exists.

If not, print:
```
ERROR: macro-view.json not found for {DATE}.
Run the macro command first: /apex-analysis-assetclass:macro --date {DATE}
```
And halt.

### Step 3 — For Each Slug, Run the Asset Class Agent

For each requested slug, invoke the appropriate agent from `plugin/agents/asset-class/{slug}.md`.

The agent handles:
1. Load macro view
2. Fetch price data (runs `fetch-market-data.py {slug}` if not cached)
3. Compute historical stats and correlations
4. Compute technical signals (`compute-signals.py --slug {slug}`)
5. Add macro/sentiment/valuation signals via web search
6. Build CMA (runs appropriate `cma-{type}.py` script)
7. Write analysis.md

### Step 4 — Print Completion Summary

For each slug completed, print a one-line summary:
```
{slug} ({TICKER}) — Return: {expected_return:.1%} | Vol: {vol:.1%} | Sharpe: {sharpe:.2f} | Signal: {composite_signal}
```

Then print the output location.

## Output Files (per slug)

All files written to `.db/analysis/assetclass/{DATE}/asset-classes/{slug}/`:

| File | Description |
|------|-------------|
| `historical-stats.json` | Annualized return, vol, Sharpe, drawdown, VaR, etc. |
| `correlation-row.json` | Full-period and crisis/normal correlations vs all 18 slugs |
| `signals.json` | All signals (macro, technical, sentiment, valuation) + composite |
| `cma.json` | Expected return, vol, Sharpe, components, scenarios |
| `analysis.md` | 13-section investment analysis report |

## Notes

- Multiple slugs are processed sequentially (not in parallel) to manage API rate limits
- If price data is already cached in `.db/data/saa/{DATE}/prices/{slug}-monthly.json`, it will not be re-fetched
- If CMA inputs (dividend yield, P/E, etc.) are not available via web search, defaults from the CMA scripts will be used and noted
