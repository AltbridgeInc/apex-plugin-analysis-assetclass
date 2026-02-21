# apex-plugin-analysis-assetclass

Macro regime classification and 18 asset class Capital Market Assumption analysis for Strategic Asset Allocation.

## Overview

This plugin is the analytical engine for the Apex SAA pipeline. It produces forward-looking Capital Market Assumptions (CMAs) — expected returns, volatilities, and a covariance matrix — for 18 asset classes across four categories. These outputs are consumed by the `strategy-saa` plugin for portfolio optimization.

## Asset Classes (18)

| Category | Slug | ETF |
|----------|------|-----|
| Equities | us-large-cap | SPY |
| Equities | us-small-cap | IWM |
| Equities | us-value | IVE |
| Equities | us-growth | IVW |
| Equities | intl-developed | EFA |
| Equities | emerging-markets | EEM |
| Fixed Income | short-treasury | SHY |
| Fixed Income | interm-treasury | IEF |
| Fixed Income | long-treasury | TLT |
| Fixed Income | ig-corps | LQD |
| Fixed Income | hy-corps | HYG |
| Fixed Income | intl-sovereign-bonds | BWX |
| Fixed Income | intl-corps | PICB |
| Fixed Income | usd-em-debt | EMB |
| Real Assets | reits | VNQ |
| Real Assets | gold | GLD |
| Real Assets | commodities | DJP |
| Cash | cash | BIL |

## Commands

| Command | Description |
|---------|-------------|
| `/apex-analysis-assetclass:run` | Run the full pipeline (recommended) |
| `/apex-analysis-assetclass:macro` | Run macro regime classification only |
| `/apex-analysis-assetclass:asset-class SLUG` | Run one or more specific asset classes |
| `/apex-analysis-assetclass:covariance` | Compute covariance matrix |

## Quick Start

```bash
export FMP_API_KEY=your_key_here
/apex-analysis-assetclass:run
```

## Data Source

All price data is sourced from the [Financial Modeling Prep (FMP) API](https://financialmodelingprep.com/) using daily historical price data resampled to monthly returns.

## Output Structure

```
.analysis/saa/YYYYMMDD/
├── macro/
│   ├── macro-view.json          # Structured regime output
│   └── macro-regime.md          # Narrative regime report
├── asset-classes/
│   └── {slug}/
│       ├── historical-stats.json
│       ├── correlation-row.json
│       ├── signals.json
│       ├── cma.json
│       └── analysis.md
└── covariance/
    ├── covariance-report.md
    └── output/
        ├── covariance-ledoit-wolf.json  # Primary (use for MVO)
        ├── covariance-ewma.json
        ├── covariance-crisis.json
        ├── covariance-normal.json
        ├── correlation-matrix.json
        └── covariance-summary.json
```

## Requirements

- `FMP_API_KEY` environment variable
- Python 3.10+ with: `requests`, `pandas`, `numpy`, `scipy`, `scikit-learn`

## See Also

- [docs/README.md](docs/README.md) — Detailed methodology documentation
