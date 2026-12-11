# Milestone 3: monitored models and the choices behind them

Results: `reports/03_model_base.md`, `reports/03_model_variant_v.md`. Code: `scripts/train_model.py`.

## Results (month 3, reference half, 95% bootstrap CI)

| Model | AUC | Recall at 5% FPR | ECE after / before calibration |
|---|---|---|---|
| Base, HistGradientBoosting (monitored) | 0.911 (0.901–0.921) | 0.549 (0.516–0.590) | 0.0008 / 0.0050 |
| Base, logistic regression | 0.903 (0.894–0.914) | 0.537 (0.495–0.578) | 0.0005 / 0.0042 |
| Variant V, HistGradientBoosting (monitored) | 0.957 (0.952–0.962) | 0.761 (0.738–0.788) | 0.0010 / 0.0014 |
| Variant V, logistic regression | 0.913 (0.904–0.921) | 0.641 (0.609–0.671) | 0.0012 / 0.0019 |

- **Base:** gradient boosting beats logistic regression only slightly, and the confidence intervals overlap. Boosting is kept as the monitored model because it is the usual production choice. On Variant V the gap is clear.
- **Frozen threshold:** the 5% FPR threshold is set on the calibration half. On the reference half it gives an FPR of 5.0% (base) and 5.2% (Variant V), so it carries over well within the same month.
- **Calibration:** the predicted fraud rate matches the actual rate (0.93% vs 0.91% for base). Reliability is good in the top two deciles, which drive recall. The low-score bins are slightly over-predicted in absolute terms, but those probabilities are tiny.
- **Features the base model relies on:** shuffling `housing_status`, `device_os` or `has_other_cards` costs the most AUC (0.014–0.023). The features that drift most (the velocity features) are not in the top 12. So large feature drift may do little harm to this model, which is a useful thing for the monitor to get right.
- **Features the Variant V model relies on:** `x1`, `x2` and `customer_age` are its top three. Since `x1`/`x2` lose their signal in months 6–7, this model should degrade there.

## Decisions

| Decision | Why | Alternative not taken |
|---|---|---|
| Two operating metrics: recall and FPR at a **frozen** threshold, plus recall at 5% FPR with the threshold re-set on the labels | The bank runs with a fixed threshold, so the frozen-threshold numbers are what it actually experiences. The re-set version measures pure ranking quality. | Only the re-set version, which hides FPR creep under drift |
| **Platt (sigmoid) calibration** on half of month 3 | Strictly monotone, so the ranking is unchanged and no ties are created at the threshold. Stable with about 700 frauds. Confidence-based estimation needs calibrated probabilities. | Isotonic: creates many tied scores and can overfit with few positives |
| Month 3 split at random into a **calibration half and a reference half** | The reference period must be scored by a model that was not fitted on it, or reference performance is optimistic | Calibrate and use as reference on the same rows |
| Small grid tuned on months 0–1 → month 2, then refit on months 0–2 | The validation month comes after the training months, as in production | Random cross-validation, which mixes months |
| Early stopping on a random 10% of the training data | Cheap and adequate. The first three grid settings are within 0.004 AUC of each other | Fixed iteration count |
| Model files (`models/`) and scored reference rows (`data/processed/`) are **not committed** | They are derived from CC BY-NC-ND data | — |

## Limitations

- The grid is small, so a larger search might gain a little, but the monitor, not the model, is the subject.
- The reference half has about 685 frauds (base), so the recall CI is about ±0.04. Monitor thresholds must allow for this noise.
- Shuffling one feature at a time understates the importance of correlated features.
