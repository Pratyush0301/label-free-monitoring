# Monitor: base (milestone 5, dev_onset4 phase)

## Estimators on the reference half of month 3 (labels known)

- realised recall (frozen threshold): 0.5533
- CBPE estimate: 0.5756
- error-model estimate: 0.5745
- error-model AUC: 0.9077
- error-model ECE: 0.0008
- primary-model ECE: 0.0008

## Alert thresholds from no-change chunks

1000 random 10,000-row chunks from the reference half, judged against the calibration half (domain classifier on 200). Even-numbered chunks fit the thresholds, odd-numbered ones check them. Budget 2% per chunk across 9 statistics, so alpha = 0.0022 each.

                         null_median  threshold  false_alarm_rate_fresh_null
cbpe_recall_drop              0.0070     0.0425                       0.0060
em_recall_drop                0.0008     0.0385                       0.0020
flag_rate_change              0.0013     0.0065                       0.0040
score_psi                     0.0009     0.0025                       0.0000
domain_auc                    0.5027     0.5165                       0.0000
max_feature_psi               0.0020     0.0034                       0.0060
dq_max_missing_increase       0.0019     0.0114                       0.0000
dq_max_out_of_range           0.0002     0.0005                       0.0020
dq_max_unseen                 0.0000     0.0000                       0.0000

Share of fresh no-change chunks raising each alert family:

alert_performance     0.0080
alert_score_drift     0.0040
alert_feature_drift   0.0060
alert_data_quality    0.0020
alert_any             0.0180

Textbook baseline (any feature PSI > 0.2) on the same chunks: 0.0000

## Month 4: no injected change yet (means over chunks)

                    truth_recall  cbpe_recall  em_recall  alert_any  alert_performance
scenario                                                                              
natural                   0.5906       0.5745     0.5550     1.0000             0.0000
covariate_age             0.6141       0.6191     0.5910     1.0000             0.0000
covariate_os              0.6171       0.6154     0.5948     1.0000             0.0000
prevalence_up             0.5903       0.6118     0.5872     1.0000             0.0000
prevalence_down           0.5757       0.5526     0.5348     1.0000             0.4615
concept_windows           0.2403       0.5746     0.5552     1.0000             0.0000
dq_missing_housing        0.3208       0.2771     0.3229     1.0000             1.0000
dq_constant_credit        0.4550       0.4839     0.4901     1.0000             1.0000
dq_units_session          0.6554       0.6256     0.5417     1.0000             0.4615

## Month 5: after onset (means over chunks)

`*_recall` = recall at the frozen threshold, `*_r5` = recall at 5% FPR; `alert_*` = share of chunks alerting; `baseline_*` = textbook rules (any feature PSI > 0.2; any per-feature KS/chi-square p < 0.05).

                      source  chunks  truth_recall  cbpe_recall  em_recall  truth_r5  cbpe_r5  em_r5  alert_performance  alert_score_drift  alert_feature_drift  alert_data_quality  alert_any  baseline_psi  baseline_tests
scenario                                                                                                                                                                                                                    
natural                 real      12        0.4638       0.4813     0.4568    0.5419   0.5369 0.5340             1.0000             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000
covariate_age       injected       6        0.5090       0.5213     0.4889    0.5489   0.5461 0.5211             1.0000             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000
covariate_os        injected       6        0.5164       0.5383     0.5065    0.5383   0.5495 0.5212             0.8333             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000
prevalence_up       injected       6        0.4639       0.5272     0.5018    0.5427   0.5646 0.5533             1.0000             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000
prevalence_down     injected      12        0.4619       0.4531     0.4325    0.5516   0.5192 0.5224             1.0000             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000
concept_windows     injected      12        0.1737       0.4811     0.4565    0.2161   0.5367 0.5332             1.0000             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000
dq_missing_housing  injected      12        0.2547       0.2220     0.2547    0.4989   0.3930 0.4600             1.0000             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000
dq_constant_credit  injected      12        0.3627       0.3894     0.3931    0.5174   0.5148 0.5881             1.0000             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000
dq_units_session    injected      12        0.5380       0.5386     0.4467    0.5319   0.5300 0.4386             1.0000             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000

Full per-chunk results: `data/processed/monitor/dev_onset4_base.parquet` (not committed).
