# Milestone 7: final results (months 6–7, run once)

Run on 2026-12-11 with the settings frozen in `config.yaml`. Lock: `reports/07_final_run.lock`.
Full tables: `reports/07_final_evaluation.md`, `reports/07_actions.tsv`.

- **What was graded:** 14 scenario-months. 11 are degraded (true recall more than 0.05 below the reference value) and 3 are not.
- **Held-out scenarios:** `covariate_income_low` and `concept_age_half` were never run in development.

## Headline results

**1. Alerting works where the estimate moves, and stays quiet otherwise.**

| Rule | Degraded months caught | Sensitivity (chunks) | False alarms (chunks) |
|---|---|---|---|
| **Chosen: CBPE drop > 0.05 OR hard data fault** | **10/11** | 0.85 | **0.05** |
| Textbook: any feature PSI > 0.2 | 11/11 | 1.00 | 1.00 |
| Textbook: any KS/chi-square p < 0.05 | 11/11 | 1.00 | 1.00 |
| Error-model drop > 0.05 | 10/11 | 0.82 | 0.50 |

- **The textbook rules alert on every chunk,** including the 3 healthy months.
- **The one miss is prevalence_up,** as predicted in development: CBPE overestimates recall by 0.06 when fraud becomes more common.
- **Held-out scenarios:** covariate_income_low was caught (100% of chunks). concept_age_half alerted on 80% of chunks, but its CBPE estimate (0.513) equals the natural month-7 estimate. The alert therefore reflects month 7's natural drop, not the concept change, whose size (true recall 0.43) was underestimated by 0.09.

**2. Built-in concept drift (Variant V) is detected but badly underestimated.**
- In months 6–7, `x1`/`x2` lose their signal, and the dataset authors made this change, not me.
- True recall falls from 0.77 to **0.32**, while CBPE estimates 0.61 and the error model 0.57–0.58.
- The alert still fired on 100% of chunks, because the estimated drop (about 0.17) clears the tolerance. The size of the loss, however, was missed by about 0.29.
- This is the main limitation: label-free estimates can say "something is wrong" here, but not "how wrong".

**3. Natural drift in the base set.**
- **Month 6:** CBPE overestimates recall by 0.055 (0.528 vs 0.473), so only 45% of chunks alert. That month's fraud rate rises to 1.34%, which is the same prevalence-shift mechanism that fools CBPE in the injected scenario.
- **Month 7:** the estimate is within 0.012 of the truth.

**4. Estimation error** (mean absolute, 14 scenario-months):

| | CBPE | Error model | Combined | Assume reference |
|---|---|---|---|---|
| All | 0.089 | 0.092 | 0.089 | 0.157 |
| Real months only (n=4) | 0.162 | 0.142 | 0.152 | 0.259 |

The real-month error is dominated by Variant V's concept drift. Without it (base natural months), errors are 0.012–0.055.

**5. Actions** (rest of each month, after the first 3 chunks):

| Loss per missed fraud | Never act | Threshold reset (rule) | Retrain every month | Retrain (rule) |
|---|---|---|---|---|
| 250 | 1.94M | **1.89M** | 2.15M | 2.15M |
| 1,000 | 6.85M | **6.34M** | 6.54M | 6.54M |
| 4,000 | 26.50M | 24.13M | **24.10M** | **24.10M** |

- **Threshold reset:** label-free, and it keeps FPR at the 5% budget (4.3–5.4%). It is cheapest unless missed fraud is very expensive.
- **Retraining** on released labels (month 6: train 0–3, calibrate 4; month 7: train 0–4, calibrate 5):
  - It raises recall more in some months, for example natural month 7 (0.58 vs 0.56 with the reset).
  - Part of that gain comes from **exceeding the review budget**: FPR is 5.2–7.8%, because its threshold was set on an older month.
  - It **cannot fix Variant V's concept drift** (0.31–0.36): the drift starts in month 6, whose labels arrive only in month 8.
- **The retrain rule fired in all 14 cases,** so in this run it was the same as retraining every month.
  - The trigger is too loose: any alert in the previous month justifies a 20,000 retrain once the expected missed-fraud cost is counted.

## What this says about label-free monitoring

1. **Alert on estimated performance against a business tolerance, not on drift.** Drift rules alerted on 100% of chunks in both development and final runs. The chosen rule kept false alarms at 5% and caught 10 of 11 degraded months.
2. **Expect blind spots:**
   - Higher prevalence: recall is overestimated, and the final run hit this naturally in month 6.
   - Concept drift: missed entirely when nothing else moves (development), or detected but underestimated by about 0.3 (Variant V).
3. **The cheapest useful action needs no labels:** resetting the threshold to the estimated review budget.
4. **Retraining can't beat the label delay.** With a 2-month delay, the retrained model never sees the change that caused the problem.

## Limitations

- Synthetic data, and only two real test months.
- Only 3 non-degraded months, so the false-alarm rate (0.05) is imprecise.
- Costs are assumptions. The ranking of reset versus retrain flips between losses of 1,000 and 4,000.
- The retrained model was not itself monitored. Each month's action is evaluated independently.
- The grading code was written and dry-run on development data before the final run. No settings were changed after it.
