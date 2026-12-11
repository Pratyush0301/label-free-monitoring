# Milestone 6: development evaluation (months 4–5) and the choices it fixes

Code: `src/lfm/evaluation.py`, `scripts/evaluate_dev.py`. Full tables: `reports/06_dev_evaluation.md`.
Months 6–7 have not been read.

## Setup

- **Truth:** a scenario-month counts as **degraded** when its true recall at the frozen threshold is more than **0.05** below the reference value (base 0.553, Variant V 0.772).
  - Truth is judged per month (about 700–2,000 frauds). A 10k-row chunk has only about 115 frauds, so its recall has a standard error near 0.05.
- **A second development run,** `dev_onset4`, starts each change in month 4, which has no real drop. In the main run every injected change sits on top of month 5's real drop, so the onset-4 run is what separates the two.
- **What was graded:** 28 distinct scenario-months, 15 degraded and 13 not.

## Results

**1. Label-free estimates are far better than assuming nothing changed.**

| Estimator | Mean absolute error, all graded months (95% CI) | Real months only |
|---|---|---|
| CBPE | 0.054 (0.025–0.095) | 0.019 |
| Error model | 0.058 (0.030–0.096) | 0.013 |
| Combined (average) | 0.053 (0.026–0.093) | 0.012 |
| Assume reference performance | 0.123 (0.085–0.167) | 0.058 |

The all-months error is dominated by the concept-drift scenario (error about 0.30–0.33).

**2. Where the estimates fail.** All of these were expected:
- **Concept drift:** in the clean month-4 run, true recall is 0.24 while every estimate stays around 0.57. No alert is raised at all, and this is the only degraded month the monitor never detects.
- **Prevalence increase:** CBPE overestimates recall by 0.06, so only 17–50% of chunks alert.
- **Unit error:** the error model underestimates by 0.09–0.11 when one of its own inputs is faulty. CBPE is unaffected.

**3. Alert rules** (share of chunks alerting):

| Rule | Detected degraded months | Sensitivity | False alarms |
|---|---|---|---|
| Textbook: any feature PSI > 0.2 | 15/15 | 1.00 | **1.00** |
| Textbook: any KS/chi-square p < 0.05 | 15/15 | 1.00 | **1.00** |
| Milestone 5 statistical thresholds | 15/15 | 1.00 | **1.00** |
| Error-model drop > 0.05 | 14/15 | 0.91 | 0.43 |
| Combined drop > 0.05 | 14/15 | 0.90 | 0.33 |
| **CBPE drop > 0.05 OR hard data fault (chosen)** | **14/15** | **0.87** | **0.14** |
| CBPE drop > 0.08 OR hard data fault | 13/15 | 0.75 | 0.02 |

- **Drift-based rules alert on everything.** They can't tell degradation from harmless change.
- **Where the chosen rule's false alarms come from:** mostly the two covariate-shift months whose true drop (0.039–0.045) sits just under the 0.05 tolerance. Those are near-misses, not clear mistakes.
- **Delay:** the median delay is 0 chunks. When the rule detects a degraded month, it does so in the first chunk.

**4. Diagnosis works for data faults.**
- The top-ranked feature points to the broken column in every data-quality scenario: `housing_status`, `credit_risk_score`, `session_length_in_minutes`.
- Otherwise the naturally drifting `velocity_4w` always ranks first, so feature drift is useful for explaining a fault, not for raising an alarm.

**5. Disagreement between the estimators is not a useful signal.** They disagree beyond the no-change threshold in 54% of chunks of untouched month 4.

**6. Resetting the threshold without labels pays off under every tested cost.**
- **The action:** after 3 chunks of a month, reset the threshold to an estimated 5% FPR.
- **Examples:** in natural month 5, recall at the frozen threshold rises from 0.47 to 0.54, with FPR at 4.8%. Under missing `housing_status` it rises from 0.26 to 0.50.
- **Where it can't help:** under concept drift it only lifts recall from 0.17 to 0.23, because the ranking itself is broken.
- **Cost over 28 scenario-months**, at an assumed loss of 1,000 per missed fraud, 10 per review and 2,000 per action:

| Loss per missed fraud | Never | Always | Rule | Rule acted |
|---|---|---|---|---|
| 250 | 4.07M | 4.00M | **3.98M** | 24/28 |
| 1,000 | 13.85M | 12.82M | **12.65M** | 24/28 |
| 4,000 | 52.98M | 48.11M | **47.33M** | 24/28 |

- **Caveat:** the rule acts almost every time, so it is close to "always". Most of the gain comes from restoring the flag rate to the review budget when scores drift down.

## Decisions fixed for the final run (in `config.yaml`, `alerting`)

| Decision | Why | Alternative not taken |
|---|---|---|
| Alert when the CBPE recall estimate drops more than 0.05 below its reference value, or on a hard data fault (a column turns constant, missing share rises more than 0.5, or unseen categories exceed 5%) | Same detections as the combined rule (14/15) with a false-alarm rate of 0.14 instead of 0.33. CBPE is not fooled by a faulty input feature | Combined estimator: slightly more sensitive but inherits the error model's false alarms. A tolerance of 0.08: almost no false alarms but misses one more month |
| Drift and soft data-quality statistics are reported as a ranked diagnosis, not as alerts | They alert on 100% of chunks, including harmless months | Thresholds from a month-to-month no-change set: there is no clean month left to calibrate on without using test months |
| Action = label-free threshold reset after 3 chunks, decided by expected cost | Cheapest policy at every tested loss value. Needs no labels | Full retraining: impossible inside months 4–5 because of the 2-month label delay. It is evaluated in the final run, where month-4 labels arrive at month 6 |
| Truth judged per month, alerts per chunk | Chunk-level recall is too noisy to grade against | — |

## Limitations

- **The choices were tuned on the same development months they are scored on.** Only the final run (months 6–7, run once) is an unbiased check.
- **Few months:** 15 degraded and 13 non-degraded scenario-months, many sharing month 5's natural change.
- **Costs are assumptions.** The ranking of policies held across a 16× range of loss values.
- **The concept-drift scenario is extreme by design.** Real concept drift is usually gradual.
