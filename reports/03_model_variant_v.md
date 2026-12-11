# Monitored model: variant_v (milestone 3)

Data file: `Variant V.csv`. Trained on months [0, 1, 2]; month 3 split at random into calibration (78,131 rows, 1010 frauds) and reference (78,415 rows, 1126 frauds). 31 features; dropped ['device_fraud_count'].

## Grid (fit months 0-1, validate month 2)

 learning_rate  max_leaf_nodes  min_samples_leaf  n_iter  val_auc  val_recall_at_5fpr
        0.0500              15               200     275   0.9512              0.7423
        0.0500              31               200     237   0.9492              0.7261
        0.1000              15               500     176   0.9510              0.7308
        0.1000              31               500     103   0.9479              0.7232

Chosen: `{'learning_rate': 0.05, 'max_leaf_nodes': 15, 'min_samples_leaf': 200}`; refit on months 0-2 stopped at 499 iterations.

## Reference-period performance (month 3, reference half; 95% bootstrap CI)

Threshold frozen at 5% FPR on the calibration half: HGB 0.0306, logistic 0.0412.

### HistGradientBoosting (monitored model)

| Metric | Value |
|---|---|
| AUC | 0.9574 (0.9521-0.9621) |
| Recall at 5% FPR, threshold re-set on these labels | 0.761 (0.738-0.788) |
| Recall at the frozen threshold | 0.772 |
| FPR at the frozen threshold | 0.0521 |
| Share flagged | 0.0624 |
| Mean predicted vs actual fraud rate | 1.3883% vs 1.4359% |
| Brier score | 0.00880 |
| Log loss | 0.03750 |
| ECE (10 equal-count bins) | 0.00099 |
| ECE before calibration | 0.00144 |

### Logistic regression (comparison)

| Metric | Value |
|---|---|
| AUC | 0.9128 (0.9036-0.9214) |
| Recall at 5% FPR, threshold re-set on these labels | 0.641 (0.609-0.671) |
| Recall at the frozen threshold | 0.651 |
| FPR at the frozen threshold | 0.0513 |
| Share flagged | 0.0599 |
| Mean predicted vs actual fraud rate | 1.3710% vs 1.4359% |
| Brier score | 0.01012 |
| Log loss | 0.04643 |
| ECE (10 equal-count bins) | 0.00116 |
| ECE before calibration | 0.00188 |

## Reliability of the monitored model (reference half, 10 equal-count bins)

     mean_pred  observed     n
bin                           
0      0.00010   0.00000  7842
1      0.00021   0.00000  7842
2      0.00036   0.00000  7842
3      0.00058   0.00013  7842
4      0.00093   0.00038  7842
5      0.00151   0.00153  7841
6      0.00258   0.00166  7841
7      0.00473   0.00485  7841
8      0.01053   0.01365  7841
9      0.11730   0.12141  7841

## Top 12 features: drop in reference AUC when shuffled

x2                             0.0438
customer_age                   0.0434
x1                             0.0400
device_os                      0.0107
housing_status                 0.0097
has_other_cards                0.0060
phone_home_valid               0.0049
employment_status              0.0048
income                         0.0045
prev_address_months_count      0.0040
current_address_months_count   0.0033
email_is_free                  0.0030
