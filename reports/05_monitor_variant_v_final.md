# Monitor: variant_v (milestone 5, final phase)

## Estimators on the reference half of month 3 (labels known)

- realised recall (frozen threshold): 0.7718
- CBPE estimate: 0.7834
- error-model estimate: 0.7629
- error-model AUC: 0.9568
- error-model ECE: 0.0008
- primary-model ECE: 0.0010

## Alert thresholds from no-change chunks

1000 random 10,000-row chunks from the reference half, judged against the calibration half (domain classifier on 200). Even-numbered chunks fit the thresholds, odd-numbered ones check them. Budget 2% per chunk across 9 statistics, so alpha = 0.0022 each.

                         null_median  threshold  false_alarm_rate_fresh_null
cbpe_recall_drop             -0.0148     0.0217                       0.0000
em_recall_drop               -0.0155     0.0252                       0.0000
flag_rate_change              0.0028     0.0088                       0.0040
score_psi                     0.0010     0.0026                       0.0000
domain_auc                    0.4988     0.5109                       0.0000
max_feature_psi               0.0021     0.0039                       0.0000
dq_max_missing_increase       0.0066     0.0155                       0.0080
dq_max_out_of_range           0.0002     0.0010                       0.0020
dq_max_unseen                 0.0000     0.0000                       0.0000

Share of fresh no-change chunks raising each alert family:

alert_performance     0.0000
alert_score_drift     0.0040
alert_feature_drift   0.0000
alert_data_quality    0.0100
alert_any             0.0140

Textbook baseline (any feature PSI > 0.2) on the same chunks: 0.0000

## Month 4: no injected change yet (means over chunks)

          truth_recall  cbpe_recall  em_recall  alert_any  alert_performance
scenario                                                                    
natural         0.7545       0.7764     0.7527     1.0000             0.1538

## Month 7: after onset (means over chunks)

`*_recall` = recall at the frozen threshold, `*_r5` = recall at 5% FPR; `alert_*` = share of chunks alerting; `baseline_*` = textbook rules (any feature PSI > 0.2; any per-feature KS/chi-square p < 0.05).

         source  chunks  truth_recall  cbpe_recall  em_recall  truth_r5  cbpe_r5  em_r5  alert_performance  alert_score_drift  alert_feature_drift  alert_data_quality  alert_any  baseline_psi  baseline_tests
scenario                                                                                                                                                                                                       
natural    real      11        0.3215       0.6084     0.5735    0.3325   0.6314 0.6003             1.0000             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000

Full per-chunk results: `data/processed/monitor/final_variant_v.parquet` (not committed).
