# Campaign Studio methodology

Run commands from the repository root. See the [project setup](../README.md) for dependencies.

| Component | Function |
| --- | --- |
| main.py | Reads eight SQLite databases in read-only mode and writes output.csv |
| experiments.py | Computes Wilson intervals, suggests controlled edits and checks cost and timing |
| media.py | Samples video and measures image properties, including carousel slides |
| forecast.py | Compares ridge regression and the historical median on later dates |
| studio.py | Joins decisions to briefs, media and segment retention and builds studio.html |
| agents.py | Assembles four evidence packets and optionally queries a local model |
| evaluation/main.py | Regenerates sample and scored outputs, checks them and writes evaluation summaries |

## How a decision works

Join requests to eligible scopes, deliveries and campaign-owned ads. Match each delivery to its own success event and secondary metric. Filter by the evidence cutoff before selecting the latest report. A missing or unsettled rate cannot authorize a placement. Enforce the requested operator using the unrounded percentage. Show a 95% Wilson interval for context where the numerator and denominator define a proportion.

Rank divisible placements by qualifying outcomes per dollar or net contribution per dollar. Apply market ceilings, active ad limits, estimated capacity and remaining budget. For recognized indivisible bookings, project whole outcomes at the signed price and compare feasible blocks. Keep unused funds in reserve. Each request is a separate scenario.

For example, case 71 compares two California ads. Both measured return rates pass the 10% ceiling. The selected version cost $9.94 per qualifying outcome versus $13.45 for the alternative. This observed comparison alone cannot isolate which creative feature caused the difference.

## Forecast design

For each request date, train on earlier request dates only. Require 50 training observations overall and three prior observations with the same campaign and event for evaluation. Fit ridge regression to log-transformed outcomes per $100 using one-hot campaign, event, ad, region, channel and media format. Compare on the original scale to the campaign-event median. This is a retrospective comparison across related scenarios. Repeated campaign patterns and different event scales limit generalization to new clients.

## Tests and creative review

Use one planned change per experiment and equal randomization. Where quoted, charge two arms and one setup fee against the lesser of testing allowance and remaining funds. Estimate timing using one delivery day plus the longest observed secondary window. This assumes no extra reporting delay. Missing costs remain unknown.

Videos are sampled at one frame per second for up to 60 frames. The largest adjacent change is a cue for review. Recorded retention comes from separate segment reports. Neither pixel statistics nor text templates validate all inventory requirements, product identities, speech or custom client instructions. Check creative suitability before spending.

## Verification scope

Local evaluation checks coverage, JSON arrays, cited dates, budget conservation, eligibility, limits and the presence of supporting metrics. It checks sample allocations, not free-form reasoning or optimality. Custom qualifiers in prose, conflicting reports, repeated deliveries and test-specific timing can require manual review. Multiple deliveries are ranked individually. The optional model reviews evidence after the calculation. Its outputs are advisory.

The generated dashboard embeds client data and is intended for private use. Rebuild after input changes. The hosted dashboard is a static snapshot. No raw databases, local model or write operations are exposed by the page.
