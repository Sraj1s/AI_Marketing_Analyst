# AI Marketing Analyst

## December challenge planner

[Run the SQLite planner and evaluator](code/README.md) for 500 requests across 30 campaigns. The offline baseline matched the ad, placement and dollar split on all 37 published examples. The 500 scored requests passed local structural checks. Official accuracy is unknown. The supplied dataset is required separately.

## Synthetic demo

Which ads and markets should receive the next marketing budget? This first version uses Python and SQLite to rank ads, apply campaign limits and explain each allocation. It runs locally without API keys. Recommendations are rule-based. No trained model or LLM is connected yet.

## Run the demo

Use Python 3.10+ from the repository directory.

```sh
python3 analyst.py
python3 dashboard.py
open dashboard.html
python3 -m unittest
```

On Windows or Linux, open dashboard.html in a browser instead of using the macOS open command. Search filters the decision table only. The market totals always show the full plan.

The seeded synthetic example has 30 campaigns, three markets and two creatives per market. With $25,000 available, $20,461 is allocated and $4,539 stays in reserve. These are simulated decisions, not observed business outcomes.

## Analyze your own data

Supply a UTF-8 CSV with this exact header and one row per campaign, market and ad for a common historical period. Use whole dollars and integer counts. Repeat the same future spending cap across all rows of a campaign.

```csv
campaign,market,ad,spend,revenue,impressions,clicks,orders,cap
C01,West,Product,500,1500,25000,500,30,700
C01,South,Review,400,900,20000,400,20,700
```

```sh
python3 analyst.py --input campaigns.csv --budget 10000 --target 2.5 --output plan.csv
python3 dashboard.py plan.csv
```

Each run replaces the specified report and dashboard generation replaces dashboard.html. Keep input and output filenames distinct. Keep private campaign records out of Git.

## Decision rules

SQLite calculates return on ad spend (revenue / spend), click-through rate (100 × clicks / impressions) and cost per acquisition (spend / orders). Undefined ratios are blank.

1. Require positive spend, at least 10 orders and ROAS at or above the target (default 2×).
2. Rank by historical ROAS, breaking ties by order count and IDs.
3. Fund each eligible row up to the smallest of historical spend, remaining campaign cap and remaining budget. Retain any excess.
4. Suggest a headline test below 1% CTR or an offer test otherwise. Compare against the original creative with a randomized split.

These thresholds are demonstration assumptions. Historical ROAS can favor small samples and does not estimate incremental profit. Before using real budgets, account for margins, validate on a later period and test against a baseline.

## Next steps

Extend the challenge planner with creative analysis, backtest against equal allocation and add an optional AI brief and creative review grounded in the computed metrics.
