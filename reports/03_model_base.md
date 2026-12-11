# Monitored model: base (milestone 3)

Data file: `Base.csv`. Trained on months [0, 1, 2]; month 3 split at random into calibration (75,347 rows, 707 frauds) and reference (75,589 rows, 685 frauds). 29 features; dropped ['device_fraud_count'].

## Grid (fit months 0-1, validate month 2)

 learning_rate  max_leaf_nodes  min_samples_leaf  n_iter  val_auc  val_recall_at_5fpr
        0.0500              15               200     211   0.8844              0.5275
        0.0500              31               200     180   0.8808              0.5192
        0.1000              15               500     200   0.8834              0.5234
        0.1000              31               500      75   0.8819              0.5217

Chosen: `{'learning_rate': 0.05, 'max_leaf_nodes': 15, 'min_samples_leaf': 200}`; refit on months 0-2 stopped at 254 iterations.

## Reference-period performance (month 3, reference half; 95% bootstrap CI)

Threshold frozen at 5% FPR on the calibration half: HGB 0.0330, logistic 0.0381.

### HistGradientBoosting (monitored model)

| Metric | Value |
|---|---|
| AUC | 0.9105 (0.9006-0.9206) |
| Recall at 5% FPR, threshold re-set on these labels | 0.549 (0.516-0.590) |
| Recall at the frozen threshold | 0.553 |
| FPR at the frozen threshold | 0.0502 |
| Share flagged | 0.0547 |
| Mean predicted vs actual fraud rate | 0.9298% vs 0.9062% |
| Brier score | 0.00826 |
| Log loss | 0.03777 |
| ECE (10 equal-count bins) | 0.00079 |
| ECE before calibration | 0.00504 |

### Logistic regression (comparison)

| Metric | Value |
|---|---|
| AUC | 0.9034 (0.8935-0.9137) |
| Recall at 5% FPR, threshold re-set on these labels | 0.537 (0.495-0.578) |
| Recall at the frozen threshold | 0.549 |
| FPR at the frozen threshold | 0.0517 |
| Share flagged | 0.0562 |
| Mean predicted vs actual fraud rate | 0.9340% vs 0.9062% |
| Brier score | 0.00831 |
| Log loss | 0.03845 |
| ECE (10 equal-count bins) | 0.00050 |
| ECE before calibration | 0.00423 |

## Reliability of the monitored model (reference half, 10 equal-count bins)

     mean_pred  observed     n
bin                           
0      0.00040   0.00000  7559
1      0.00071   0.00040  7559
2      0.00102   0.00040  7559
3      0.00138   0.00013  7559
4      0.00187   0.00106  7559
5      0.00256   0.00198  7559
6      0.00366   0.00251  7559
7      0.00581   0.00635  7559
8      0.01134   0.01336  7559
9      0.06424   0.06444  7558

## Top 12 features: drop in reference AUC when shuffled

housing_status                 0.0227
device_os                      0.0225
has_other_cards                0.0140
name_email_similarity          0.0107
phone_home_valid               0.0101
prev_address_months_count      0.0094
current_address_months_count   0.0084
email_is_free                  0.0069
keep_alive_session             0.0066
employment_status              0.0062
income                         0.0057
credit_risk_score              0.0042
