# Activity-window sensitivity experiment

Run from the repository root with the full Python environment. The original app, published report, split and reproduction command stay unchanged.

```sh
python -m src.coverage_refit
python -m src.coverage_compare
python -m unittest discover -s tests -v
```

The first command regenerates six local prediction archives and coverage.csv in reports/sensitivity. The second verifies the monthly control against the released five-model replay before scoring. The primary comparison was specified as 30 calendar days versus the monthly control. Other windows are sensitivity checks. No September-based retuning is performed here. The original choice of LightGBM remains retrospective.

## Eligibility

Use the original daily calendar, device cohort and recorded counts. Ignore activity on uncertain boundaries and the known network gap both for labels and as evidence of activity. For day t a device qualifies if at least one reliable start occurred in [t-W, t-1]. Positive counts outside that scope remain valid history from the next day onward. Zero is inferred only inside scope on unmasked dates. Evaluation requires both prior eligibility and a valid target. Days=0 denotes the original retrospective month rule.

The archive includes shadow predictions outside scope to audit exclusion. Do not score these as operational forecasts. Training preserves all valid historical labels including the first positive after inactivity. The original schedules, predictor sets and baselines are retained. Ridge uses 90 days and alpha 10, local Poisson uses 90 days and strength 28, fixed LightGBM uses 30-day features and 304 trees. Both baselines require seven available observations over 90 days. Busy means at least four starts and alerts use the same cutoff on unrounded-to-integer forecasts.

## Output dictionary

- coverage.csv lists valid labels, inferred zeros and evaluation-eligible counts before checking individual predictions. Wall time covers each scenario and varies by machine.
- scope.csv counts excluded positive device-days, distinct affected devices, sessions and busy events. First seen means first reliable positive within the available panel. Returning means an earlier reliable positive exists.
- metrics.csv includes own model availability, within-window five-model matches, common matches across all six windows and paired comparisons with the control. Sparse and dense groups use fewer than 60 versus at least 60 valid labels in the prior 90 calendar days under the control. This descriptive threshold is separate from training. Bias is prediction minus observed count. Macro MAE weights devices equally.
- changes.csv counts lost and gained five-model matches and paired MAE wins by date and device. Ties within 1e-9 count as neither.

A window cannot establish uptime. A long window can infer zeros for inactive devices. A short window excludes more returns. The matched sample may miss cold starts and gaps. No claim of independent test performance, statistical significance or verified demand follows from this analysis.
