# Campaign planner for HackerRank Orchestrate

This offline baseline is independent of the synthetic retail demo in the repository root. Extract the December 2026 archive locally and place its original dataset/ beside code/. Keep all supplied inputs unchanged. Python 3.10+ with SQLite is sufficient.

Run from the project root.

```sh
python3 code/main.py
python3 code/evaluation/main.py
```

The first command writes output.csv. The second regenerates both sample_output.csv and output.csv, compares the published sample splits by case, checks the scored plans and writes evaluation and usage summaries under code/evaluation/. No API key is needed.

The planner joins eligible placements to campaign ads and deliveries. It uses the latest reported matching outcome and secondary record by the request cutoff. It ranks by outcomes or contribution per dollar for divisible purchases. For recognized signed blocks it floors projected outcomes at the quoted price and selects one feasible booking. Pending results cannot authorize spend. Recommendations are independent scenarios, so do not sum budgets across requests as a portfolio forecast.

The release run matched ad, scope and spend on 37 published sample plans. All 500 scored rows passed local structural checks covering IDs, JSON arrays, cited report dates, budget conservation, scope eligibility, spending ceilings and recorded secondary passes. Hidden scores are unknown.

## Limitations

This is a deterministic baseline. The brief supplies campaign context. The structured request drives the decision. Text patterns cover selected pricing and minimum-volume instructions. Repeated deliveries are ranked individually. The checks do not independently reconstruct every metric or validate creative reasoning. The CTA suggestion is a generic hypothesis. Image and video interpretation, statistical uncertainty, custom measurement definitions, test costs and scheduling still require work. Do not treat this as a finished competition submission.
