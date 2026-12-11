# Milestone 5: monitoring methods and first development results

Code: `src/lfm/monitor.py`, `scripts/run_monitor.py`. Results: `reports/05_monitor_base.md`, `reports/05_monitor_variant_v.md`, `reports/05_thresholds_*.json`.

## Methods

| Family | Statistic | Notes |
|---|---|---|
| Performance | CBPE-style expected recall/FPR | Uses the calibrated score as P(fraud): expected TP = Σ p·flag |
| Performance | Error model (DLE-style) | A second gradient-boosting model, trained on the calibration half, predicts P(fraud) from the features plus the primary score. The expected recall then uses these probabilities |
| Score drift | Score PSI; change in the share flagged | — |
| Feature drift | Max per-feature PSI with reference bins; domain classifier AUC (2-fold, 10k reference vs 10k chunk rows) | — |
| Data quality | Rise in missing share; share of values outside the reference range; share of unseen categories; columns that became constant | — |
| Textbook baselines | Any feature PSI > 0.2; any per-feature KS or chi-square test p < 0.05 | — |
| Retrain rule | Retrain if the cost of fraud missed because of the estimated drop exceeds the retrain cost | Costs are assumptions in the config; evaluated in milestone 6 |

**How the thresholds were set:**
- 1,000 random 10k-row chunks were drawn from the reference half of month 3 and judged against the calibration half.
- Half of the chunks fit the thresholds; the other half check them.
- The budget is 2% false alarms per chunk, split across 9 statistics (Bonferroni).
- Checked on the fresh half, the family-wise false-alarm rate is **1.8% (base) and 1.4% (Variant V)**, within budget.

## First results, development months (month 5 = onset; means over chunks)

| Scenario | Source | True recall | CBPE estimate | Error-model estimate |
|---|---|---|---|---|
| natural | real | 0.463 | 0.481 | 0.457 |
| covariate_age | injected | 0.508 | 0.521 | 0.489 |
| covariate_os | injected | 0.515 | 0.538 | 0.507 |
| prevalence_up | injected | 0.464 | **0.527** | 0.502 |
| prevalence_down | injected | 0.463 | 0.453 | 0.433 |
| concept_windows | injected | **0.173** | **0.481** | **0.457** |
| dq_missing_housing | injected | 0.255 | 0.222 | 0.255 |
| dq_constant_credit | injected | 0.362 | 0.389 | 0.393 |
| dq_units_session | injected | 0.539 | 0.539 | **0.447** |
| Variant V, natural | real | 0.691 | 0.705 | 0.682 |

Recall is at the frozen threshold. Month 4 (untouched) true recall is about 0.59, against CBPE 0.575 and error model 0.555.

## What this shows so far

1. **The performance estimates track real change well.**
   - They follow natural month 5 (true 0.463 vs 0.481 / 0.457) and the data-quality faults.
   - The error model hits dq_missing_housing exactly (0.255).
2. **They fail where expected.**
   - **Concept drift:** both estimators stay near 0.47 while true recall falls to 0.17.
   - **Prevalence increase:** CBPE overestimates recall by 0.06.
3. **The error model has its own failure.**
   - In dq_units_session it estimates 0.447 against a true 0.539, because the faulty feature is one of its inputs.
   - CBPE gets this case exactly.
   - So neither estimator dominates the other.
4. **Thresholds set on same-month samples are too tight for real data.**
   - Every alert family fires on **100% of chunks in untouched month 4**, and so do both textbook baselines.
   - Within-month sampling noise is far smaller than natural month-to-month change, so a false-alarm budget set on month 3 alone doesn't transfer.
   - Every drift and data-quality alert also fires in every month-5 scenario, so as alerts they don't tell scenarios apart.
5. **Performance alerts in month 4 are false alarms.**
   - They fire on 0–23% of chunks.
   - True recall in month 4 (about 0.59) is above the reference value (0.553).

## Consequences for milestone 6

- **Performance alerts need a business tolerance.** Alert when the estimated drop exceeds a tolerance (for example 0.05 recall), with the statistical noise threshold as a lower bound only. A statistically detectable drop isn't the same as one worth acting on.
- **Drift and data-quality statistics should become a ranked diagnosis, not alerts.**
  - Example: "which feature moved" in a data-quality fault.
  - The one exception is hard rules such as a column becoming constant or fully missing.
- **The no-change calibration must include month-to-month variation, if any period can serve as no-change.** Month 4 vs month 3 is a candidate, but month 4 is also part of the development data. Milestone 6 must decide this without using months 6–7.
- **Grade alerts against true degradation per chunk, not against the scenario label.**
  - Every month-5 scenario sits on top of the real natural drop, so "the scenario was injected" is not the same as "performance dropped".
- **Consider combining the two estimators,** or alerting when they disagree, since they fail in different cases.
