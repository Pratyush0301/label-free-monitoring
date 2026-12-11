# Project plan: monitoring a fraud model before its labels arrive

Status: plan only. No data has been downloaded and no code has been written.

## 1. Problem

A bank scores account-opening applications with a fraud model. Whether an
application was really fraud is known only weeks or months later. Until then,
the team cannot compute the model's accuracy, so a model that is degrading
keeps making decisions unnoticed.

This project builds and, more importantly, **evaluates** a monitoring system
that tries to answer three questions before labels arrive:

1. Has the incoming data changed? (feature drift, prediction drift)
2. Has the model's performance probably dropped? (label-free performance estimates)
3. Is retraining worth it? (a rule that weighs the expected loss of the old
   model against the cost of retraining)

When the delayed labels arrive, the project checks how right the monitor was.
That check is the main result: when label-free monitoring works, and when it
fails.

**Users:** ML engineers and model-risk teams who own a deployed classifier with
delayed labels (fraud, credit default, churn, insurance claims).

## 2. Data: Bank Account Fraud (BAF) suite, NeurIPS 2022

Facts below are from the dataset's datasheet (`documents/datasheet.pdf` in
https://github.com/feedzai/bank-account-fraud). Numbers marked *to check* are
confirmed only after download.

| Item | Detail |
|---|---|
| Source | Feedzai research; download through Kaggle (https://www.kaggle.com/datasets/sgpjesus/bank-account-fraud-dataset-neurips-2022) |
| **Data licence** | **CC BY-NC-ND 4.0** (datasheet, answer 44 and author statement). Code in the repo: Apache 2.0 |
| What it is | **Synthetic** applications sampled from a CTGAN trained on a real, anonymised, noise-protected bank dataset |
| Size | 6 datasets of 1 million rows: a base set and 5 variants with injected bias |
| Columns | 30 features plus `fraud_bool` (label) and `month` (0 to 7) |
| Protected attributes | Age (the paper splits at 50), income, employment status |
| Recommended split | Months 0 to 5 for training, 6 to 7 for testing (datasheet, answer 11) |
| Fraud rate, file names, file sizes | *to check* |

What the licence means for this project:
- **Non-commercial:** fine for a portfolio.
- **No derivatives:** the data, and any modified copy of it (for example a
  version with injected drift), must not be published. The repository will
  contain only code, and scripts that recreate the scenarios from the
  original files. Results and figures are published.
- The datasheet says models trained on this data must not be used for real
  fraud detection. The project is about the monitoring method, not about a
  usable fraud model.

What the data can and cannot show:
- **Can:** how monitoring methods behave under realistic feature
  distributions, class imbalance, month-to-month change and the controlled
  shifts the variants contain (two variants change prevalence or separability
  only in the training months, which is a built-in shift).
- **Cannot:** how often real banks see each kind of drift, or real label
  delays. Rows within a month have no time order (each row was generated
  independently), so within-month chunks are random samples, not a real time
  stream.

## 3. Setup

**Monitored model.** A gradient-boosted classifier (scikit-learn
`HistGradientBoostingClassifier`) trained on months 0 to 2 of the base set,
with a held-out part of month 3 used for calibration and as the reference
period for the monitor. A logistic regression is kept as a simpler comparison.

**Production replay.** Months 4 to 7 are fed to the monitor in chunks (for
example 10,000 rows) as if they were arriving traffic. Labels for a chunk are
released only after a fixed delay (for example two months), so the monitor
must work blind first and is graded later.

**Business metric.** Recall at a fixed 5% false-positive rate: banks can review
only a limited share of applications, so what matters is how much fraud is
caught within that review budget. AUC is reported as a secondary metric.

## 4. Scenarios (what the monitor is tested on)

| Scenario | How it is created | Real or injected |
|---|---|---|
| No change | Base set, later months | Real (whatever natural change exists) |
| Natural month-to-month change | Base set, months 4 to 7 | Real |
| Built-in variant shifts | The variants whose bias appears only in training months | Created by the dataset authors |
| Covariate shift | Resample chunks to over-represent, say, older applicants or one device OS | Injected by me |
| Prevalence shift | Resample to raise or lower the fraud rate | Injected |
| Concept drift | Weaken the link between a key feature and fraud in a segment | Injected (the case label-free estimators are expected to miss) |
| Data-quality fault | Set a feature to a constant or missing, or swap its units | Injected |

Each injected scenario is labelled as injected in every table and figure.

## 5. Monitoring methods

| Component | Methods | Baseline to beat |
|---|---|---|
| Feature drift | Per-feature tests (Kolmogorov–Smirnov, chi-square), population stability index, a multivariate drift score (a classifier that tries to tell reference rows from new rows) | Raise an alert whenever any per-feature test is significant (expected to raise far too many alerts on 1 million rows) |
| Prediction drift | Change in the score distribution and in the share of flagged applications | None |
| Label-free performance | Confidence-based estimation (expected recall and false-positive rate from calibrated probabilities), and direct loss estimation (a second model that predicts the first model's errors) | Assume performance stays at its reference value |
| Data quality | Missing-value share, range checks against the datasheet ranges, constant columns | None |
| Alert thresholds | Set from a false-alarm budget on no-change chunks, as in the compressor project | Fixed textbook thresholds (for example PSI above 0.2) |
| Retrain rule | Retrain when the estimated loss from missed fraud over the next period exceeds the cost of retraining, with costs as stated assumptions | Retrain on a fixed schedule |

I may use NannyML (free, open source) as a reference implementation to check
my own estimators against; the core methods will be written in the project so
they can be explained in an interview.

## 6. How the monitor itself is evaluated

When delayed labels arrive:
- **Estimation error:** estimated recall at 5% FPR minus the realised value,
  per chunk and per scenario, with bootstrap intervals.
- **Alert quality:** share of real degradations detected, delay in chunks
  before detection, and false alarms per period on no-change chunks.
- **Retrain rule:** money saved or lost against retraining every month and
  against never retraining, under the stated costs.
- **Where it fails:** concept drift and prevalence shift are expected to fool
  confidence-based estimates; the report must show this, not hide it.

## 7. Engineering

- **Storage:** DuckDB file as a small warehouse (predictions, chunk summaries,
  alerts, delayed labels), with SQL for the monitoring queries.
- **Service:** FastAPI scoring endpoint that logs inputs and scores.
- **Batch job:** a script run per period that computes drift, estimates and
  alerts, and writes a report.
- **Report:** static HTML or Markdown with figures; no paid dashboard tool.
- **Quality:** config file, seeds, checksums for downloaded files, pytest
  (including a test that the monitor never reads labels before their release
  date), ruff, Dockerfile, GitHub Actions running the tests.
- **Cost:** everything is free and runs on a normal laptop CPU.

## 8. Milestones

| Step | Output |
|---|---|
| 1. Download and verify | Checksums, row counts, fraud rate per month and variant |
| 2. Data understanding | What changes naturally from month to month; which features shift |
| 3. Monitored model | Trained and calibrated model with reference performance |
| 4. Replay and scenarios | Chunk generator, delayed-label release, scenario scripts |
| 5. Monitoring methods | Drift, estimators, thresholds, data-quality checks |
| 6. Development evaluation | Results on months 4 to 5; choices fixed |
| 7. Final evaluation, run once | Months 6 to 7 and the held-out scenarios |
| 8. Service and packaging | FastAPI, DuckDB, Docker, CI, README, interview guide |

Rough effort: four to five weeks of part-time work.

## 9. Limitations known now

- The data is synthetic; conclusions are about methods, not about real banks.
- Rows inside a month have no order, so chunking within a month is random.
- Eight months of data give only a few real time periods.
- Injected scenarios reflect my assumptions about how drift happens.
- Retraining costs and the cost of missed fraud are assumptions, shown openly
  and varied in a sensitivity check.

## 10. Needed from you

Download the full suite from the Kaggle page above (Kaggle usually asks you to
sign in to a free account) and put the files in `label-free-monitoring/data/raw/`. Parquet is about
three times smaller than CSV, if both are offered.
