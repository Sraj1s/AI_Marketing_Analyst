# AI Marketing Analyst

**[Try the interactive budget simulator](https://sraj1s.github.io/AI_Marketing_Analyst/)** · Adjust spend and return targets for 180 synthetic ad placements, then download the allocation as CSV. No login or installation required.

A Python and SQLite decision-support project for allocating advertising budgets across markets. It answers three questions. Which placements qualify? How much should each receive? What evidence would justify changing that decision?

**Campaign Studio** lets analysts search 500 historical scenarios from 30 campaigns, inspect source records, compare forecasts, review A/B tests and download individual decisions as JSON. No ad platform is connected. All amounts describe simulated decisions.

## Findings

- The planner matched the ad, placement and amount in **37 of 37** published examples. The 500 additional plans passed local checks for budget, scope, dates and recorded metric limits. Official scoring is unknown.
- In a rolling evaluation on **807 observations**, the campaign and event median had lower mean absolute error than ridge regression, **6.108 vs 6.286** qualifying outcomes per $100. Both appear in the dashboard. Budget rules remain independent of those estimates.
- All 14 requests with explicit per-arm pricing received cost checks against the remaining rollout balance. Separate experiments do not reduce the rollout budget.
- The creative pipeline processed **60 images and 28 videos**. It measures color, brightness, contrast and frame changes and links reported retention to delivery IDs.

## Try the standalone demo

No dataset or package installation is required for this smaller synthetic example. Use Python 3.10 or later.

```sh
python3 analyst.py
python3 dashboard.py
python3 -m unittest test_analyst
```

Open dashboard.html. The demo covers 180 ad and market combinations. Its simple return-on-ad-spend policy is separate from the challenge planner. For custom CSV input use the header below with integer counts and whole dollars. Repeat the same campaign cap across all its rows.

```csv
campaign,market,ad,spend,revenue,impressions,clicks,orders,cap
C01,West,Product,500,1500,25000,500,30,700
C01,South,Review,400,900,20000,400,20,700
```

```sh
python3 analyst.py --input campaigns.csv --budget 10000 --target 2.5 --output plan.csv
python3 dashboard.py plan.csv
```

## Reproduce Campaign Studio

Use Python 3.12 and FFmpeg on your PATH. Copy the original December HackerRank Orchestrate dataset directory beside code/. The archive, generated HTML and review files are excluded from version control.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python code/evaluation/main.py
python -m unittest discover -s code
python code/agents.py
```

Open studio.html locally. The last command builds the dashboard and four review records per request. For an optional language-model review, start Ollama with an installed local model and run the following command.

```sh
python code/agents.py --case case_71 --model llama3.2:3b
```

The model receives the brief, performance evidence, creative measurements and allocation audit in sequence. Its commentary stays in reviews/ and cannot modify spending. The published benchmark used no language-model calls. The model interface was tested with simulated responses.

[Read the methods, limitations and output guide](code/README.md)
